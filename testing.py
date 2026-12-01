"""
Reusable template to deploy and execute many Snowflake stored procedures.

Requirements:
    pip install snowflake-connector-python
    IDMSAPI (internal Apple module providing OAuth-based Snowflake auth)

Design:
    * get_connection()          -> one common connection factory (IDMSAPI OAuth)
    * deploy_and_execute_proc() -> one common runner for ANY procedure
    * PROCEDURES                -> a registry; add as many procs as you like
"""

import sys
from datetime import datetime
from snowauth.idms_oauth_api import IDMSAPI


# ----------------------------------------------------------------------------
# Global connection / access settings
# ----------------------------------------------------------------------------
ROLE     = "GBI_MARKETING_BAP_DB_CEP_ITS_BIZ_APP_MAIN_ROLE"
DATABASE = "GBI_MARKETING_BAP_DB"
SCHEMA   = "CEP_ITS_BIZ_APP"

ACCESS_PROFILE = {
    "email":            "m_eswarachandra@apple.com",
    "apple_connect_id": "meswarachandra",
    "sf_env":           "ist-gbi",
    "sf_warehouse":     "",
    "sf_database":      DATABASE,
    "sf_schema":        SCHEMA,
    "sf_role":          ROLE,
}


# ----------------------------------------------------------------------------
# COMMON FUNCTION 1: connection factory
# ----------------------------------------------------------------------------
def get_connection():
    """Build a Snowflake connection using the internal IDMSAPI OAuth flow."""
    return IDMSAPI.get_snowflake_connection(ACCESS_PROFILE)


# ----------------------------------------------------------------------------
# COMMON FUNCTION 2: deploy (optional) + execute any stored procedure
# ----------------------------------------------------------------------------
def deploy_and_execute_proc(conn, name, create_sql=None, call_sql=None):
    """
    Run a single stored procedure on an existing connection.

    Args:
        conn        : an open Snowflake connection (reused across procs)
        name        : friendly name for logging
        create_sql  : CREATE OR REPLACE PROCEDURE DDL (None = skip deploy)
        call_sql    : the CALL statement (defaults to CALL <db>.<schema>.<name>())

    Returns:
        The scalar string returned by the procedure (e.g. "SUCCESS | ..."),
        or None if the proc returns nothing.
    """
    call_sql = call_sql or f"CALL {DATABASE}.{SCHEMA}.{name}()"
    cur = conn.cursor()
    try:
        # Deploy / refresh the procedure if DDL was supplied.
        if create_sql:
            print(f"[{name}] Creating (or replacing) stored procedure ...")
            cur.execute(create_sql)

        # Execute the procedure.
        print(f"[{name}] Calling stored procedure ...")
        cur.execute(call_sql)
        row = cur.fetchone()
        result = row[0] if row else None

        print(f"[{name}] === Procedure result ===")
        print(f"[{name}] {result}")
        return result
    finally:
        cur.close()


