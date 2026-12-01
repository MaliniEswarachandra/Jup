# Jupiter API Pipeline — Production Deployment Runbook

**Owner:** Jason Dickey
**Author:** Malini Eswarachandra
**Service:** Jupiter Analytics API Pipeline
**Scope:** Local Docker build/run verification, then Vessel build & push to `docker.apple.com` registry
**Last updated:** 2026-08-25

---

## 1. Purpose

This runbook describes the standard operating procedure for deploying changes to the Jupiter API Pipeline. It covers two stages:

1. **Local validation** — build and run the container locally via Docker to confirm the change works before pushing.
2. **Production publish** — build via **Vessel** (Apple's multi-arch/registry-aware build tool) and push the image to the internal Apple registry.

---

## 2. Prerequisites

| Requirement | Notes |
|---|---|
| Docker Desktop / Docker Engine installed and running | Used for local build + smoke test |
| Vessel CLI installed and authenticated to `docker.apple.com` | Required for the registry push step |
| Valid `AUTH_TOKEN` | Time-limited credential for `main.py`. **Never commit or share this token.** Store it in a secrets manager (e.g., macOS Keychain, `.env` file excluded from git, or an internal vault) and inject at runtime. |
| Access to `docker.apple.com/meswarachandra/jupiteranalytics` repo | Push permissions on the target namespace |
| Clean working tree / merged PR | Only deploy code that has passed review and CI |

> ⚠️ **Secret hygiene:** The `AUTH_TOKEN` shown in earlier examples must be rotated if it has ever been pasted into a chat, ticket, Slack message, or shared terminal log. Do not hardcode it into scripts, Dockerfiles, or shell history that gets synced/backed up.

---

## 3. Stage 1 — Local Build & Smoke Test (Docker)

### 3.1 Build the image (no cache)

```bash
docker build --no-cache -t jupiteranalytics .
```

- `--no-cache` forces a fully clean build — use this for deploys to avoid stale layers masking a real dependency/config issue.
- Run this from the repo root (where the `Dockerfile` lives).

**Expected outcome:** Build completes with exit code `0`. Watch for dependency install failures or `COPY`/`ADD` path errors — these usually indicate an out-of-date `Dockerfile` relative to repo structure changes.

### 3.2 Run the container locally

```bash
docker run -it --rm \
  -e AUTH_TOKEN=<YOUR_SECRET_TOKEN> \
  main.py
```

- `-it` — interactive TTY, useful for watching logs live during validation.
- `--rm` — auto-removes the container on exit; keeps your local Docker environment clean.
- `-e AUTH_TOKEN=...` — injects the auth token as an environment variable at runtime (never bake it into the image).

> Note: as written, `main.py` is passed as the run target, not `jupiteranalytics` — confirm this matches your `Dockerfile`'s `ENTRYPOINT`/`CMD` convention. If `main.py` is meant to be an argument to the entrypoint (not the image name), double check the command is targeting the image you just built (`jupiteranalytics`), e.g.:
> ```bash
> docker run -it --rm -e AUTH_TOKEN=<YOUR_SECRET_TOKEN> jupiteranalytics main.py
> ```

**Recommended: use a local `.env` file instead of inline secrets**

```bash
docker run -it --rm --env-file .env.local jupiteranalytics
```

**Expected outcome:** Pipeline runs end-to-end against target data/API without errors. Confirm logs show successful auth, expected record counts, and a clean exit.

**Do not proceed to Stage 2 until local validation passes.**

---

## 4. Stage 2 — Production Build & Publish (Vessel)

### 4.1 Build for target architecture

```bash
vessel build --arch amd64 --tag docker.apple.com/meswarachandra/jupiteranalytics .
```

- `--arch amd64` — explicitly targets amd64; confirm this matches production compute (if prod runs on arm64/Graviton-equivalent, adjust accordingly).
- `--tag` — sets the fully-qualified image name pointing at the internal registry namespace.

**Expected outcome:** Vessel reports a successful build and prints the resulting image ID/tag.

> Tip: consider tagging with a version or commit SHA in addition to (or instead of) the mutable default tag, e.g. `--tag docker.apple.com/meswarachandra/jupiteranalytics:2026-08-25-<shortsha>`, so you can roll back to a specific known-good image.

### 4.2 Push to the registry

```bash
vessel push docker.apple.com/meswarachandra/jupiteranalytics
```

**Expected outcome:** Push completes successfully; image is now available in `docker.apple.com/meswarachandra/jupiteranalytics` for the production environment to pull.

---

## 5. Post-Deploy Verification

- [ ] Confirm the new image tag/digest appears in the registry.
- [ ] Trigger (or wait for) the production environment to pull the new image.
- [ ] Check production logs/monitoring for the Jupiter API Pipeline job's first post-deploy run.
- [ ] Validate downstream data (e.g., campaign/forecast tables in `GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP`) reflect the expected pipeline output.
- [ ] Notify stakeholders / update deployment log or ticket with the image tag deployed.

---

## 6. Rollback Procedure

If the new deployment causes failures:

1. Identify the last known-good image tag/digest in `docker.apple.com/meswarachandra/jupiteranalytics`.
2. Redeploy the prior tag via the production deployment mechanism (repoint the service at the previous digest — no rebuild needed if you tagged by commit SHA).
3. If no prior tag was retained, rebuild from the last known-good commit using Steps 3–4 above.
4. Document the incident and root cause before re-attempting the failed deploy.

---

## 7. Quick Reference (Copy/Paste)

```bash
# --- Local validation ---
docker build --no-cache -t jupiteranalytics .
docker run -it --rm --env-file .env.local jupiteranalytics main.py

# --- Production publish ---
vessel build --arch amd64 --tag docker.apple.com/meswarachandra/jupiteranalytics .
vessel push docker.apple.com/meswarachandra/jupiteranalytics
```

---

## 8. Security Notes

- Never pass long-lived or sensitive tokens as plaintext CLI arguments in shared terminals, screen shares, tickets, or chat — they persist in shell history, logs, and scrollback.
- Prefer `--env-file` or a secrets manager integration over inline `-e VAR=value` for anything sensitive.
- Rotate `AUTH_TOKEN` immediately if it has ever been exposed outside a secured secrets store.
- Restrict push access to `docker.apple.com/meswarachandra/jupiteranalytics` to authorized deployers only.
