---
name: partner-qa
description: Compare live Ripple data in Redshift (ripple_curated schema) against a partner-reported media file (Reddit, Snapchat, TikTok, Wondery, LockedOn, Google Search, Uber, etc.) found in Box under Services External Marketing > xLOB Analytics > Operational > Weekly QA Process > Partner Files > Week End <date> > <Partner>, to audit spend/impressions/clicks discrepancies by date, LOB, and/or ad-level ID. Use PROACTIVELY when the user asks to "audit", "compare", or "QA" a partner file against Ripple, or mentions ripple_calculated_* fields, srvs_partner, srvs_lob, srvs_lob_code, srvs_geo_country, srvs_internal_id, or srvs_mediabrief in the context of reconciling two data sources.
---

# Partner QA: Paid Media Partner Reconciliation

Audits discrepancies between **live Ripple data queried directly from Redshift** (source of truth — schema
`ripple_curated`) and a partner's self-reported delivery file (Excel/CSV), which lives in **Box** under:

```
Services External Marketing > xLOB Analytics > Operational > Weekly QA Process > Partner Files > Week End <date> > <Partner>
```

This is a shared team folder — anyone on the team can drop a new partner's file into a `Week End <date>`
subfolder, so **the list of partners to QA is expected to keep growing**. When asked to QA a partner, look for
the most recent `Week End <date>` subfolder (or the one the user specifies) and find the partner's subfolder by
name (fuzzy-match casing/spacing, e.g. "LockedOn" vs "Locked On").

**This replaces the older workflow** of pulling `paidmedia_snapshot_*` CSVs or Offline Media Table exports from
Box as the *reference/source-of-truth* side — Redshift (`ripple_curated`) is now the canonical reference point.
Box is still the correct place to look for the **partner-reported file** (the other side of the comparison).

## THIS ENVIRONMENT (verified 2026-09-04 — read before running)

- **MCP server is `redshift-ripple`, and the SQL tool is `redshift-ripple___execute_query`** (parameters:
  `query`, `limit`). There is NO `redshift-custom` server and NO tool named `query` — older versions of this
  skill referenced those names; they do not exist here.
- **`redshift-ripple___list_schemas` returns an empty array.** Harmless. Use `list_tables` (with
  `schema: "ripple_curated"`) or go straight to `execute_query`.
- **Box mount is live** at `~/Library/CloudStorage/Box-Box/Services External Marketing/xLOB Analytics/Operational/Weekly QA Process/Partner Files/`.
  Note the `Week End` folder naming is inconsistent (`Week End 2026.08.29` mostly, but also `Week End 07-26-2026`)
  — sort carefully when picking "most recent"; don't assume one format.
- **No pandas, no openpyxl, and `pip install` is BLOCKED** by the bash sandbox in every location tried
  (`/tmp`, the working folder, `--user`) — the sandbox pattern-matches on `pip install` itself, so creating a
  venv does not help. `/opt/anaconda3` does not exist. Available interpreters: `/usr/bin/python3` and
  `/opt/homebrew/bin/python3`, both stdlib-only.
  - **For CSV files:** use stdlib `csv`. This is fine and preferred.
  - **For `.xlsx` files:** read them by unzipping the XML with stdlib (`zipfile` +
    `xml.etree.ElementTree`) — see the recipe under "Reading .xlsx without openpyxl" below.
  - If a workbook is too complex for the stdlib approach (merged cells, pivot caches, many sheets), tell the
    user it needs `openpyxl` installed from an external Terminal (outside the sandbox) rather than guessing.
- **Only certain paths are writable.** `native-tools___file_write` can only write inside the conversation
  working folder or a bookmarked directory; `/tmp` is outside the bash sandbox entirely. Use the working folder
  for intermediate files, and bash (`mkdir`/`cp`/heredoc) for anything outside it.