# ----------------------------------------------------------------------------
# Procedure registry — add as many entries as you need.
# ----------------------------------------------------------------------------
CAMPAIGN_AGGREGATE_DDL = """
CREATE OR REPLACE PROCEDURE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_aggregate()
RETURNS VARCHAR
LANGUAGE SQL
EXECUTE AS CALLER
AS $$
DECLARE
    v_start_time                    TIMESTAMP_NTZ;
    v_end_time                  TIMESTAMP_NTZ;
    v_status                    VARCHAR;
    v_row_count                     NUMBER;
    v_dup_grain_count               NUMBER;
    v_null_campaign_id_count        NUMBER;
    v_null_obfuscated_id_count      NUMBER;
    v_null_name_count               NUMBER;
    v_null_lob_count                NUMBER;
    v_negative_capacity_count       NUMBER;
    v_flag_date_mismatch_count      NUMBER;
    v_missing_dri_count             NUMBER;
    v_missing_dri_pct               FLOAT;
    v_missing_dri_pct_rounded       FLOAT;
    v_missing_dri_detail            VARCHAR;
    v_missing_capacity_count        NUMBER;
    v_missing_capacity_pct          FLOAT;
    v_missing_capacity_pct_rounded  FLOAT;
    v_missing_capacity_detail       VARCHAR;
    v_date_order_violation_count    NUMBER;
    v_cd_max_run_dt                 TIMESTAMP_NTZ;
    v_cab_max_run_dt                TIMESTAMP_NTZ;
    v_cami_max_run_dt               TIMESTAMP_NTZ;
    v_cc_max_run_dt                 TIMESTAMP_NTZ;
    v_vc_max_run_dt                 TIMESTAMP_NTZ;
    v_now_pst                       TIMESTAMP_TZ;
    v_agg_run_dt_pst                VARCHAR;
    v_cd_distinct_campaign_count    NUMBER;
    v_rows_dropped                  NUMBER;
    v_rows_dropped_pct              FLOAT;
    v_rows_dropped_pct_rounded      FLOAT;
    v_rows_dropped_detail           VARCHAR;
    v_warnings                      VARCHAR DEFAULT '';
    v_overall_status                VARCHAR DEFAULT 'PASS';
    v_run_id                        VARCHAR;
BEGIN
    SELECT CONVERT_TIMEZONE('America/Los_Angeles', CURRENT_TIMESTAMP::TIMESTAMP_NTZ) INTO v_start_time;
     v_run_id := UUID_STRING();

    -- ============================================================
    -- STEP 1: CREATE AGG TABLE
    -- ============================================================
    CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_aggregate AS
    SELECT
        CD.TARGETED_DATE_START,
        CD.OBFUSCATED_ID,
        CD.ID                   AS CAMPAIGN_ID,
        CD.NAME,
        CD.LOB,
        CD.LIFECYCLE,
        CD.CAMPAIGN_TYPE,
        CD.STATE,
        CD.REQUEST_CATEGORY,
        CD.CLASSIFICATION,
        MAX(CASE
            WHEN (WBS.TYPE = 'CampaignAnalytics' AND WBS.TASK_NAME = 'Forecast Completed' AND WBS.COMPLETED = TRUE)
              OR (CAFK.AMOUNT IS NOT NULL AND CAFK.AMOUNT >= 0)
              OR (CD.COMPUTED_TAGS LIKE '%ga_forecast_unavailable%')
            THEN TRUE ELSE FALSE
        END)                    AS FORECAST_COMPLETED,

        MAX(CASE
            WHEN CAMI.ANALYSIS_ETA IS NOT NULL
            THEN TRUE ELSE FALSE
        END)                    AS MEASUREMENT_INTENT_COMPLETED,

        MAX(CASE
            WHEN (CD.COMPUTED_TAGS LIKE '%ga_metadata_verified%')
              OR (WBS.TYPE = 'CampaignAnalytics' AND WBS.TASK_NAME = 'Metadata Verified' AND WBS.COMPLETED = TRUE)
            THEN TRUE ELSE FALSE
        END)                    AS METADATA_VERIFIED,

        MAX(CASE
            WHEN (CD.COMPUTED_TAGS LIKE '%ga_measurable%')
              OR (CAMI.ID IS NOT NULL)
            THEN TRUE ELSE FALSE
        END)                    AS MEASURABLE,

        MAX(CASE
            WHEN (WBS.TYPE = 'CampaignAnalytics' AND WBS.TASK_NAME = 'Forecast Completed' AND WBS.COMPLETED = TRUE)
              AND CAFK.AMOUNT IS NULL
            THEN TRUE ELSE FALSE
        END)                    AS NO_MEASUREMENT_ENDPOINT_A,

     MAX(CASE
            WHEN (WBS.TYPE = 'CampaignAnalytics' AND WBS.TASK_NAME = 'Measurement Intent Created' AND WBS.COMPLETED = TRUE)
              AND CAMI.ANALYSIS_ETA IS NULL
            THEN TRUE ELSE FALSE
        END)                    AS NO_MEASUREMENT_ENDPOINT_B,
        

        MAX(CASE
        WHEN (WBS.TYPE = 'CampaignAnalytics' AND WBS.TASK_NAME LIKE 'Results Completed%' AND WBS.COMPLETED = TRUE)
        OR (RK.AMOUNT IS NOT NULL AND RK.AMOUNT >= 0)  OR (BK.AMOUNT IS NOT NULL AND BK.AMOUNT >= 0) OR (VK.AMOUNT IS NOT NULL AND VK.AMOUNT >= 0)
        THEN TRUE ELSE FALSE
        END)                    AS RESULTS_COMPLETED,


        -- Date aggregates
        MAX(CASE WHEN WBS.TYPE = 'CampaignAnalytics' AND WBS.TASK_NAME = 'Metadata Verified'          AND WBS.COMPLETED = TRUE THEN WBS.UPDATED_AT END) AS METADATA_COMPLETED_DATE,
        MAX(CASE WHEN WBS.TYPE = 'CampaignAnalytics' AND WBS.TASK_NAME = 'Forecast Completed'         AND WBS.COMPLETED = TRUE THEN WBS.UPDATED_AT END) AS FORECAST_COMPLETED_DATE,
        MAX(CASE WHEN WBS.TYPE = 'CampaignAnalytics' AND WBS.TASK_NAME = 'Results Completed'          AND WBS.COMPLETED = TRUE THEN WBS.UPDATED_AT END) AS RESULTS_COMPLETED_DATE,
        MAX(CASE WHEN WBS.TYPE = 'CampaignAnalytics' AND WBS.TASK_NAME = 'Measurement Intent Created' AND WBS.COMPLETED = TRUE THEN WBS.UPDATED_AT END) AS MEASUREMENT_INTENT_CREATED_DATE,

        CD.STRATEGY_DRI,
        CD.BUILD_DRI,
        CD.UAT_DRI,
        CD.AUDIENCE_DRI,
        CD.AUDIENCE_UAT_DRI,
        CD.FORECAST_DRI,
        CD.ANALYTICS_DRI,
        CD.ANALYSIS_DRI,

        -- Campaign capacity metrics
        SUM(CC.AUDIENCE_ACTUAL)             AS CAMPAIGN_AUDIENCE_ACTUAL_POINTS,
        SUM(CC.BUILD_ACTUAL)                AS CAMPAIGN_BUILD_ACTUAL_POINTS,
        SUM(CC.UAT_ACTUAL)                  AS CAMPAIGN_UAT_ACTUAL_POINTS,
        SUM(CC.AUDIENCE_UAT_ACTUAL)         AS CAMPAIGN_AUDIENCE_UAT_ACTUAL_POINTS,
        SUM(CC.AUDIENCE_ESTIMATED)          AS CAMPAIGN_AUDIENCE_ESTIMATED_POINTS,
        SUM(CC.BUILD_ESTIMATED)             AS CAMPAIGN_BUILD_ESTIMATED_POINTS,
        SUM(CC.UAT_ESTIMATED)               AS CAMPAIGN_UAT_ESTIMATED_POINTS,
        SUM(CC.AUDIENCE_UAT_ESTIMATED)      AS CAMPAIGN_AUDIENCE_UAT_ESTIMATED_POINTS,

        -- Variant capacity metrics
        SUM(VC.BUILD_ACTUAL)                AS VARIANT_BUILD_ACTUAL_POINTS,
        SUM(VC.UAT_ACTUAL)                  AS VARIANT_UAT_ACTUAL_POINTS,
        SUM(VC.BUILD_ESTIMATED)             AS VARIANT_BUILD_ESTIMATED_POINTS,
        SUM(VC.UAT_ESTIMATED)               AS VARIANT_UAT_ESTIMATED_POINTS,

        SUM(CC.AUDIENCE_ESTIMATED + CC.BUILD_ESTIMATED + CC.UAT_ESTIMATED + CC.AUDIENCE_UAT_ESTIMATED) AS CAMPAIGN_TOTAL_ESTIMATED,
        SUM(CC.AUDIENCE_ACTUAL    + CC.BUILD_ACTUAL    + CC.UAT_ACTUAL    + CC.AUDIENCE_UAT_ACTUAL)    AS CAMPAIGN_TOTAL_ACTUAL,

        MAX(CAMI.ANALYSIS_ETA)  AS ANALYSIS_ETA,
        TO_CHAR(
        CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP()),
        'YYYY-MM-DD"T"HH24:MI:SS"Z"'
        )  AS RUN_DT_PST
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_CAMPAIGN_DETAILS AS CD
    LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_base AS CAB
        ON  CD.ID = CAB.CAMPAIGN_ID
    LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_WBS AS WBS
        ON  CAB.ID = WBS.TASK_ID AND WBS.TYPE = 'CampaignAnalytics'
    LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent AS CAMI
        ON  CAB.ID = CAMI.CAMPAIGN_ANALYTICS_ID
    LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_forecast_kpis AS CAFK
        ON  CAB.ID = CAFK.CAMPAIGN_ANALYTICS_ID AND CAMI.ID = CAFK.MEASUREMENT_INTENT_ID
    LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_CAMPAIGN_CAPACITY AS CC
        ON  CD.OBFUSCATED_ID = CC.OBFUSCATED_ID
    LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_VARIANTS_CAPACITY AS VC
        ON  CD.ID = VC.CAMPAIGN_ID
    LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_CAMPAIGN_ANALYTICS_RESULTS_KPIS AS RK
        ON RK.MEASUREMENT_INTENT_ID = CAMI.ID AND RK.CAMPAIGN_ANALYTICS_ID = CAMI.CAMPAIGN_ANALYTICS_ID
    LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_results_branch_kpis AS BK
        ON BK.MEASUREMENT_INTENT_ID = CAMI.ID AND BK.CAMPAIGN_ANALYTICS_ID = CAMI.CAMPAIGN_ANALYTICS_ID
    LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_results_variant_kpis AS VK
        ON VK.MEASUREMENT_INTENT_ID = CAMI.ID AND VK.CAMPAIGN_ANALYTICS_ID = CAMI.CAMPAIGN_ANALYTICS_ID
    GROUP BY ALL;

    ------------------------------------------------------------------
    -- DQ CHECK 1 (CRITICAL): row count must not be zero
    ------------------------------------------------------------------
    SELECT COUNT(*) INTO v_row_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_aggregate;

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'ROW_COUNT_ZERO', 'COMPLETENESS',
         'CRITICAL', IFF(:v_row_count = 0, 'FAIL', 'PASS'), 'Row count: ' || :v_row_count::VARCHAR,
         :v_row_count, :v_row_count, NULL, NULL, :v_start_time, CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ,
         'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'PROD');


    IF (v_row_count = 0) THEN
        RETURN 'FAILED | RUN_ID: ' || v_run_id || ' | DQ CHECK: Row count is zero.';
    END IF;


    ------------------------------------------------------------------
    -- DQ CHECK 2 (CRITICAL): grain uniqueness on CAMPAIGN_ID
    ------------------------------------------------------------------
    SELECT COUNT(*) INTO v_dup_grain_count
    FROM (
        SELECT CAMPAIGN_ID, COUNT(*) AS c
        FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_aggregate
        GROUP BY 1
        HAVING COUNT(*) > 1
    );

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'GRAIN_UNIQUENESS', 'UNIQUENESS',
         'CRITICAL', IFF(:v_dup_grain_count > 0, 'FAIL', 'PASS'),
         :v_dup_grain_count::VARCHAR || ' duplicate rows on grain (CAMPAIGN_ID)',
         :v_dup_grain_count, :v_row_count, 0, :v_dup_grain_count, :v_start_time,
         CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'PROD');


        ------------------------------------------------------------------
    -- DQ CHECK 3 (CRITICAL/WARNING): null critical keys
    ------------------------------------------------------------------
    SELECT
        COUNT_IF(CAMPAIGN_ID IS NULL),
        COUNT_IF(OBFUSCATED_ID IS NULL),
        COUNT_IF(NAME IS NULL),
        COUNT_IF(LOB IS NULL)
    INTO v_null_campaign_id_count, v_null_obfuscated_id_count, v_null_name_count, v_null_lob_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_aggregate;

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'NULL_CRITICAL_KEYS', 'COMPLETENESS',
         'CRITICAL', IFF(:v_null_campaign_id_count > 0 OR :v_null_obfuscated_id_count > 0, 'FAIL', 'PASS'),
         'Null CAMPAIGN_ID: ' || :v_null_campaign_id_count::VARCHAR || ', Null OBFUSCATED_ID: ' || :v_null_obfuscated_id_count::VARCHAR,
         :v_null_campaign_id_count + :v_null_obfuscated_id_count, :v_row_count, 0,
         :v_null_campaign_id_count + :v_null_obfuscated_id_count,
         :v_start_time, CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'PROD');

    IF (v_null_campaign_id_count > 0 OR v_null_obfuscated_id_count > 0) THEN
        RETURN 'FAILED | RUN_ID: ' || v_run_id || ' | DQ CHECK: Null critical keys found. Null CAMPAIGN_ID: ' ||
               v_null_campaign_id_count::VARCHAR || ', Null OBFUSCATED_ID: ' || v_null_obfuscated_id_count::VARCHAR;
    END IF;

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'NULL_NAME', 'COMPLETENESS',
         'WARNING', IFF(:v_null_name_count > 0, 'WARN', 'PASS'), :v_null_name_count::VARCHAR || ' rows with NULL NAME',
         :v_null_name_count, :v_row_count, 0, :v_null_name_count, :v_start_time,
         CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'PROD');

    IF (v_null_name_count > 0) THEN
        v_warnings := v_warnings || ' | WARN: ' || v_null_name_count::VARCHAR || ' rows with NULL NAME';
        v_overall_status := 'WARN';
    END IF;

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'NULL_LOB', 'COMPLETENESS',
         'WARNING', IFF(:v_null_lob_count > 0, 'WARN', 'PASS'), :v_null_lob_count::VARCHAR || ' rows with NULL LOB',
         :v_null_lob_count, :v_row_count, 0, :v_null_lob_count, :v_start_time,
         CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'PROD');

    IF (v_null_lob_count > 0) THEN
        v_warnings := v_warnings || ' | WARN: ' || v_null_lob_count::VARCHAR || ' rows with NULL LOB';
        v_overall_status := 'WARN';
    END IF;

    ------------------------------------------------------------------
    -- DQ CHECK 4 (WARNING): negative capacity / effort totals
    ------------------------------------------------------------------
    SELECT COUNT_IF(
        CAMPAIGN_TOTAL_ACTUAL < 0 OR CAMPAIGN_TOTAL_ESTIMATED < 0
        OR VARIANT_BUILD_ACTUAL_POINTS < 0 OR VARIANT_UAT_ACTUAL_POINTS < 0
    ) INTO v_negative_capacity_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_aggregate;

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'NEGATIVE_CAPACITY_TOTALS', 'DOMAIN',
         'WARNING', IFF(:v_negative_capacity_count > 0, 'WARN', 'PASS'),
         :v_negative_capacity_count::VARCHAR || ' rows with negative CAMPAIGN/VARIANT capacity totals',
         :v_negative_capacity_count, :v_row_count, 0, :v_negative_capacity_count, :v_start_time,
         CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'PROD');

    IF (v_negative_capacity_count > 0) THEN
        v_warnings := v_warnings || ' | WARN: ' || v_negative_capacity_count::VARCHAR || ' rows with negative capacity totals';
        v_overall_status := 'WARN';
    END IF;

    ------------------------------------------------------------------
    -- DQ CHECK 5 (WARNING): flag/date logic consistency
    -- (a completed flag should have a corresponding completed date, and vice versa)
    ------------------------------------------------------------------
    SELECT COUNT_IF(
        (FORECAST_COMPLETED = TRUE AND FORECAST_COMPLETED_DATE IS NULL)
        OR (METADATA_VERIFIED = TRUE AND METADATA_COMPLETED_DATE IS NULL)
        OR (RESULTS_COMPLETED = TRUE AND RESULTS_COMPLETED_DATE IS NULL)
        OR (MEASUREMENT_INTENT_COMPLETED = TRUE AND MEASUREMENT_INTENT_CREATED_DATE IS NULL)
    ) INTO v_flag_date_mismatch_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_aggregate;

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'FLAG_DATE_CONSISTENCY', 'CONSISTENCY',
         'WARNING', IFF(:v_flag_date_mismatch_count > 0, 'WARN', 'PASS'),
         :v_flag_date_mismatch_count::VARCHAR || ' rows with a TRUE completion flag but NULL completion date',
         :v_flag_date_mismatch_count, :v_row_count, 0, :v_flag_date_mismatch_count, :v_start_time,
         CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'PROD');

    IF (v_flag_date_mismatch_count > 0) THEN
        v_warnings := v_warnings || ' | WARN: ' || v_flag_date_mismatch_count::VARCHAR || ' rows with flag/date mismatch';
        v_overall_status := 'WARN';
    END IF;

    

    ------------------------------------------------------------------
    -- DQ CHECK 6 (WARNING): join-loss / orphan check
    -- (DRI + capacity joins should populate for the vast majority of rows)
    ------------------------------------------------------------------
    SELECT
        COUNT_IF(STRATEGY_DRI IS NULL AND ANALYTICS_DRI IS NULL),
        COUNT_IF(CAMPAIGN_TOTAL_ESTIMATED IS NULL AND CAMPAIGN_TOTAL_ACTUAL IS NULL)
    INTO v_missing_dri_count, v_missing_capacity_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_aggregate;

    -- Pre-compute EVERYTHING outside the INSERT -- Snowflake''s VALUES
    -- clause parser rejects inline arithmetic, ROUND(), and string
    -- concatenation of computed values.
    v_missing_dri_pct              := 100.0::FLOAT * v_missing_dri_count::FLOAT      / v_row_count::FLOAT;
    v_missing_capacity_pct         := 100.0::FLOAT * v_missing_capacity_count::FLOAT / v_row_count::FLOAT;
    v_missing_dri_pct_rounded      := ROUND(v_missing_dri_pct, 2);
    v_missing_capacity_pct_rounded := ROUND(v_missing_capacity_pct, 2);
    v_missing_dri_detail           := v_missing_dri_count::VARCHAR || ' rows (' || ROUND(v_missing_dri_pct, 1)::VARCHAR || '%) missing all DRIs';
    v_missing_capacity_detail      := v_missing_capacity_count::VARCHAR || ' rows (' || ROUND(v_missing_capacity_pct, 1)::VARCHAR || '%) missing campaign capacity totals';

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'JOIN_LOSS_DRI', 'RECONCILIATION',
         'WARNING', IFF(:v_missing_dri_pct > 5.0, 'WARN', 'PASS'),
         :v_missing_dri_detail,
         :v_missing_dri_count, :v_row_count, 5.0, :v_missing_dri_pct_rounded,
         :v_start_time, CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'PROD');

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'JOIN_LOSS_CAPACITY', 'RECONCILIATION',
         'WARNING', IFF(:v_missing_capacity_pct > 5.0, 'WARN', 'PASS'),
         :v_missing_capacity_detail,
         :v_missing_capacity_count, :v_row_count, 5.0, :v_missing_capacity_pct_rounded,
         :v_start_time, CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'PROD');

    IF (v_missing_dri_pct > 5.0) THEN
        v_warnings := v_warnings || ' | WARN: ' || v_missing_dri_count::VARCHAR || ' rows missing all DRIs';
        v_overall_status := 'WARN';
    END IF;
    IF (v_missing_capacity_pct > 5.0) THEN
        v_warnings := v_warnings || ' | WARN: ' || v_missing_capacity_count::VARCHAR || ' rows missing capacity totals';
        v_overall_status := 'WARN';
    END IF;

     ------------------------------------------------------------------
    -- DQ CHECK 7 (WARNING): milestone date ordering sanity
    -- (metadata -> forecast/measurement intent -> results should be chronological when all present)
    ------------------------------------------------------------------
    SELECT COUNT_IF(
        (METADATA_COMPLETED_DATE IS NOT NULL AND FORECAST_COMPLETED_DATE IS NOT NULL AND METADATA_COMPLETED_DATE > FORECAST_COMPLETED_DATE)
        OR (FORECAST_COMPLETED_DATE IS NOT NULL AND RESULTS_COMPLETED_DATE IS NOT NULL AND FORECAST_COMPLETED_DATE > RESULTS_COMPLETED_DATE)
        OR (MEASUREMENT_INTENT_CREATED_DATE IS NOT NULL AND RESULTS_COMPLETED_DATE IS NOT NULL AND MEASUREMENT_INTENT_CREATED_DATE > RESULTS_COMPLETED_DATE)
    ) INTO v_date_order_violation_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_aggregate;

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'MILESTONE_DATE_ORDER', 'DOMAIN',
         'WARNING', IFF(:v_date_order_violation_count > 0, 'WARN', 'PASS'),
         :v_date_order_violation_count::VARCHAR || ' rows with out-of-order milestone dates',
         :v_date_order_violation_count, :v_row_count, 0, :v_date_order_violation_count, :v_start_time,
         CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'PROD');

    IF (v_date_order_violation_count > 0) THEN
        v_warnings := v_warnings || ' | WARN: ' || v_date_order_violation_count::VARCHAR || ' rows with out-of-order milestone dates';
        v_overall_status := 'WARN';
    END IF;

    ------------------------------------------------------------------
    -- DQ CHECK 8 (WARNING): source snapshot freshness / alignment (vs current PST time)
    ------------------------------------------------------------------
    SELECT MAX(RUN_DT_PST) INTO v_cd_max_run_dt   FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_CAMPAIGN_DETAILS;
    SELECT MAX(RUN_DT_PST) INTO v_cab_max_run_dt  FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_base;
    SELECT MAX(RUN_DT_PST) INTO v_cami_max_run_dt FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent;
    SELECT MAX(RUN_DT_PST) INTO v_cc_max_run_dt   FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_CAMPAIGN_CAPACITY;
    SELECT MAX(RUN_DT_PST) INTO v_vc_max_run_dt   FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_VARIANTS_CAPACITY;

    -- current time in PST (America/Los_Angeles handles PST/PDT DST automatically)
    v_now_pst := CONVERT_TIMEZONE('America/Los_Angeles', CURRENT_TIMESTAMP());

    IF (ABS(DATEDIFF('hour', TO_TIMESTAMP_TZ(v_cd_max_run_dt), v_now_pst)) > 24) THEN
        v_warnings := v_warnings || ' | WARN: CAMPAIGN_DETAILS snapshot is stale (>24h vs current PST time)';
        v_overall_status := 'WARN';
    END IF;
    IF (ABS(DATEDIFF('hour', TO_TIMESTAMP_TZ(v_cab_max_run_dt), v_now_pst)) > 24) THEN
        v_warnings := v_warnings || ' | WARN: CAMPAIGN_ANALYTICS_BASE snapshot is stale (>24h vs current PST time)';
        v_overall_status := 'WARN';
    END IF;
    IF (ABS(DATEDIFF('hour', TO_TIMESTAMP_TZ(v_cami_max_run_dt), v_now_pst)) > 24) THEN
        v_warnings := v_warnings || ' | WARN: MEASUREMENT_INTENT snapshot is stale (>24h vs current PST time)';
        v_overall_status := 'WARN';
    END IF;
    IF (ABS(DATEDIFF('hour', TO_TIMESTAMP_TZ(v_cc_max_run_dt), v_now_pst)) > 24) THEN
        v_warnings := v_warnings || ' | WARN: CAMPAIGN_CAPACITY snapshot is stale (>24h vs current PST time)';
        v_overall_status := 'WARN';
    END IF;
    IF (ABS(DATEDIFF('hour', TO_TIMESTAMP_TZ(v_vc_max_run_dt), v_now_pst)) > 24) THEN
        v_warnings := v_warnings || ' | WARN: VARIANTS_CAPACITY snapshot is stale (>24h vs current PST time)';
        v_overall_status := 'WARN';
    END IF;

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'SNAPSHOT_FRESHNESS_ALIGNMENT', 'FRESHNESS',
         'WARNING', IFF(:v_overall_status = 'WARN', 'WARN', 'PASS'),
         'Now(PST): ' || :v_now_pst || ', CD: ' || :v_cd_max_run_dt || ', CAB: ' || :v_cab_max_run_dt ||
         ', CAMI: ' || :v_cami_max_run_dt || ', CC: ' || :v_cc_max_run_dt || ', VC: ' || :v_vc_max_run_dt,
         0, :v_row_count, 24, NULL, :v_start_time, CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ,
         'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'PROD');

    ------------------------------------------------------------------
    -- DQ CHECK 9 (CRITICAL): RUN_DT_PST date must match current date
    ------------------------------------------------------------------
    SELECT MAX(RUN_DT_PST) INTO v_agg_run_dt_pst
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_aggregate;

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'SOURCE_SNAPSHOT_IS_TODAY', 'FRESHNESS',
         'CRITICAL', IFF(TO_DATE(:v_agg_run_dt_pst) != TO_DATE(CONVERT_TIMEZONE('America/Los_Angeles', CURRENT_TIMESTAMP())), 'FAIL', 'PASS'),
         'Aggregate RUN_DT_PST date: ' || TO_DATE(:v_agg_run_dt_pst)::VARCHAR, 0, :v_row_count, NULL, NULL,
         :v_start_time, CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'PROD');

    ------------------------------------------------------------------
    -- DQ CHECK 10 (WARNING): row-count reconciliation vs source CAMPAIGN_DETAILS
    -- (aggregate is built off LEFT JOINs on CD, so distinct campaigns should not shrink)
    ------------------------------------------------------------------
    SELECT COUNT(DISTINCT ID) INTO v_cd_distinct_campaign_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_CAMPAIGN_DETAILS;

    v_rows_dropped             := v_cd_distinct_campaign_count - v_row_count;
    v_rows_dropped_pct         := 100.0::FLOAT * v_rows_dropped::FLOAT / v_cd_distinct_campaign_count::FLOAT;
    v_rows_dropped_pct_rounded := ROUND(v_rows_dropped_pct, 2);
    v_rows_dropped_detail      := ROUND(v_rows_dropped_pct, 1)::VARCHAR || '% dropped vs source (' || v_cd_distinct_campaign_count::VARCHAR || ' -> ' || v_row_count::VARCHAR || ')';

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'SOURCE_ROW_DROP_PCT', 'RECONCILIATION',
         'WARNING', IFF(:v_rows_dropped_pct > 1.0, 'WARN', 'PASS'),
         :v_rows_dropped_detail,
         :v_rows_dropped, :v_cd_distinct_campaign_count, 1.0, :v_rows_dropped_pct_rounded,
         :v_start_time, CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_CAMPAIGN_AGGREGATE', 'PROD');

    IF (v_rows_dropped_pct > 1.0) THEN
        v_warnings := v_warnings || ' | WARN: aggregate dropped ' || v_rows_dropped_pct_rounded::VARCHAR || '% of source campaigns';
        v_overall_status := 'WARN';
    END IF;

    SELECT CONVERT_TIMEZONE('America/Los_Angeles', CURRENT_TIMESTAMP::TIMESTAMP_NTZ) INTO v_end_time;

    v_status := 'SUCCESS | Table: pmo_jupiter_campaign_aggregate'
                || ' | Rows loaded: '    || v_row_count::VARCHAR
                || ' | Start (PST): '    || v_start_time::VARCHAR
                || ' | End (PST): '      || v_end_time::VARCHAR
                || ' | Duration (sec): ' || DATEDIFF('second', v_start_time, v_end_time)::VARCHAR;

    RETURN v_status;
EXCEPTION
    WHEN OTHER THEN
        RETURN 'FAILED | Error code: '  || SQLCODE::VARCHAR
                || ' | Error state: '   || SQLSTATE
                || ' | Error message: ' || SQLERRM;
END;
$$
"""

