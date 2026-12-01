# Jupiter Data Pipelines and Analytics — Technical Design Document

## 1. Overview

This document describes the technical design of the **Jupiter Data Pipeline**, an ETL system that extracts campaign, allocation, and forecast data from the **Jupiter Campaigns API**, loads it into **Snowflake** (`GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP`), transforms it into curated reporting marts, and surfaces the results in **Tableau** dashboards for PMO/Jupiter campaign reporting. The pipeline is containerized, deployed via an internal CI/CD toolchain (Vessel + ACAI Studio on Kubernetes), and includes a dedicated data validation and alerting framework.

## 2. Goals

- Reliably ingest paginated campaign data (500 records/call) from multiple Jupiter API endpoints.
- Standardize and load raw data into Snowflake as a system of record ("landing/raw" tables).
- Transform raw data into curated, query-optimized reporting tables/views for downstream consumption.
- Provide automated data quality validation at both the ingestion (API) and reporting layers.
- Alert and surface pipeline health via monitoring dashboards and an alerting service.
- Run as a repeatable, containerized job deployable to Kubernetes with minimal manual intervention.

## 3. High-Level Architecture

The system is organized into three logical stages: **Build & Deploy (CI/CD)**, **Data Pipeline & Consumption**, and **Data Validation Framework**.