- **Large query results get persisted to disk** instead of returned inline, with a `_persisted_to` path in the
  response. That's normal for ID+date-grain pulls. Read/aggregate the JSON from that path with
  `/usr/bin/python3`; don't try to re-run the query smaller just to see it inline.
- **Do NOT do arithmetic by hand.** All sums, diffs, and % diffs must be computed in SQL or in a Python script
  so they're verifiable.

### Reading .xlsx without openpyxl (stdlib recipe)
```python
import zipfile, re
from xml.etree import ElementTree as ET
NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
z = zipfile.ZipFile(path)
# 1. sheet names: xl/workbook.xml <sheet name=...>, resolve r:id via xl/_rels/workbook.xml.rels
# 2. shared strings: xl/sharedStrings.xml -> list of <si> joined <t> text
# 3. cells: xl/worksheets/sheetN.xml <c r="B4" t="s"><v>idx</v></c>
#    t="s" -> sharedStrings[int(v)]; t="inlineStr" -> join <t>; else numeric literal
# 4. map column letters -> index so blank cells don't shift columns
```
**Dates in .xlsx are Excel serials**, not strings. Convert with
`datetime.date(1899,12,30) + datetime.timedelta(days=int(float(serial)))`.

## When to use this skill

Trigger phrases: "audit", "compare these two files", "QA the [Partner] data", "how big is the difference",
"discrepancies between", or any request that names a partner file (Reddit, Snapchat, TikTok, Meta, Google,
Wondery, LockedOn, Uber, etc.) to be checked against Ripple/internal data.

## Step-by-step workflow

### 1. Locate the partner file
- Targeted `ls` down the known folder chain — Box-mounted CloudStorage paths are slow and `find`/`mdfind` can
  hang. Never broad-search Box.
- **Partner folder names may not exactly match the partner's `srvs_partner` value** (e.g. "LockedOn" folder vs.
  `LockedOn (Audio)` in Redshift) — fuzzy-match casing/spacing, and treat the actual `srvs_partner` string as a
  separate thing to confirm in step 2.
- Expect new partner subfolders to appear over time without being told.
- **Inspect the file's real structure before assuming anything:**
  - Print the header row and a few sample rows. Print the column list.
  - For `.xlsx`, list all sheet names first — partner exports often have a summary sheet AND a raw
    per-day/per-ad sheet; use the raw one.
  - **Watch for preamble rows.** Google Ads exports have a title row and a date-range row *above* the real
    header (header is on row 3). Skip them explicitly.
  - **Check the file's actual date range — don't trust the filename or folder date.** A file in
    `Week End 2026.08.29` may be a 30-day pull (Reddit: 2026-06-13→07-12), a calendar month (Google Search:
    2026-08-02→08-31), or **cumulative fiscal-YTD** (Uber: 2025-12-28→2026-08-29). Derive the window from the
    data and query Redshift for exactly that window.
- **CSV parsing gotcha (bit us on Reddit):** partner CSVs have embedded commas inside quoted campaign/ad names.
  Naive comma-splitting (awk -F,) silently shifts columns and inflated Reddit spend ~6×. **Always use a real
  CSV parser.** A quick tell: count fields per row and check they're all equal.

### 2. Query Redshift via `redshift-ripple___execute_query`
- **Relevant tables live in the `ripple_curated` schema:**
  - `ripple_curated.paidmedia_snapshot_xlob` — cross-LOB digital paid media. Default table when comparing
    across multiple LOBs at once or when the LOB isn't known up front.
  - **Per-LOB variants** — one per `srvs_lob_code`, named `paidmedia_snapshot_<code>` (e.g.
    `paidmedia_snapshot_pay`, `_crd`, `_csh`). Use the LOB reference table below to look up the exact code —
    don't guess from the LOB name (Apple Arcade is `acd`, not `arc`).
  - `ripple_curated.offlinemedia_metrics` — offline/audio/print/OOH/DOOH. **Use this one, NOT
    `offlinemedia_metrics_audio`** — that's a broken view (stale `ripple_well_done` schema, errors on query).
    It does still appear in `list_tables`; ignore it.
  - `ripple_curated.crosschannel_metrics` — broader cross-channel rollup.
  - `paidmedia_sem_snapshot_<code>` tables also exist for SEM, alongside the `paidmedia_snapshot_<code>` ones.
    For Google Search QA, `paidmedia_snapshot_xlob` filtered to `srvs_partner = 'Google Search'` was correct
    and matched the SEM accounts exactly — no need for the `_sem_` tables.
  - `blue.kb_cln_srvs_partner`, `blue.kb_cln_srvs_partner_tags` — partner metadata lookups if needed.