# # ----------------------------------------------------------------------------
# # Procedure registry — add as many entries as you need.
# # ----------------------------------------------------------------------------
# PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION = """
# CREATE OR REPLACE PROCEDURE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION()
# RETURNS VARCHAR
# LANGUAGE SQL
# EXECUTE AS CALLER
# AS '
# DECLARE
#     v_start_time    TIMESTAMP_NTZ;
#     v_end_time      TIMESTAMP_NTZ;
#     v_row_count     NUMBER;
#     v_status        VARCHAR;
# BEGIN
#     SELECT CONVERT_TIMEZONE(''America/Los_Angeles'', CURRENT_TIMESTAMP()::TIMESTAMP_NTZ) INTO v_start_time;

#   CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION AS
# SELECT
#     WA.DSID,
#     WA.NAME                             AS PERSON_NAME,
#     WA.EMAIL,
#     WA.TEAM_ID,
#     T.NAME                              AS TEAM_NAME,
#     T.MANAGER_DSID,
#     D.SOURCE                            AS PERSON_SOURCE,
#     WA.WEEK_START_DATE,
#     WA.ALLOCATABLE_TYPE,
#     WA.ALLOCATABLE_ID,
#     CC.NAME                             AS CATEGORY_NAME,
#     CC.TYPE                             AS CATEGORY_TYPE,
#     CC.LOB,
#     WA.POINTS_ALLOCATED,
#     WA.IS_ACTIVE,
#     WA.CREATED_AT,
#     WA.UPDATED_AT,
#      TO_CHAR(
#         CONVERT_TIMEZONE(''UTC'', CURRENT_TIMESTAMP()),
#         ''YYYY-MM-DD"T"HH24:MI:SS"Z"''
#         )  AS RUN_DT_PST
# FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_WORK_ALLOCATIONS WA
# LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS T
#     ON WA.TEAM_ID = T.ID
#     AND T.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS)
# LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS_DIRECTS D
#     ON WA.DSID = D.DSID
#     AND WA.TEAM_ID = D.TEAM_ID
#     AND D.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS_DIRECTS)
# LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_COMMON_CATEGORIES CC
#     ON WA.ALLOCATABLE_ID = CC.UUID
#     AND CC.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_COMMON_CATEGORIES)
#  WHERE WA.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_WORK_ALLOCATIONS)
#  QUALIFY WA.TEAM_ID = FIRST_VALUE(WA.TEAM_ID) OVER (
#             PARTITION BY WA.DSID
#             ORDER BY WA.CREATED_AT DESC, WA.UPDATED_AT DESC
#         );