```
┌─────────────────────────── Build & Deploy — CI/CD Pipeline ───────────────────────────┐
│  Docker Image → Vessel Build & Push → ACAI Studio (KubeOperator on Kubernetes)        │
└───────────────────────────────────────────────────────────────────────────────────────┘

┌────────────────────────────── Data Pipeline and Consumption──────────────────────────── ┐
│ Jupiter APIs → [ETL Pipeline → Snowflake Tables] → Reporting Tables/Views → Tableau     │
│  (Source)      (Deployed & run via Docker/Vessel/ACAI Studio) (Semantic)  (Consumption) │
└─────────────────────────────────────────────────────────────────────────────────────────┘

┌───────────────────────────────── Data Validation Framework ───────────────────────────┐
│ API Data Validation ──► API Validation Log Table ──► Monitoring Dashboards            │
│ Reporting DQ Checks  ──► Data Quality Log Table   ──► Alerting Service                │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

### 3.1 Build & Deploy — CI/CD Pipeline

| Component | Responsibility |
|---|---|
| **Docker Image** | Packages the ETL code and its dependencies (Python, pandas, Snowflake connector, certs) into a container image. Includes: `Dockerfile`. |
| **Vessel Build & Push** | Builds the Docker image and pushes it to the internal container registry (`Vessel Build`, `Vessel Push`, `Registry`). |
| **ACAI Studio** | Orchestrates deployment via **KubeOperator**, runs the containerized ETL job on Kubernetes (`ACAI Studio`, `KubeOperator`, `K8s/ETL`). |

This gives a repeatable path from source code → image → scheduled/triggered Kubernetes job execution.

### 3.2 Data Pipeline and Consumption

**Source System — Jupiter APIs**
- REST/API endpoints exposing operational campaign source data.
- Multiple endpoints, each paginated at **500 records per call**.

**Extract-Transform-Load (ETL Pipeline)** — *deployed and run via Docker/Vessel/ACAI Studio*
- Extract from API, clean and standardize records, then load into Snowflake.
- Implemented in Python (pandas) via `connectors/`, `parsers/`, `loaders/`, `transforms/` modules and orchestrated from `campaigns_main.py` / `main.py`.

**Snowflake Tables (Landing/Raw/Stage)**
- Ingested source tables (naming convention `pmo_jupiter_*`) act as the system of record for raw ingested data.
- Loaded/upserted by the loaders using credentials stored via `acm.sfsec` / `.env`.

**Transformation Layer / Semantic Layer — Reporting Tables/Views**
- SQL procedures, views, and curated data marts built on top of the raw tables, tailored to specific reporting requirements (forecasts, capacity planning, campaign variants, etc.).

**Consumption Layer — Tableau Dashboards**
- Business dashboards query the curated marts directly for reporting and insight generation.

### 3.3 Data Validation Framework

Two parallel validation tracks feed logging, monitoring, and alerting:

1. **API Data Validation**
   - Validates connectivity and payload integrity from Jupiter API calls during extraction.
   - Results written to the **Data Validation and Reporting API Validation Log Table** in Snowflake.
   - Surfaced via **Monitoring Dashboards**.

2. **Reporting Table Data Quality Checks**
   - Validates data quality (completeness, freshness, referential integrity) of the curated reporting tables/views after transformation.
   - Results written to the **Data Validation and Reporting Data Quality Log Table** in Snowflake.
   - Surfaced via an **Alerting Service** for proactive issue notification.

Both log tables capture successful connections/loads as well as errors, consistent with the pipeline's existing logging practice.

## 4. Code / Repository Structure

```
data_processing/
├── connectors/            # API & Snowflake connection handling
├── loaders/                # Load logic — writes transformed data into Snowflake
├── parsers/                 # Parses/normalizes raw Jupiter API responses
├── transforms/              # Business logic: campaigns, variants, projects, forecast
├── utils/
│   ├── common_functions.py  # Shared helper functions
│   └── logger.py            # Logging utilities
├── input_files/
│   └── allocations.csv      # Static/reference allocation data
├── logs/                    # Runtime log output
├── test/                    # Unit/integration tests
├── trust-apple-corp-root-cas/ # Corporate root CA certs for TLS trust
├── campaigns_main.py        # Entry point for campaign ETL flow
├── main.py                  # Primary pipeline entry point
├── onetime.py                # One-off/ad-hoc scripts
├── logging_config.py         # Logging configuration
├── Dockerfile                 # Container build definition
├── acm.sfsec                  # Snowflake secrets/config file
├── .env / .gitignore           # Environment config & VCS exclusions
└── README.md
```

This structure separates **connectors** (I/O), **parsers** (raw → structured), **transforms** (business/domain logic), and **loaders** (structured → Snowflake), with **utils** providing cross-cutting logging and helper functions — enabling independent testing and reuse across the campaigns, variants, projects, and forecast data domains.

## 5. Data Flow Summary

1. `main.py` / `campaigns_main.py` triggers a run (scheduled or ad hoc via container job on Kubernetes).
2. **Connectors** call Jupiter API endpoints, paging through results 500 records at a time.
3. **API Data Validation** checks each response; results logged to the API Validation Log Table.
4. **Parsers** normalize raw JSON into structured records.
5. **Transforms** apply business logic (campaigns, variants, projects, forecast, capacity planning).
6. **Loaders** write standardized records into Snowflake `pmo_jupiter_*` raw tables.
7. SQL procedures/views build curated Reporting Tables/Views (semantic layer) from raw tables.
8. **Reporting Table Data Quality Checks** validate the curated layer; results logged to the Data Quality Log Table, triggering the Alerting Service on failures.
9. **Tableau Dashboards** query the curated marts for business reporting and insights.
10. **Monitoring Dashboards** surface ongoing API validation health.

## 6. Deployment

- Code is containerized (`Dockerfile`) and built/pushed via **Vessel**.
- **ACAI Studio** deploys and operates the container on **Kubernetes** using **KubeOperator**.
- Secrets (Snowflake credentials, API keys) are managed via `.env` and `acm.sfsec`, not committed to VCS (`.gitignore`).
- TLS trust to internal endpoints is established via the `trust-apple-corp-root-cas` bundle.

## 7. Security & Configuration

- Snowflake credentials stored in `acm.sfsec` and environment variables (`.env`), excluded from version control.
- API/Snowflake connection details isolated in `connectors/` and `snowflake_config` module for centralized management.
- Corporate root CA trust bundle ensures secure TLS communication with internal Apple endpoints.

## 8. Monitoring & Alerting

- **Monitoring Dashboards**: visualize API validation log data (success rates, error trends, connectivity issues).
- **Alerting Service**: triggered by data quality log table entries to notify owners of failed/degraded reporting-layer data quality checks, enabling faster remediation.

## 9. Future Considerations

- Automate CI/CD triggers (e.g., on merge to main) rather than manual Vessel builds.
- Expand data quality checks to include schema drift detection on Jupiter API responses.
- Add retry/backoff handling for paginated API calls at the connector level.
- Consider incremental loads to reduce Snowflake write volume for large campaign datasets.