### Authoritative LOB (Line of Business) reference table
Maps `srvs_lob` ↔ `srvs_lob_code` ↔ the `paidmedia_snapshot_<code>` table ↔ common aliases. **Always consult
this first** when a user names a LOB casually — match it here rather than guessing.

| srvs_lob | srvs_lob_code | srvs_lob_subcat | ripple_curated table | Common names / aliases |
|---|---|---|---|---|
| App Store | app | — | paidmedia_snapshot_app | App Store, app store |
| Apple Arcade | acd | — | paidmedia_snapshot_acd | Apple Arcade, Arcade, arcade, acd |
| Apple Books | bks | — | paidmedia_snapshot_bks | Apple Books, apple books, books |
| Apple Card | crd | — | paidmedia_snapshot_crd | Apple Card, apple card, card |
| Apple Cash | csh | — | paidmedia_snapshot_csh | Apple Cash, cash |
| Apple Creator Studio | acs | — | paidmedia_snapshot_acs | Apple Creator Studio, acs, creator studio |
| Apple Gift Card | gcd | — | paidmedia_snapshot_gcd | Apple Gift Card, gc, gift card |
| Apple Invites | evt | — | paidmedia_snapshot_evt | Apple Invites, invites, confetti |
| Apple Maps | map | — | paidmedia_snapshot_map | Apple Maps, maps |
| Apple Music | mus | — | paidmedia_snapshot_mus | Apple Music, music |
| Apple News+ | nws | — | paidmedia_snapshot_nws | Apple News+, news, news plus |
| Apple One | one | — | paidmedia_snapshot_one | Apple One, one |
| Apple Pay | pay | — | paidmedia_snapshot_pay | Apple Pay, pay |
| Apple Search Ads | asa | — | paidmedia_snapshot_asa | Apple Search Ads, asa, search ads |
| Apple Sports App | spa | — | paidmedia_snapshot_spa | Apple Sports App, sports app |
| Apple TV App | tva | — | paidmedia_snapshot_tva | Apple TV App, TV Transactional, tv |
| Apple TV Sports | spo | F1 / MLB / MLS | paidmedia_snapshot_spo | TV Sports, F1, MLS, MLB, Season Pass |
| TV+ Distribution | tvd | — | paidmedia_snapshot_tvd | TV+ Distribution, TV, Apple TV, tv (legacy — see note) |
| Wallet | wal | Identity | paidmedia_snapshot_wal | Wallet, identity |
| Wallet | wal | — | paidmedia_snapshot_wal | Wallet |
| iCloud | cld | — | paidmedia_snapshot_cld | iCloud |

Notes:
- **TV+ and TV+ Distribution have been consolidated** — no separate "TV+" LOB. The combined LOB is "TV" /
  "Apple TV" and maps to `tvd`. Treat "TV"/"Apple TV" as aliases for `tvd`, not `tva`.
- **`Apple TV App` (tva) is distinct from `tvd`** — `tva` campaigns are "TV Transactional." If a user says "TV
  Transactional," map to `tva`.