#     SELECT COUNT(*) INTO v_row_count
#     FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION;

#     SELECT CONVERT_TIMEZONE(''America/Los_Angeles'', CURRENT_TIMESTAMP()::TIMESTAMP_NTZ) INTO v_end_time;

#     v_status := ''SUCCESS | Table: PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION''
#                 || '' | Rows loaded: ''    || v_row_count::VARCHAR
#                 || '' | Start (PST): ''    || v_start_time::VARCHAR
#                 || '' | End (PST): ''      || v_end_time::VARCHAR
#                 || '' | Duration (sec): '' || DATEDIFF(''second'', v_start_time, v_end_time)::VARCHAR;

#     RETURN v_status;
# EXCEPTION
#     WHEN OTHER THEN
#         RETURN ''FAILED | Error code: ''  || SQLCODE::VARCHAR
#                 || '' | Error state: ''   || SQLSTATE
#                 || '' | Error message: '' || SQLERRM;
# END;
# '
# """

PMO_JUPITER_RPT_TEAM_CAPACITY_VS_ALLOCATION = """
CREATE OR REPLACE PROCEDURE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_TEAM_CAPACITY_VS_ALLOCATION()
RETURNS VARCHAR
LANGUAGE SQL
EXECUTE AS CALLER
AS '
DECLARE
    v_start_time    TIMESTAMP_NTZ;
    v_end_time      TIMESTAMP_NTZ;
    v_row_count     NUMBER;
    v_status        VARCHAR;
BEGIN
    SELECT CONVERT_TIMEZONE(''America/Los_Angeles'', CURRENT_TIMESTAMP()::TIMESTAMP_NTZ) INTO v_start_time;

  CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_TEAM_CAPACITY_VS_ALLOCATION AS
WITH latest AS (
    SELECT
        T.ID                            AS TEAM_ID,
        T.NAME                          AS TEAM_NAME,
        T.MANAGER_DSID,
        T.DEFAULT_CAPACITY_POINTS,
        T.DEFAULT_UNIT,
        WA.WEEK_START_DATE,
        SUM(WA.POINTS_ALLOCATED)        AS TOTAL_POINTS_ALLOCATED,
        COUNT(DISTINCT WA.DSID)         AS ACTIVE_MEMBERS_ALLOCATED
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS T
    LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_WORK_ALLOCATIONS WA
        ON T.ID = WA.TEAM_ID
        AND WA.IS_ACTIVE = TRUE
        AND WA.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_WORK_ALLOCATIONS)
    WHERE T.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS)
    GROUP BY T.ID, T.NAME, T.MANAGER_DSID, T.DEFAULT_CAPACITY_POINTS, T.DEFAULT_UNIT, WA.WEEK_START_DATE
)
SELECT
    *,
    TOTAL_POINTS_ALLOCATED / NULLIF(DEFAULT_CAPACITY_POINTS, 0) * 100   AS ALLOCATION_UTILIZATION_PCT,
    CASE
        WHEN TOTAL_POINTS_ALLOCATED > DEFAULT_CAPACITY_POINTS THEN ''Over Allocated''
        WHEN TOTAL_POINTS_ALLOCATED = DEFAULT_CAPACITY_POINTS THEN ''Fully Allocated''
        WHEN TOTAL_POINTS_ALLOCATED < DEFAULT_CAPACITY_POINTS THEN ''Under Allocated''
        ELSE ''No Allocation''
    END                                                                  AS ALLOCATION_STATUS,
    TO_CHAR(
        CONVERT_TIMEZONE(''UTC'', current_timestamp()),
        ''YYYY-MM-DD"T"HH24:MI:SS"Z"''
        )  AS RUN_DT_PST
FROM latest;

    SELECT COUNT(*) INTO v_row_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_TEAM_CAPACITY_VS_ALLOCATION;

    SELECT CONVERT_TIMEZONE(''America/Los_Angeles'', current_timestamp()::TIMESTAMP_NTZ) INTO v_end_time;

    v_status := ''SUCCESS | Table: PMO_JUPITER_RPT_TEAM_CAPACITY_VS_ALLOCATION''
                || '' | Rows loaded: ''    || v_row_count::VARCHAR
                || '' | Start (PST): ''    || v_start_time::VARCHAR
                || '' | End (PST): ''      || v_end_time::VARCHAR
                || '' | Duration (sec): '' || DATEDIFF(''second'', v_start_time, v_end_time)::VARCHAR;

    RETURN v_status;
EXCEPTION
    WHEN OTHER THEN
        RETURN ''FAILED | Error code: ''  || SQLCODE::VARCHAR
                || '' | Error state: ''   || SQLSTATE
                || '' | Error message: '' || SQLERRM;
END;
'
"""


# ----------------------------------------------------------------------------
# Procedure registry — add as many entries as you need.
# ----------------------------------------------------------------------------
PMO_JUPITER_RPT_WORK_ALLOCATION_MONTHLY = """
CREATE OR REPLACE PROCEDURE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_WORK_ALLOCATION_MONTHLY()
RETURNS VARCHAR
LANGUAGE SQL
EXECUTE AS CALLER
AS '
DECLARE
    v_start_time    TIMESTAMP_NTZ;
    v_end_time      TIMESTAMP_NTZ;
    v_row_count     NUMBER;
    v_status        VARCHAR;
BEGIN
    SELECT CONVERT_TIMEZONE(''America/Los_Angeles'', CURRENT_TIMESTAMP()::TIMESTAMP_NTZ) INTO v_start_time;

    -- ============================================================
    -- STEP 1: CREATE AGG TABLE
    -- ============================================================
    CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_WORK_ALLOCATION_MONTHLY AS
WITH weekly_allocation_per_person AS
(
    SELECT
    	REGEXP_REPLACE(person_name, ''\\s*\\([CVcv]\\)\\s*$'', '''') AS person_name -- excluding (c) or (v) from name
    	,person_name AS original_person_name
    	,team_id
    	,team_name
    	,week_start_date
    	,points_allocated
    	,category_name
    	,category_type
    	,allocatable_id
    	,LOB
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION
)
    SELECT
        TO_CHAR(week_start_date, ''MM-YYYY'') AS month_year   	
    	,team_name
        ,person_name
    	,ROUND(SUM(points_allocated),2) AS allocated_points  -- total monthly allocated points
    	,IFF(SUM(points_allocated) > 0, 1, 0) AS points_added_flag,
         TO_CHAR(
        CONVERT_TIMEZONE(''UTC'', CURRENT_TIMESTAMP()),
        ''YYYY-MM-DD"T"HH24:MI:SS"Z"''
        )  AS RUN_DT_PST
    FROM
        weekly_allocation_per_person
    GROUP BY 1,2,3
    ORDER BY 1,2,3
    ;

    SELECT COUNT(*) INTO v_row_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_WORK_ALLOCATION_MONTHLY;

    SELECT CONVERT_TIMEZONE(''America/Los_Angeles'', CURRENT_TIMESTAMP()::TIMESTAMP_NTZ) INTO v_end_time;

    v_status := ''SUCCESS | Table: PMO_JUPITER_RPT_WORK_ALLOCATION_MONTHLY''
                || '' | Rows loaded: ''    || v_row_count::VARCHAR
                || '' | Start (PST): ''    || v_start_time::VARCHAR
                || '' | End (PST): ''      || v_end_time::VARCHAR
                || '' | Duration (sec): '' || DATEDIFF(''second'', v_start_time, v_end_time)::VARCHAR;

    RETURN v_status;
EXCEPTION
    WHEN OTHER THEN
        RETURN ''FAILED | Error code: ''  || SQLCODE::VARCHAR
                || '' | Error state: ''   || SQLSTATE
                || '' | Error message: '' || SQLERRM;
END;
'
"""




# ----------------------------------------------------------------------------
# Procedure registry — add as many entries as you need.
# ----------------------------------------------------------------------------
PMO_JUPITER_RPT_MANAGER_DASHBOARD = """
CREATE OR REPLACE PROCEDURE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_MANAGER_DASHBOARD()
RETURNS VARCHAR
LANGUAGE SQL
EXECUTE AS CALLER
AS '
DECLARE
    v_start_time    TIMESTAMP_NTZ;
    v_end_time      TIMESTAMP_NTZ;
    v_row_count     NUMBER;
    v_status        VARCHAR;
BEGIN
    SELECT CONVERT_TIMEZONE(''America/Los_Angeles'', current_timestamp()::TIMESTAMP_NTZ) INTO v_start_time;

  CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_MANAGER_DASHBOARD AS
SELECT
    T.MANAGER_DSID,
    COUNT(DISTINCT T.ID)                        AS TOTAL_TEAMS,
    COUNT(DISTINCT D.DSID)                      AS TOTAL_DIRECT_MEMBERS,
    SUM(T.DEFAULT_CAPACITY_POINTS)              AS TOTAL_CAPACITY_POINTS,
    SUM(WA.POINTS_ALLOCATED)                    AS TOTAL_POINTS_ALLOCATED,
    SUM(WA.POINTS_ALLOCATED) / NULLIF(SUM(T.DEFAULT_CAPACITY_POINTS), 0) * 100  AS OVERALL_UTILIZATION_PCT,
    COUNT(DISTINCT WA.WEEK_START_DATE)          AS WEEKS_WITH_ALLOCATIONS,
    MAX(WA.WEEK_START_DATE)                     AS LATEST_ALLOCATION_WEEK,
     TO_CHAR(
        CONVERT_TIMEZONE(''UTC'', CURRENT_TIMESTAMP()),
        ''YYYY-MM-DD"T"HH24:MI:SS"Z"''
        )  AS RUN_DT_PST
FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS T
LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS_DIRECTS D
    ON T.ID = D.TEAM_ID
    AND D.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS_DIRECTS)
LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_WORK_ALLOCATIONS WA
    ON T.ID = WA.TEAM_ID
    AND WA.IS_ACTIVE = TRUE
    AND WA.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_WORK_ALLOCATIONS)
WHERE T.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS)
GROUP BY T.MANAGER_DSID;


    SELECT COUNT(*) INTO v_row_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_MANAGER_DASHBOARD;

    SELECT CONVERT_TIMEZONE(''America/Los_Angeles'', CURRENT_TIMESTAMP()::TIMESTAMP_NTZ) INTO v_end_time;

    v_status := ''SUCCESS | Table: PMO_JUPITER_RPT_MANAGER_DASHBOARD''
                || '' | Rows loaded: ''    || v_row_count::VARCHAR
                || '' | Start (PST): ''    || v_start_time::VARCHAR
                || '' | End (PST): ''      || v_end_time::VARCHAR
                || '' | Duration (sec): '' || DATEDIFF(''second'', v_start_time, v_end_time)::VARCHAR;

    RETURN v_status;
EXCEPTION
    WHEN OTHER THEN
        RETURN ''FAILED | Error code: ''  || SQLCODE::VARCHAR
                || '' | Error state: ''   || SQLSTATE
                || '' | Error message: '' || SQLERRM;
END;
'
"""

# ----------------------------------------------------------------------------
# Procedure registry — add as many entries as you need.
# ----------------------------------------------------------------------------
PMO_JUPITER_RPT_CATEGORY_LOB_ALLOCATION = """
CREATE OR REPLACE PROCEDURE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_CATEGORY_LOB_ALLOCATION()
RETURNS VARCHAR
LANGUAGE SQL
EXECUTE AS CALLER
AS '
DECLARE
    v_start_time    TIMESTAMP_NTZ;
    v_end_time      TIMESTAMP_NTZ;
    v_row_count     NUMBER;
    v_status        VARCHAR;
BEGIN
    SELECT CONVERT_TIMEZONE(''America/Los_Angeles'', CURRENT_TIMESTAMP()::TIMESTAMP_NTZ) INTO v_start_time;

  CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_CATEGORY_LOB_ALLOCATION AS
SELECT
    CC.LOB,
    CC.TYPE                             AS CATEGORY_TYPE,
    CC.NAME                             AS CATEGORY_NAME,
    CC.IS_ACTIVE                        AS CATEGORY_IS_ACTIVE,
    WA.WEEK_START_DATE,
    T.NAME                              AS TEAM_NAME,
    COUNT(DISTINCT WA.DSID)             AS UNIQUE_PEOPLE_ALLOCATED,
    COUNT(DISTINCT WA.TEAM_ID)          AS UNIQUE_TEAMS_ALLOCATED,
    SUM(WA.POINTS_ALLOCATED)            AS TOTAL_POINTS_ALLOCATED,
    AVG(WA.POINTS_ALLOCATED)            AS AVG_POINTS_PER_PERSON,
     TO_CHAR(
        CONVERT_TIMEZONE(''UTC'', CURRENT_TIMESTAMP()),
        ''YYYY-MM-DD"T"HH24:MI:SS"Z"''
        )  AS RUN_DT_PST
FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_COMMON_CATEGORIES CC
LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_WORK_ALLOCATIONS WA
    ON CC.UUID = WA.ALLOCATABLE_ID
    AND WA.IS_ACTIVE = TRUE
    AND WA.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_WORK_ALLOCATIONS)
LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS T
    ON WA.TEAM_ID = T.ID
    AND T.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS)
    WHERE WA.ALLOCATABLE_TYPE LIKE ''%CommonCategory'' AND
CC.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_COMMON_CATEGORIES)
GROUP BY CC.LOB, CC.TYPE, CC.NAME, CC.IS_ACTIVE, WA.WEEK_START_DATE, T.NAME;


    SELECT COUNT(*) INTO v_row_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_CATEGORY_LOB_ALLOCATION;

    SELECT CONVERT_TIMEZONE(''America/Los_Angeles'', CURRENT_TIMESTAMP()::TIMESTAMP_NTZ) INTO v_end_time;

    v_status := ''SUCCESS | Table: PMO_JUPITER_RPT_CATEGORY_LOB_ALLOCATION''
                || '' | Rows loaded: ''    || v_row_count::VARCHAR
                || '' | Start (PST): ''    || v_start_time::VARCHAR
                || '' | End (PST): ''      || v_end_time::VARCHAR
                || '' | Duration (sec): '' || DATEDIFF(''second'', v_start_time, v_end_time)::VARCHAR;

    RETURN v_status;
EXCEPTION
    WHEN OTHER THEN
        RETURN ''FAILED | Error code: ''  || SQLCODE::VARCHAR
                || '' | Error state: ''   || SQLSTATE
                || '' | Error message: '' || SQLERRM;
END;
'
"""