- **"TV" alone defaults to `tvd`** unless the user says "TV App"/"TV Transactional." When ambiguous, ask.
- **`Apple TV Sports` = `spo`**, and sports sub-brands roll up into it. Verified: Google Search's
  `Apple MLS Season Pass - SEM`, `Apple TV+ FNB - SEM`, and `F1 - SEM` accounts all map to `spo`. Uber's
  `Apple TV Sports` / `Apple TV MLS` likewise. `srvs_lob_subcat` (`F1`, `MLB`, `MLS`) segments within it.
- **Wallet has two rows** (with/without `srvs_lob_subcat = 'Identity'`) — same code, same table.
- If a user names a LOB not listed, confirm with
  `SELECT DISTINCT srvs_lob, srvs_lob_code FROM ripple_curated.paidmedia_snapshot_xlob WHERE srvs_lob ILIKE '%<name>%'`
  and tell the user it's new/unmapped.
- **Column schema:** `srvs_partner`, `srvs_lob`, `srvs_lob_code`, `srvs_geo_country`, `srvs_internal_id`,
  `srvs_mediabrief`, `srvs_config_name`, `date`, `ripple_calculated_mediacost` (spend),
  `ripple_calculated_mediaimpressions`, `ripple_calculated_mediaclicks`, plus the raw
  `partner_spend_net`/`partner_impressions`/`partner_clicks` and
  `adserver_spend_net`/`adserver_impressions`/`adserver_clicks`.
- **Do the filtering/aggregation in SQL, not by pulling raw rows into Python.** Aggregate `GROUP BY date` or
  `GROUP BY srvs_internal_id, date` server-side.
  ```sql
  SELECT date, SUM(ripple_calculated_mediacost) AS spend,
         SUM(ripple_calculated_mediaimpressions) AS impr,
         SUM(ripple_calculated_mediaclicks) AS clicks
  FROM ripple_curated.paidmedia_snapshot_xlob
  WHERE srvs_partner = 'Reddit' AND srvs_lob = 'Apple Pay' AND srvs_geo_country = 'United States'
  GROUP BY date ORDER BY date;
  ```
- **`srvs_geo_country` — ALWAYS filter to `United States`** unless the user asks otherwise. Partner files here
  are US-only; Ripple has international rows that inflate totals into false discrepancies.
- **Partner name variants are common and must be checked first** with
  `SELECT DISTINCT srvs_partner ... WHERE srvs_partner ILIKE '%<name>%'`. Ask which to include if ambiguous.
  Verified examples:
  - **Reddit** → `Reddit` (current, 118k rows), `reddit` (lowercase, 22k rows, ends 2025-05-24), and a
    malformed `10110001396, reddit`. Filtering `= 'Reddit'` silently drops the lowercase variant.
  - **Google** → `Google Search`, `Google`, `Google Demand Generation`, `Google Demand Gen`, `Google - YouTube`,
    `Gmail`, `GoogleTV`, `Google TV`, `Google Display Network`, plus comma-joined junk like
    `DataSeat, Google - YouTube`. These are genuinely different buys — do not merge them.
  - **Uber** → `Uber`, `Uber Eats`, `uber` (legacy, ended 2025-05).
  - **Wondery** → `Wondery`, `Wondery (Audio)`, `WONDERY`, `Wondery - TTD` (four separate values).
  - **LockedOn** → `Locked On` and `LockedOn (Audio)`.
- **Variants can reflect a real business change, not just sloppy tagging** — **Acast** has `ACAST ` (trailing
  space), `Acast`, and `Acast (Audio)` in `offlinemedia_metrics`; the switch to `Acast (Audio)` on
  **2026-04-20** marks Apple in-housing Acast from an agency. **Only use `Acast (Audio)` from 2026-04-20
  onward.** When a variant list shows a clean date cutover, ask if it's a known operational change.
- **Watch for garbage dates.** `srvs_partner = 'Google Search'` contains rows dated **2090-07-20**. Bound every
  query with an explicit `date BETWEEN` and report artifacts like this as a data-quality finding.