# ----------------------------------------------------------------------------
# Procedure registry — add as many entries as you need.
# ----------------------------------------------------------------------------
PMO_JUPITER_RPT_WEEKLY_ALLOCATION_TREND = """
CREATE OR REPLACE PROCEDURE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_WEEKLY_ALLOCATION_TREND()
RETURNS VARCHAR
LANGUAGE SQL
EXECUTE AS CALLER
AS '
DECLARE
    v_start_time    TIMESTAMP_NTZ;
    v_end_time      TIMESTAMP_NTZ;
    v_row_count     NUMBER;
    v_status        VARCHAR;
BEGIN
    SELECT CONVERT_TIMEZONE(''America/Los_Angeles'', CURRENT_TIMESTAMP()::TIMESTAMP_NTZ) INTO v_start_time;


    CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_WEEKLY_ALLOCATION_TREND AS
    SELECT
        WA.WEEK_START_DATE,
        T.NAME                              AS TEAM_NAME,
        CC.LOB,
        CC.TYPE                             AS CATEGORY_TYPE,
        COUNT(DISTINCT WA.DSID)             AS UNIQUE_PEOPLE,
        SUM(WA.POINTS_ALLOCATED)            AS TOTAL_POINTS_ALLOCATED,
        AVG(WA.POINTS_ALLOCATED)            AS AVG_POINTS_ALLOCATED,
        SUM(T.DEFAULT_CAPACITY_POINTS)      AS TOTAL_TEAM_CAPACITY,
        SUM(WA.POINTS_ALLOCATED) / NULLIF(SUM(T.DEFAULT_CAPACITY_POINTS), 0) * 100 AS WEEKLY_UTILIZATION_PCT
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_WORK_ALLOCATIONS WA
    LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS T
        ON WA.TEAM_ID = T.ID
        AND T.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS)
    LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_COMMON_CATEGORIES CC
        ON WA.ALLOCATABLE_ID = CC.UUID
        AND CC.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_COMMON_CATEGORIES)
        WHERE WA.ALLOCATABLE_TYPE LIKE ''%CommonCategory'' AND WA.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_WORK_ALLOCATIONS)
        AND WA.IS_ACTIVE = TRUE
    GROUP BY WA.WEEK_START_DATE, T.NAME, CC.LOB, CC.TYPE
    ORDER BY WA.WEEK_START_DATE;


    SELECT COUNT(*) INTO v_row_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_WEEKLY_ALLOCATION_TREND;

    SELECT CONVERT_TIMEZONE(''America/Los_Angeles'', CURRENT_TIMESTAMP()::TIMESTAMP_NTZ) INTO v_end_time;

    v_status := ''SUCCESS | Table: PMO_JUPITER_RPT_WEEKLY_ALLOCATION_TREND''
                || '' | Rows loaded: ''    || v_row_count::VARCHAR
                || '' | Start (PST): ''    || v_start_time::VARCHAR
                || '' | End (PST): ''      || v_end_time::VARCHAR
                || '' | Duration (sec): '' || DATEDIFF(''second'', v_start_time, v_end_time)::VARCHAR;

    RETURN v_status;
EXCEPTION
    WHEN OTHER THEN
        RETURN ''FAILED | Error code: ''  || SQLCODE::VARCHAR
                || '' | Error state: ''   || SQLSTATE
                || '' | Error message: '' || SQLERRM;
END;
'
"""