### 2a. Understand `srvs_config_name` before trusting `ripple_calculated_*` values
**Critical:** which raw field feeds each `ripple_calculated_*` column is determined by `srvs_config_name`, and
that determines whether a mismatch is a genuine discrepancy or expected behavior:

- Ends with **"Partner reporting"** → sourced from `partner_spend_net`/`partner_impressions`/`partner_clicks`.
  Redshift should already equal the partner file almost exactly, so a big gap is a **real red flag**.
- Ends with **"CM reporting"** → sourced from `adserver_*` (Campaign Manager, Apple's in-house ad server), NOT
  the partner's numbers. Do NOT call a gap a bug, and do NOT dismiss it as expected variance. Flag it as:
  **"Needs further review. Requires Campaign Manager reporting."** Show the `adserver_*` vs `partner_*`
  comparison for context, but the conclusion is the "needs further review" language.
- Contains **"Hybrid reporting"** → in practice behaves like "Partner reporting" for all three metrics
  (spend from `partner_spend_net`; impressions/clicks from `partner_*` too). Double-check against a live sample.
- **`CM | Rate Billing | Partner reporting`** (seen on Uber/Uber Eats App Store) — note the config string can
  contain BOTH "CM" and "Partner reporting". **The suffix is what matters:** this one ends in "Partner
  reporting", so it's partner-sourced and should match the file. It did, exactly. Don't misread the "CM" prefix
  as the CM-reporting case.
- **NULL `srvs_config_name` is a red flag in itself.** Rows with NULL config frequently also have NULL
  `srvs_mediabrief` and NULL impressions/clicks while carrying spend — these are usually duplicate/orphan rows
  (see the Apple One duplication gotcha below).

**Practical impact:**
- Pull `srvs_config_name` **at the same grain as the comparison** (per ID+date, not once per partner). A single
  partner can use different configs across LOBs, dates, and individual IDs.
  ```sql
  SELECT srvs_partner, srvs_lob_code, srvs_internal_id, date, srvs_config_name,
         ripple_calculated_mediacost, adserver_spend_net, partner_spend_net,
         ripple_calculated_mediaimpressions, adserver_impressions, partner_impressions,
         ripple_calculated_mediaclicks, adserver_clicks, partner_clicks
  FROM ripple_curated.paidmedia_snapshot_xlob
  WHERE srvs_partner = 'Reddit' AND date = '2026-06-20';
  ```

### 3. Match keys
- Default key is **`date`** alone, or **`srvs_internal_id` + `date`** for ad-level granularity. Confirm the ID
  format in both sources with a small sample before building the join.
- ID formats vary: `pay-b08-adg01613-crv00905` (Reddit, embedded at the end of the `Ad Name` column — extract
  with a regex), `srvs-app-440457686-249920627` (Uber, a clean `Metadata ID` column),
  `crd-sem-<placement>-<creative>`, or plain numerics.
- If the partner ID doesn't match directly, check whether it can be reconstructed from `Placement ID` +
  `Creative ID`, and **normalize to lowercase** — case mismatches (`crv00905` vs `CRV00905`) are common.
- **Only compare keys present in BOTH sources.** Report counts on each side and the common count, and
  explicitly call out keys unique to one side — never silently drop them.
- **If a large share of keys fail to match, test whether a non-key column is the culprit before concluding
  there's a gap.** On Uber, joining on `(Platform, id, date)` produced 455 file-only + 1,241 Ripple-only keys
  and a fake −$144k/+28.8% Uber Eats variance. Dropping `Platform` from the key matched **all 3,048 file keys
  with zero file-only** — the same `srvs-app-*` IDs are tagged `Uber Eats` in the file but `Uber` in Ripple.
  That's a partner-attribution mismatch worth reporting, not a delivery gap.
- **Also check whether the file mixes multiple partners' inventory.** The Google Search file's 26 accounts
  split into 13 `- SEM` accounts (the real Google Search buy, reconciled to +0.000%) and 13 non-SEM accounts
  ($4.79M, 1.18B impressions) that actually belong to `Gmail`, `Google - YouTube`, and `Google Demand
  Generation`. Comparing the file's grand total against `Google Search` would have been badly wrong. A tell:
  impressions wildly out of line with search-like CTR (~1% CTR on hundreds of millions of impressions).

### 4. Compute and report differences
For each common key compute `diff = redshift - partner` and `% diff = diff / partner * 100` for spend,
impressions, clicks. Present:
- **Always break out by `srvs_lob`/`srvs_lob_code` AND `srvs_mediabrief`** wherever available, even if not
  asked. Pull them in the same query (`GROUP BY srvs_lob_code, srvs_mediabrief`). Show null briefs explicitly
  as "(no brief tag)" rather than omitting the rows.
- **Overall totals** across all common keys.
- **A ranked table** by absolute spend diff, flagging whether the discrepancy is concentrated or spread evenly
  (systemic vs. isolated).
- If asked whether discrepancies are limited to specific dates, break down by date and describe the pattern.
- **Call out clean matches as clearly as gaps** — don't overstate problems when data reconciles.
- **Distinguish a spend-only gap from a delivery gap.** If impressions/clicks match exactly but spend doesn't,
  say so — that's ingestion or duplication, not missing delivery. (Impressions diff of exactly 0 across a
  segment is a strong signal.)
- **Look for offsetting diffs before calling something lost.** Reddit's `adg01891` was −$3,196 on 06-14 and
  +$2,200 on 06-15 — a date-shift, not lost data. Neighboring dates with opposite-sign diffs of similar
  magnitude mean misdated ingestion.
- Residual cents (a few dollars across millions) are **rounding**, not a discrepancy — partner files round
  cost to 2 decimals, Ripple stores 4. Say so instead of reporting it as a finding.

### Output style — findings summary
- Concise bullets, not paragraphs. State the finding, not the mechanics.
- Always end with a brief, direct recommendation ("File a Jira ticket for X" / "No action needed — clean
  match").
- **Classify every discrepancy explicitly as one or both of:**
  - **Date-level discrepancy** — the ID(s) exist in Ripple and mostly match, but specific *dates* in the
    partner file are missing/zeroed in Ripple. Report as: "Date-level gap — missing from Ripple: [dates]" and
    name the affected ID(s).
  - **Metadata ID-level discrepancy** — an entire ID is missing from Ripple across all dates, OR one ID's
    totals are off while all others match. Report as: "ID-level gap — [ID] missing/mismatched entirely" and
    note that other IDs reconciled cleanly (if true).
  - If both appear, report them as separate labeled findings.
- Do not restate the `srvs_config_name` sourcing logic in the summary — that reasoning is for investigation.
  Surface only the conclusion, the classification, and the next step.

### Standard table format (always use this layout)
Every comparison table — totals, LOB/brief breakdowns, per-ID, per-date — uses this **exact** structure:
- **Metric order is always Spend, Impressions, Clicks.**
- **Each metric shows FOUR sub-columns in order: Partner value, Ripple value, Diff, % Diff** (Diff = Ripple −
  Partner). The **% Diff column is mandatory** — never omit it, even for a single-segment table.
- **Every top-level results table has Partner as the first column**, one row per partner, even for a single
  partner.
- **Top-level summary layout (produce this FIRST, before deeper breakdowns):** `Partner`, `Partner Spend`,
  `Ripple Spend`, `Spend Diff`, `Spend % Diff`, `Partner Impressions`, `Ripple Impressions`, `Impressions
  Diff`, `Impressions % Diff`, `Partner Clicks`, `Ripple Clicks`, `Clicks Diff`, `Clicks % Diff` — grouped by
  metric, preserving Spend → Impressions → Clicks.
- **With one partner and one LOB, still lead with the standard top-level table** rather than a
  rows-are-metrics layout.
- **When breaking out multiple LOBs/briefs/placements/dates**, use the same columns with the segment
  identifier as the first column — **segments are rows, metrics are columns**. Never lay out multi-segment
  tables as one row per metric.
- Apply this identically to every table in the response.

## Gotchas learned from prior runs
- **Duplicate rows with NULL `srvs_config_name` inflating spend (Uber, Apple One).** Every `srvs-one-*` ID+date
  had **5 rows in Ripple**: one correct row (matching the file, valid config + brief) plus **4 duplicates with
  NULL config, NULL brief, NULL impressions/clicks but real spend** — inflating `one` spend +$786,643
  (+2,483%) while impressions and clicks matched to zero. **If spend is wildly high but impressions/clicks
  match exactly, check for duplicate rows at the ID+date grain first** (`COUNT(*) OVER (PARTITION BY
  srvs_internal_id, date)`). Recommend a Jira ticket to de-duplicate.
- **Partner spend $0/null in Ripple while impressions/clicks flow fine** — check `partner_spend_net` directly,
  not just `ripple_calculated_mediacost`. If `partner_spend_net` is $0/null on every row for a placement while
  delivery is populated, call it out concisely as: **"Partner spend hasn't properly ingested to Ripple for this
  placement,"** and recommend a **Jira ticket to investigate spend ingestion**. Seen on Hybrid configs and on
  Uber's `srvs-wal-447543578-255878638` / `srvs-wal-447882474-256678635` (−$48.3k, impressions diff exactly 0).
  Distinct from the "CM reporting" case, which points to Campaign Manager, not a Jira-worthy ingestion bug.
- **Always check `srvs_config_name` before calling a gap a bug** — see 2a. "CM reporting" → "Needs further
  review. Requires Campaign Manager reporting."
- **Rows with valid IDs/briefs but all-NULL metrics.** `Google Search` had `nws` and `acd` rows with valid
  `srvs_internal_id`s and briefs but NULL `ripple_calculated_*`, `partner_spend_net` AND `adserver_spend_net`
  across all 28 rows, with no corresponding account in the partner file. Nothing under-reported, but they're
  orphaned metadata rows worth a low-priority ticket.
- **`offlinemedia_metrics_audio` is a broken view** — always use `offlinemedia_metrics`.
- **A partner's ID scheme may not match `srvs_internal_id` at all** (Wondery's `P3003xxx` IDs). If a large
  chunk fails to match even after case normalization, treat it as a genuine finding (ingestion/mapping gap) and
  report unmatched spend/impressions/clicks separately — but first rule out a key-composition problem (see the
  Uber `Platform` case in step 3).
- **Box CloudStorage paths:** `find`/`mdfind` are slow/hang; prefer targeted `ls`.
- **Sanity check exact string values** (`srvs_partner`, `srvs_lob`, `srvs_lob_code`) by sampling first — never
  assume capitalization/spelling from the user's phrasing.
- **Credentials:** never print connection strings or passwords into chat output.

## Reference: verified reconciliation results (baseline for regressions)
| Partner | Window | Verdict |
|---|---|---|
| Reddit × Apple Pay | 2026-06-13→07-12 | −1.88% spend. Date-level gap on `adg01891` (06-14 shifted to 06-15; 06-17 shortfall; 06-19 zeroed). 143/148 IDs clean. |
| Google Search (SEM only) | 2026-08-02→08-31 | +$7.87 on $3.18M (+0.000%), impressions exact across all 11 LOBs. Cleanest baseline. |
| Uber + Uber Eats | 2025-12-28→2026-08-29 (FYTD) | Apple One +$786.6k from row duplication; Wallet −$48.3k spend ingestion; `Platform` attribution mismatch. `pay`/`csh`/`app`/`spo` clean. |