# ----------------------------------------------------------------------------
# Procedure registry — add as many entries as you need.
# ----------------------------------------------------------------------------
PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION = """
CREATE OR REPLACE PROCEDURE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION()
RETURNS VARCHAR
LANGUAGE SQL
EXECUTE AS CALLER
AS
$$
DECLARE
   
    v_run_id                    VARCHAR;
    v_start_time                TIMESTAMP_NTZ;
    v_end_time                  TIMESTAMP_NTZ;
    v_row_count                 NUMBER;
    v_status                    VARCHAR;
    v_warnings                  VARCHAR DEFAULT '';
    v_overall_status            VARCHAR DEFAULT 'PASS';

    v_wa_max_run_dt             VARCHAR;
    v_t_max_run_dt              VARCHAR;
    v_d_max_run_dt              VARCHAR;
    v_cc_max_run_dt             VARCHAR;
    v_wa_source_row_count       NUMBER;
    v_now_pst                   TIMESTAMP_TZ;
    v_dup_grain_count           NUMBER;
    v_null_dsid_count           NUMBER;
    v_null_team_count           NUMBER;
    v_null_week_count           NUMBER;
    v_null_person_name_count      NUMBER;
    v_negative_points_count     NUMBER;
    v_bad_created_updated_count NUMBER;
    v_missing_team_count        NUMBER;
    v_missing_source_count      NUMBER;
    v_missing_category_count    NUMBER;
    v_bad_is_active_count       NUMBER;
    v_dup_teams_key_count       NUMBER;
    v_dup_directs_key_count     NUMBER;
    v_dup_categories_key_count  NUMBER;
    v_prev_row_count            NUMBER;
    v_row_count_pct_change      FLOAT;
    v_qualify_dropped_pct       FLOAT;
    v_missing_team_pct          FLOAT;
    v_missing_source_pct        FLOAT;
    v_missing_team_pct_rounded    FLOAT;
    v_missing_source_pct_rounded  FLOAT;
    v_missing_team_detail         VARCHAR;
    v_missing_source_detail       VARCHAR;
    v_qualify_dropped_pct_rounded  FLOAT;
    v_qualify_detail               VARCHAR;
    v_wa_rows_dropped               NUMBER;
    
BEGIN
    v_run_id := UUID_STRING();
    v_start_time := CONVERT_TIMEZONE('America/Los_Angeles', CURRENT_TIMESTAMP()::TIMESTAMP_NTZ);

CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION AS
SELECT
    WA.DSID,
    WA.NAME                             AS PERSON_NAME,
    WA.EMAIL,
    WA.TEAM_ID,
    T.NAME                              AS TEAM_NAME,
    T.MANAGER_DSID,
    D.SOURCE                            AS PERSON_SOURCE,
    WA.WEEK_START_DATE,
    WA.ALLOCATABLE_TYPE,
    WA.ALLOCATABLE_ID,
    CASE
        WHEN ENDSWITH(WA.ALLOCATABLE_TYPE, 'Campaign')  THEN CAMP.NAME
        WHEN ENDSWITH(WA.ALLOCATABLE_TYPE, 'Project')   THEN PROJ.NAME
        WHEN ENDSWITH(WA.ALLOCATABLE_TYPE, 'Heartbeat') THEN NULL
        ELSE CC.NAME
    END                                  AS CATEGORY_NAME,
    CASE
        WHEN ENDSWITH(WA.ALLOCATABLE_TYPE, 'Campaign')  THEN 'Campaign'
        WHEN ENDSWITH(WA.ALLOCATABLE_TYPE, 'Project')   THEN 'Project'
        WHEN ENDSWITH(WA.ALLOCATABLE_TYPE, 'Heartbeat') THEN NULL
        ELSE CC.TYPE
    END                                  AS CATEGORY_TYPE,
    CC.LOB,
    WA.POINTS_ALLOCATED,
    WA.IS_ACTIVE,
    WA.CREATED_AT,
    WA.UPDATED_AT,
    TO_CHAR(
        CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP()),
        'YYYY-MM-DD"T"HH24:MI:SS"Z"'
    )                                    AS RUN_DT_PST
FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_WORK_ALLOCATIONS WA
LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS T
    ON WA.TEAM_ID = T.ID
    AND T.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS)
LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS_DIRECTS D
    ON WA.DSID = D.DSID
    AND WA.TEAM_ID = D.TEAM_ID
    AND D.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS_DIRECTS)
LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_COMMON_CATEGORIES CC
    ON WA.ALLOCATABLE_ID = CC.UUID
    AND CC.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_COMMON_CATEGORIES)
LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_CAMPAIGN_DETAILS CAMP
    ON WA.ALLOCATABLE_ID = CAMP.OBFUSCATED_ID
    AND ENDSWITH(WA.ALLOCATABLE_TYPE, 'Campaign')
    AND CAMP.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_CAMPAIGN_DETAILS)
LEFT JOIN GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_PROJECTS PROJ
    ON WA.ALLOCATABLE_ID = PROJ.OBFUSCATED_ID
    AND ENDSWITH(WA.ALLOCATABLE_TYPE, 'Project')
    AND PROJ.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_PROJECTS)
WHERE WA.RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_WORK_ALLOCATIONS)
QUALIFY WA.TEAM_ID = FIRST_VALUE(WA.TEAM_ID) OVER (
    PARTITION BY WA.DSID
    ORDER BY WA.CREATED_AT DESC, WA.UPDATED_AT DESC
);

    ------------------------------------------------------------------
    -- DQ CHECK 1 (CRITICAL): row count must not be zero
    ------------------------------------------------------------------
    SELECT COUNT(*) INTO v_row_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION;

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'ROW_COUNT_ZERO', 'COMPLETENESS',
         'CRITICAL', IFF(:v_row_count = 0, 'FAIL', 'PASS'), 'Row count: ' || :v_row_count::VARCHAR,
         :v_row_count, :v_row_count, NULL, NULL, :v_start_time, CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ,
         'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'PROD');

    IF (v_row_count = 0) THEN
        RETURN 'FAILED | RUN_ID: ' || v_run_id || ' | DQ CHECK: Row count is zero.';
    END IF;

    ------------------------------------------------------------------
    -- DQ CHECK 2 (CRITICAL): grain uniqueness
    ------------------------------------------------------------------
    SELECT COUNT(*) INTO v_dup_grain_count
    FROM (
        SELECT DSID, WEEK_START_DATE, ALLOCATABLE_TYPE, ALLOCATABLE_ID, COUNT(*) AS c
        FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION
        GROUP BY 1,2,3,4
        HAVING COUNT(*) > 1
    );

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'GRAIN_UNIQUENESS', 'UNIQUENESS',
         'CRITICAL', IFF(:v_dup_grain_count > 0, 'FAIL', 'PASS'),
         :v_dup_grain_count::VARCHAR || ' duplicate rows on grain (DSID, WEEK_START_DATE, ALLOCATABLE_TYPE, ALLOCATABLE_ID)',
         :v_dup_grain_count, :v_row_count, 0, :v_dup_grain_count, :v_start_time,
         CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'PROD');

    -- IF (v_dup_grain_count > 0) THEN
    --    RETURN 'FAILED | RUN_ID: ' || v_run_id || ' | DQ CHECK: ' || v_dup_grain_count::VARCHAR ||
    --           ' duplicate rows found on grain.';
    -- END IF;

    ------------------------------------------------------------------
    -- DQ CHECK 3 (CRITICAL/WARNING): null critical keys
    ------------------------------------------------------------------
    SELECT
        COUNT_IF(DSID IS NULL),
        COUNT_IF(TEAM_ID IS NULL),
        COUNT_IF(WEEK_START_DATE IS NULL),
        COUNT_IF(PERSON_NAME IS NULL)
    INTO v_null_dsid_count, v_null_team_count, v_null_week_count, v_null_person_name_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION;

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'NULL_CRITICAL_KEYS', 'COMPLETENESS',
         'CRITICAL', IFF(:v_null_dsid_count > 0 OR :v_null_week_count > 0, 'FAIL', 'PASS'),
         'Null DSID: ' || :v_null_dsid_count::VARCHAR || ', Null WEEK_START_DATE: ' || :v_null_week_count::VARCHAR,
         :v_null_dsid_count + :v_null_week_count, :v_row_count, 0, :v_null_dsid_count + :v_null_week_count,
         :v_start_time, CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'PROD');

    IF (v_null_dsid_count > 0 OR v_null_week_count > 0) THEN
        RETURN 'FAILED | RUN_ID: ' || v_run_id || ' | DQ CHECK: Null critical keys found. Null DSID: ' ||
               v_null_dsid_count::VARCHAR || ', Null WEEK_START_DATE: ' || v_null_week_count::VARCHAR;
    END IF;

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'NULL_TEAM_ID', 'COMPLETENESS',
         'WARNING', IFF(:v_null_team_count > 0, 'WARN', 'PASS'), :v_null_team_count::VARCHAR || ' rows with NULL TEAM_ID',
         :v_null_team_count, :v_row_count, 0, :v_null_team_count, :v_start_time,
         CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'PROD');

    IF (v_null_team_count > 0) THEN
        v_warnings := v_warnings || ' | WARN: ' || v_null_team_count::VARCHAR || ' rows with NULL TEAM_ID';
        v_overall_status := 'WARN';
    END IF;

     INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'NULL_PERSON_NAME', 'COMPLETENESS',
         'WARNING', IFF(:v_null_person_name_count > 0, 'WARN', 'PASS'), :v_null_person_name_count::VARCHAR || ' rows with NULL PERSON_NAME',
         :v_null_person_name_count, :v_row_count, 0, :v_null_person_name_count, :v_start_time,
         CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'PROD');

    IF (v_null_person_name_count > 0) THEN
        v_warnings := v_warnings || ' | WARN: ' || v_null_person_name_count::VARCHAR || ' rows with NULL PERSON_NAME';
        v_overall_status := 'WARN';
    END IF;

     ------------------------------------------------------------------
    -- DQ CHECK 4 (WARNING): negative POINTS_ALLOCATED
    ------------------------------------------------------------------
    SELECT COUNT_IF(POINTS_ALLOCATED < 0) INTO v_negative_points_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION;

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'NEGATIVE_POINTS', 'DOMAIN',
         'WARNING', IFF(:v_negative_points_count > 0, 'WARN', 'PASS'),
         :v_negative_points_count::VARCHAR || ' rows with negative POINTS_ALLOCATED',
         :v_negative_points_count, :v_row_count, 0, :v_negative_points_count, :v_start_time,
         CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'PROD');

    IF (v_negative_points_count > 0) THEN
        v_warnings := v_warnings || ' | WARN: ' || v_negative_points_count::VARCHAR || ' rows with negative POINTS_ALLOCATED';
        v_overall_status := 'WARN';
    END IF;

    ------------------------------------------------------------------
    -- DQ CHECK 5 (WARNING): CREATED_AT > UPDATED_AT
    ------------------------------------------------------------------
    SELECT COUNT_IF(CREATED_AT > UPDATED_AT) INTO v_bad_created_updated_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION;

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'CREATED_UPDATED_ORDER', 'DOMAIN',
         'WARNING', IFF(:v_bad_created_updated_count > 0, 'WARN', 'PASS'),
         :v_bad_created_updated_count::VARCHAR || ' rows with CREATED_AT > UPDATED_AT',
         :v_bad_created_updated_count, :v_row_count, 0, :v_bad_created_updated_count, :v_start_time,
         CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'PROD');

    IF (v_bad_created_updated_count > 0) THEN
        v_warnings := v_warnings || ' | WARN: ' || v_bad_created_updated_count::VARCHAR || ' rows with CREATED_AT > UPDATED_AT';
        v_overall_status := 'WARN';
    END IF;

   ------------------------------------------------------------------
    -- DQ CHECK 6 (WARNING): join-loss / orphan check
    ------------------------------------------------------------------
    SELECT
        COUNT_IF(TEAM_NAME IS NULL),
        COUNT_IF(PERSON_SOURCE IS NULL),
        COUNT_IF(ALLOCATABLE_TYPE = 'App\\Models\\CommonCategory' AND CATEGORY_NAME IS NULL)
    INTO v_missing_team_count, v_missing_source_count, v_missing_category_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION;

    -- Pre-compute EVERYTHING outside the INSERT -- Snowflake's VALUES
    -- clause parser rejects inline arithmetic, ROUND(), and string
    -- concatenation of computed values, even when operands are
    -- already FLOAT or simple bind variables.
    v_missing_team_pct           := 100.0::FLOAT * v_missing_team_count::FLOAT   / v_row_count::FLOAT;
    v_missing_source_pct         := 100.0::FLOAT * v_missing_source_count::FLOAT / v_row_count::FLOAT;
    v_missing_team_pct_rounded   := ROUND(v_missing_team_pct, 2);
    v_missing_source_pct_rounded := ROUND(v_missing_source_pct, 2);
    v_missing_team_detail        := v_missing_team_count::VARCHAR || ' rows (' || ROUND(v_missing_team_pct, 1)::VARCHAR || '%) missing TEAM_NAME';
    v_missing_source_detail      := v_missing_source_count::VARCHAR || ' rows (' || ROUND(v_missing_source_pct, 1)::VARCHAR || '%) missing PERSON_SOURCE';

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'JOIN_LOSS_TEAM_NAME', 'RECONCILIATION',
         'WARNING', IFF(:v_missing_team_pct > 5.0, 'WARN', 'PASS'),
         :v_missing_team_detail,
         :v_missing_team_count, :v_row_count, 5.0, :v_missing_team_pct_rounded,
         :v_start_time, CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'PROD');

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'JOIN_LOSS_PERSON_SOURCE', 'RECONCILIATION',
         'WARNING', IFF(:v_missing_source_pct > 5.0, 'WARN', 'PASS'),
         :v_missing_source_detail,
         :v_missing_source_count, :v_row_count, 5.0, :v_missing_source_pct_rounded,
         :v_start_time, CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'PROD');

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'JOIN_LOSS_CATEGORY_NAME', 'RECONCILIATION',
         'WARNING', IFF(:v_missing_category_count > 0, 'WARN', 'PASS'),
         :v_missing_category_count::VARCHAR || ' rows missing CATEGORY_NAME despite ALLOCATABLE_TYPE = CommonCategory',
         :v_missing_category_count, :v_row_count, 0, :v_missing_category_count::FLOAT, :v_start_time,
         CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'PROD');

    IF (v_missing_team_pct > 5.0) THEN
        v_warnings := v_warnings || ' | WARN: ' || v_missing_team_count::VARCHAR || ' rows missing TEAM_NAME';
        v_overall_status := 'WARN';
    END IF;
    IF (v_missing_source_pct > 5.0) THEN
        v_warnings := v_warnings || ' | WARN: ' || v_missing_source_count::VARCHAR || ' rows missing PERSON_SOURCE';
        v_overall_status := 'WARN';
    END IF;
    IF (v_missing_category_count > 0) THEN
        v_warnings := v_warnings || ' | WARN: ' || v_missing_category_count::VARCHAR || ' rows missing CATEGORY_NAME';
        v_overall_status := 'WARN';
    END IF;

    ------------------------------------------------------------------
-- DQ CHECK 7 (WARNING): source snapshot freshness / alignment (vs current PST time)
------------------------------------------------------------------
SELECT MAX(RUN_DT_PST) INTO v_wa_max_run_dt  FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_WORK_ALLOCATIONS;
SELECT MAX(RUN_DT_PST) INTO v_t_max_run_dt   FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS;
SELECT MAX(RUN_DT_PST) INTO v_d_max_run_dt   FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_TEAMS_DIRECTS;
SELECT MAX(RUN_DT_PST) INTO v_cc_max_run_dt  FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_COMMON_CATEGORIES;

-- current time in PST (America/Los_Angeles handles PST/PDT DST automatically)
v_now_pst := CONVERT_TIMEZONE('America/Los_Angeles', CURRENT_TIMESTAMP());

IF (ABS(DATEDIFF('hour', TO_TIMESTAMP_TZ(v_wa_max_run_dt), v_now_pst)) > 24) THEN
    v_warnings := v_warnings || ' | WARN: WORK_ALLOCATIONS snapshot is stale (>24h vs current PST time)';
    v_overall_status := 'WARN';
END IF;
IF (ABS(DATEDIFF('hour', TO_TIMESTAMP_TZ(v_t_max_run_dt), v_now_pst)) > 24) THEN
    v_warnings := v_warnings || ' | WARN: TEAMS snapshot is stale (>24h vs current PST time)';
    v_overall_status := 'WARN';
END IF;
IF (ABS(DATEDIFF('hour', TO_TIMESTAMP_TZ(v_d_max_run_dt), v_now_pst)) > 24) THEN
    v_warnings := v_warnings || ' | WARN: TEAMS_DIRECTS snapshot is stale (>24h vs current PST time)';
    v_overall_status := 'WARN';
END IF;
IF (ABS(DATEDIFF('hour', TO_TIMESTAMP_TZ(v_cc_max_run_dt), v_now_pst)) > 24) THEN
    v_warnings := v_warnings || ' | WARN: COMMON_CATEGORIES snapshot is stale (>24h vs current PST time)';
    v_overall_status := 'WARN';
END IF;

INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
    (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
     CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
     RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
VALUES
    (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'SNAPSHOT_FRESHNESS_ALIGNMENT', 'FRESHNESS',
     'WARNING', IFF(:v_overall_status = 'WARN', 'WARN', 'PASS'),
     'Now(PST): ' || :v_now_pst || ', WA: ' || :v_wa_max_run_dt || ', T: ' || :v_t_max_run_dt ||
     ', D: ' || :v_d_max_run_dt || ', CC: ' || :v_cc_max_run_dt,
     0, :v_row_count, 24, NULL, :v_start_time, CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ,
     'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'PROD');


    ------------------------------------------------------------------
    -- DQ CHECK 8 (CRITICAL): RUN_DT_PST date must match current date
    ------------------------------------------------------------------
INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
    (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
     CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
     RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
VALUES
    (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'SOURCE_SNAPSHOT_IS_TODAY', 'FRESHNESS',
     'CRITICAL', IFF(TO_DATE(:v_wa_max_run_dt) != TO_DATE(CONVERT_TIMEZONE('America/Los_Angeles', CURRENT_TIMESTAMP())), 'FAIL', 'PASS'),
     'WA RUN_DT_PST date: ' || TO_DATE(:v_wa_max_run_dt)::VARCHAR, 0, :v_row_count, NULL, NULL,
     :v_start_time, CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'PROD');

         
    ------------------------------------------------------------------
    -- DQ CHECK 9 (WARNING): QUALIFY row-drop reconciliation
    ------------------------------------------------------------------
    SELECT COUNT(*) INTO v_wa_source_row_count
    FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_WORK_ALLOCATIONS
    WHERE RUN_DT_PST = (SELECT MAX(RUN_DT_PST) FROM GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_WORK_ALLOCATIONS);

    v_qualify_dropped_pct := 100.0::FLOAT * (v_wa_source_row_count::FLOAT - v_row_count::FLOAT) / v_wa_source_row_count::FLOAT;

    -- Pre-compute EVERYTHING outside the INSERT -- VALUES clause
    -- rejects inline ROUND(), arithmetic, and string concatenation
    -- of computed values.
    v_qualify_dropped_pct_rounded := ROUND(v_qualify_dropped_pct, 2);
    v_wa_rows_dropped             := v_wa_source_row_count - v_row_count;
    v_qualify_detail              := ROUND(v_qualify_dropped_pct, 1)::VARCHAR || '% dropped (' || v_wa_source_row_count::VARCHAR || ' -> ' || v_row_count::VARCHAR || ')';

    INSERT INTO GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG
        (RUN_ID, PIPELINE_NAME, TABLE_NAME, CHECK_NAME, CHECK_CATEGORY, CHECK_SEVERITY, CHECK_STATUS,
         CHECK_DETAILS, ROWS_AFFECTED, ROWS_TOTAL, THRESHOLD_VALUE, ACTUAL_VALUE,
         RUN_START_TIME_PST, RUN_TIMESTAMP_UTC, PROCEDURE_NAME, ENVIRONMENT)
    VALUES
        (:v_run_id, 'jupiter_campaign_etl', 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'QUALIFY_ROW_DROP_PCT', 'RECONCILIATION',
         'WARNING', IFF(:v_qualify_dropped_pct > 5.0, 'WARN', 'PASS'),
         :v_qualify_detail,
         :v_wa_rows_dropped, :v_wa_source_row_count, 5.0, :v_qualify_dropped_pct_rounded,
         :v_start_time, CONVERT_TIMEZONE('UTC', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ, 'PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION', 'PROD');

    IF (v_qualify_dropped_pct > 5.0) THEN
        v_warnings := v_warnings || ' | WARN: QUALIFY filter dropped ' || v_qualify_dropped_pct_rounded::VARCHAR || '% of source rows';
        v_overall_status := 'WARN';
    END IF;

    ------------------------------------------------------------------
    -- FINAL RETURN (this was missing — root cause of the None result)
    ------------------------------------------------------------------
    v_end_time := CONVERT_TIMEZONE('America/Los_Angeles', CURRENT_TIMESTAMP()::TIMESTAMP_NTZ);

    v_status := v_overall_status
                || ' | RUN_ID: '        || v_run_id
                || ' | Table: PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION'
                || ' | Rows loaded: '   || v_row_count::VARCHAR
                || ' | Start (PST): '   || v_start_time::VARCHAR
                || ' | End (PST): '     || v_end_time::VARCHAR
                || ' | Duration (sec): '|| DATEDIFF('second', v_start_time, v_end_time)::VARCHAR
                || v_warnings;

    RETURN v_status;

EXCEPTION
    WHEN OTHER THEN
        RETURN 'FAILED | Error code: '  || SQLCODE::VARCHAR
                || ' | Error state: '   || SQLSTATE
                || ' | Error message: ' || SQLERRM;
END;
$$;
"""





# Each entry: name, DDL (or None to skip deploy), optional custom call_sql.
PROCEDURES = [
    {
        "name":       "PMO_JUPITER_CAMPAIGN_AGGREGATE",
        "create_sql": CAMPAIGN_AGGREGATE_DDL,
        "call_sql":   None,   # defaults to CALL <db>.<schema>.<name>()
    },
    {
        "name":       "PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION",
        "create_sql": PMO_JUPITER_RPT_PERSON_WEEKLY_ALLOCATION,
        "call_sql":   None,   # defaults to CALL <db>.<schema>.<name>()
    },
    {
        "name":       "PMO_JUPITER_RPT_WORK_ALLOCATION_MONTHLY",
        "create_sql": PMO_JUPITER_RPT_WORK_ALLOCATION_MONTHLY,
        "call_sql":   None,   # defaults to CALL <db>.<schema>.<name>()
    },
    {
        "name":       "PMO_JUPITER_RPT_TEAM_CAPACITY_VS_ALLOCATION",
        "create_sql": PMO_JUPITER_RPT_TEAM_CAPACITY_VS_ALLOCATION,
        "call_sql":   None,   # defaults to CALL <db>.<schema>.<name>()
    },
    {
        "name":       "PMO_JUPITER_RPT_MANAGER_DASHBOARD",
        "create_sql": PMO_JUPITER_RPT_MANAGER_DASHBOARD,
        "call_sql":   None,   # defaults to CALL <db>.<schema>.<name>()
    },
    {
        "name":       "PMO_JUPITER_RPT_CATEGORY_LOB_ALLOCATION",
        "create_sql": PMO_JUPITER_RPT_CATEGORY_LOB_ALLOCATION,
        "call_sql":   None,   # defaults to CALL <db>.<schema>.<name>()
    },
    {
        "name":       "PMO_JUPITER_RPT_WEEKLY_ALLOCATION_TREND",
        "create_sql": PMO_JUPITER_RPT_WEEKLY_ALLOCATION_TREND,
        "call_sql":   None,   # defaults to CALL <db>.<schema>.<name>()
    },
]

# ----------------------------------------------------------------------------
# Orchestrator: one connection, many procedures
# ----------------------------------------------------------------------------
def run_all_procedures():
    conn = get_connection()
    failures = []
    try:
        cur = conn.cursor()
        print(f"Setting role -> {ROLE}")
        cur.execute(f"USE ROLE {ROLE}")
        cur.close()

        for proc in PROCEDURES:
            result = deploy_and_execute_proc(
                conn,
                name=proc["name"],
                create_sql=proc.get("create_sql"),
                call_sql=proc.get("call_sql"),
            )
            # Procedures here return a status string starting with SUCCESS/FAILED.
            if result and str(result).startswith("FAILED"):
                failures.append((proc["name"], result))
    finally:
        conn.close()

    if failures:
        print("\n=== FAILURES ===")
        for name, msg in failures:
            print(f"  {name}: {msg}")
        sys.exit(1)

    print("\nAll procedures completed successfully.")


if __name__ == "__main__":
     run_all_procedures()