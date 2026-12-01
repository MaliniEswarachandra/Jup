
import pandas as pd
import numpy as np
import snowflake.connector as sfconnector
import utils.common_functions as common_functions
import json
from pathlib import Path
import snowflake_config as sf_config
from cryptography.hazmat.primitives import serialization
from snowauth.idms_oauth_api import IDMSAPI



def get_snowflake_connection_using_oauth():
    access_profile = {
        "email": 'm_eswarachandra@apple.com',
        "apple_connect_id": 'meswarachandra',
        "sf_env": 'ist-gbi',
        "sf_warehouse": '',
        "sf_database": '',
        "sf_schema": '',
        "sf_role": 'GBI_MARKETING_BAP_DB_CEP_ITS_BIZ_APP_MAIN_ROLE',
    }

    sf_connection = IDMSAPI.get_snowflake_connection(access_profile)
    return sf_connection



def get_snowflake_config_connection_params():
    snowflake_config = sf_config.load_snowflake_config()
    SNOWFLAKE_CONNECTION_PARAMS = snowflake_config["connection"]
    return SNOWFLAKE_CONNECTION_PARAMS

def get_snowflake_config_connection_tables():
    snowflake_config = sf_config.load_snowflake_config()
    SNOWFLAKE_TABLES = snowflake_config["tables"]
    return SNOWFLAKE_TABLES

def get_snowflake_connection():
    SNOWFLAKE_CONNECTION_PARAMS = get_snowflake_config_connection_params()
    snowflake_conn = sfconnector.connect(
    account = SNOWFLAKE_CONNECTION_PARAMS['account'],
    host = SNOWFLAKE_CONNECTION_PARAMS['host'],
    user = SNOWFLAKE_CONNECTION_PARAMS['user'],
    authenticator = SNOWFLAKE_CONNECTION_PARAMS['authenticator'],
    paramstyle = SNOWFLAKE_CONNECTION_PARAMS['paramstyle']
    )
    return snowflake_conn



def get_snowflake_connection_with_private_key():
    config = get_snowflake_config_connection_params()
    with open(config["connection"]["private_key_path"], "rb") as key_file:
        private_key = serialization.load_pem_private_key(
            key_file.read(),
            password=None
        )

    conn = sfconnector.connect(
        account=config["account"],
        user=config["user"],
        private_key=private_key,
        host=config["host"],
        paramstyle=config["paramstyle"]
    )

    return conn


def get_db_cursor(sfconn):
    db_cursor_eb = sfconn.cursor()
    db_cursor_eb.execute("""USE ROLE GBI_MARKETING_BAP_DB_CEP_ITS_BIZ_APP_MAIN_ROLE;""")
    return db_cursor_eb

def delete_all_data_from_snowflake_table(sfconn, table_name):
    db_cursor_eb = get_db_cursor(sfconn)
    delete_query = f"DELETE FROM {table_name}"
    db_cursor_eb.execute(delete_query)
    print(f"All data deleted from table {table_name}.")


def snowflake_create_pmo_jupiter_tables():
    ret_db_cursor_eb = get_db_cursor(get_snowflake_connection())




#     create_table_query_campaign_forecast = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_forecast (
#     CAMPAIGN_ID INT,
#     FORECAST_ID INT,
#     CREATED_AT DATE,
#     UPDATED_AT DATE,
#     FORECAST_AMOUNT FLOAT,
#     FORECAST_AUDIENCE STRING,
#     FORECAST_BASELINE_RATE FLOAT,
#     FORECAST_DAYS INT,
#     FORECAST_EXPECTED_LIFT FLOAT,
#     FORECAST_METRIC STRING,
#     MEASUREMENT_INTENT STRING,
#     CAMPAIGN_OBFUSCATED_ID STRING,
#     RUN_DT_PST TIMESTAMP_NTZ
#     )
# """

#     ret_db_cursor_eb.execute(create_table_query_campaign_forecast)

#     create_table_query_campaigns = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_details (
#     CREATED_AT DATE,
#     SUBMITTED_AT DATE,
#     TARGETED_DATE_START DATE,
#     TARGETED_DATE_END DATE,
#     ID INT,
#     MOD_ID INT,
#     OBFUSCATED_ID STRING,
#     NAME STRING,
#     LOB STRING,
#     STATE STRING,
#     LIFECYCLE STRING,
#     LIFECYCLE_SUBTYPE STRING,
#     CLASSIFICATION STRING,
#     INDICATOR_TYPE STRING,
#     REQUEST_CATEGORY STRING,
#     REQUEST_TYPE STRING,
#     ANALYSIS_REQUIRED STRING,
#     STOREFRONTS_COUNT INT,
#     ESTIMATED_AUDIENCE STRING,
#     DISCLOSURE STRING,
#     CAMPAIGN_TYPE STRING,
#     COMPUTED_DEPENDENCIES STRING,
#     COMPUTED_CAMPAIGN_TYPES STRING,
#     COMPUTED_CHANNELS STRING,
#     COMPUTED_LOCALIZATION_STOREFRONTS STRING,
#     COMPUTED_TAGS STRING,
#     STRATEGY_DRI STRING,
#     BUILD_DRI STRING,
#     UAT_DRI STRING,
#     AUDIENCE_DRI STRING,
#     AUDIENCE_UAT_DRI STRING,
#     FORECAST_DRI STRING,
#     ANALYTICS_DRI STRING,
#     ANALYSIS_DRI STRING,
#     DESCRIPTION_WHAT STRING,
#     DESCRIPTION_WHEN STRING,
#     DESCRIPTION_WHO STRING,
#     DESCRIPTION_WHY STRING,
#     STATUS STRING,
#     RUN_DT_PST TIMESTAMP_NTZ
#     )

#     """

#     ret_db_cursor_eb.execute(create_table_query_campaigns)


#     create_table_query_campaigns = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_details (
#     CREATED_AT DATE,
#     SUBMITTED_AT DATE,
#     TARGETED_DATE_START DATE,
#     TARGETED_DATE_END DATE,
#     ID INT,
#     MOD_ID INT,
#     OBFUSCATED_ID STRING,
#     NAME STRING,
#     LOB STRING,
#     STATE STRING,
#     LIFECYCLE STRING,
#     LIFECYCLE_SUBTYPE STRING,
#     CLASSIFICATION STRING,
#     INDICATOR_TYPE STRING,
#     REQUEST_CATEGORY STRING,
#     REQUEST_TYPE STRING,
#     ANALYSIS_REQUIRED STRING,
#     STOREFRONTS_COUNT INT,
#     ESTIMATED_AUDIENCE STRING,
#     DISCLOSURE STRING,
#     CAMPAIGN_TYPE STRING,
#     COMPUTED_DEPENDENCIES STRING,
#     COMPUTED_CAMPAIGN_TYPES STRING,
#     COMPUTED_CHANNELS STRING,
#     COMPUTED_LOCALIZATION_STOREFRONTS STRING,
#     COMPUTED_TAGS STRING,
#     STRATEGY_DRI STRING,
#     BUILD_DRI STRING,
#     UAT_DRI STRING,
#     AUDIENCE_DRI STRING,
#     AUDIENCE_UAT_DRI STRING,
#     FORECAST_DRI STRING,
#     ANALYTICS_DRI STRING,
#     DESCRIPTION_WHAT STRING,
#     DESCRIPTION_WHEN STRING,
#     DESCRIPTION_WHO STRING,
#     DESCRIPTION_WHY STRING,
#     STATUS STRING,
#     RUN_DT_PST TIMESTAMP_NTZ
#     )

#     """

#     ret_db_cursor_eb.execute(create_table_query_campaigns)


#     create_table_query_campaign_linked_documents = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_linked_documents (
#     CAMPAIGN_ID INT,
#     OBFUSCATED_ID STRING,
#     DOCUMENT_NAME STRING,
#     DOCUMENT_URL STRING,
#     RUN_DT_PST TIMESTAMP_NTZ
#     )

#     """

#     ret_db_cursor_eb.execute(create_table_query_campaign_linked_documents)




#     create_table_query_campaign_journey_links = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_journey_links (
#     CAMPAIGN_ID INT,
#     OBFUSCATED_ID STRING,
#     LINK_NAME STRING,
#     LINK_URL STRING,
#     RUN_DT_PST TIMESTAMP_NTZ
#     )

#     """

#     ret_db_cursor_eb.execute(create_table_query_campaign_journey_links)

    

#     create_table_query_scores_monthly = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_capacity (
#     ID INT,
#     CREATED_AT DATE,
#     TARGETED_DATE_START DATE,
#     TARGETED_DATE_END DATE,
#     MOD_ID INT,
#     OBFUSCATED_ID STRING,
#     SCORE_MONTH DATE,
#     AUDIENCE_ACTUAL FLOAT,
#     BUILD_ACTUAL FLOAT,
#     UAT_ACTUAL FLOAT,
#     AUDIENCE_UAT_ACTUAL FLOAT,
#     AUDIENCE_ESTIMATED FLOAT,
#     BUILD_ESTIMATED FLOAT,
#     UAT_ESTIMATED FLOAT,
#     AUDIENCE_UAT_ESTIMATED FLOAT,
#     RUN_DT_PST TIMESTAMP_NTZ
#     )
#     """

#     ret_db_cursor_eb.execute(create_table_query_scores_monthly)

#     create_table_query_variants = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_variants_capacity(
#     CAMPAIGN_ID INT,
#     VARIANT_ID INT,
#     NAME STRING,
#     OBFUSCATED_ID STRING,
#     CAMPAIGN_OBFUSCATED_ID STRING,
#     CREATED_AT DATE,
#     TARGETED_LAUNCH_DT DATE,
#     SCORE_MONTH DATE,
#     SEGMENTS STRING,
#     DESCRIPTION STRING,
#     STATE STRING,
#     COMPUTED_LOCALES STRING,
#     BUILD_DRI STRING,
#     UAT_DRI STRING,
#     BUILD_STATUS STRING,
#     UAT_STATUS STRING,
#     BUILD_ACTUAL FLOAT,
#     UAT_ACTUAL FLOAT,
#     BUILD_ESTIMATED FLOAT,
#     UAT_ESTIMATED FLOAT,
#     TOTAL_ACTUAL FLOAT,
#     TOTAL_ESTIMATED FLOAT,
#     RUN_DT_PST TIMESTAMP_NTZ
#     )
#     """

#     ret_db_cursor_eb.execute(create_table_query_variants)
    

#     create_table_query_campaigns_and_variants_monthly_capacity = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_monthly_capacity (
#     CREATED_AT DATE,
#     TARGETED_DATE_START DATE,
#     TARGETED_DATE_END DATE,
#     ID INT,
#     MOD_ID INT,
#     OBFUSCATED_ID STRING,
#     TYPE STRING,
#     SCORE_MONTH DATE,
#     STRATEGY_DRI STRING,
#     BUILD_DRI STRING,
#     UAT_DRI STRING,
#     AUDIENCE_DRI STRING,
#     AUDIENCE_UAT_DRI STRING,
#     AUDIENCE_ACTUAL FLOAT,
#     BUILD_ACTUAL FLOAT,
#     UAT_ACTUAL FLOAT,
#     AUDIENCE_UAT_ACTUAL FLOAT,
#     AUDIENCE_ESTIMATED FLOAT,
#     BUILD_ESTIMATED FLOAT,
#     UAT_ESTIMATED FLOAT,
#     AUDIENCE_UAT_ESTIMATED FLOAT,
#     TOTAL_ACTUAL FLOAT,
#     TOTAL_ESTIMATED FLOAT,
#     RUN_DT_PST TIMESTAMP_NTZ
# )
# """

#     ret_db_cursor_eb.execute(create_table_query_campaigns_and_variants_monthly_capacity)
    


#     create_table_query_campaign_dris = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_dris (
#     ID INT,
#     CAMPAIGN_ID INT,
#     DRI_ROLE_ID INT,
#     NAME STRING,
#     DSID BIGINT,
#     DRI_TYPE STRING,
#     CREATED_AT DATE,
#     UPDATED_AT DATE,
#     DELETED_AT DATE,
#     EMAIL STRING,
#     RUN_DT_PST TIMESTAMP_NTZ
# )
# """

#     ret_db_cursor_eb.execute(create_table_query_campaign_dris)


#     create_table_query_project_dris = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_project_dris (
#     ID INT,
#     PROJECT_ID INT,
#     DRI_ROLE_ID INT,
#     NAME STRING,
#     DSID BIGINT,
#     DRI_TYPE STRING,
#     CREATED_AT DATE,
#     UPDATED_AT DATE,
#     DELETED_AT DATE,
#     EMAIL STRING,
#     RUN_DT_PST TIMESTAMP_NTZ
# )
# """

#     ret_db_cursor_eb.execute(create_table_query_project_dris)




#     create_table_query_projects = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_projects (
#     ID INT,
#     CREATED_AT DATE,
#     DELETED_AT DATE,
#     ESTIMATED_AUDIENCE STRING,
#     LAST_MODIFIED_BY STRING,
#     LINKED_DOCUMENTS_ID INT,
#     LOB STRING,
#     MOD_ID INT,
#     NAME STRING,
#     OBFUSCATED_ID STRING,
#     PRODUCT_DRI_NAME STRING,
#     PRODUCT_DRI_DSID BIGINT,
#     PROJECT_MANAGER_DRI_NAME STRING,
#     PROJECT_MANAGER_DRI_DSID BIGINT,
#     PUBLIC_ID INT,
#     REQUESTOR_DRI_NAME STRING,
#     REQUESTOR_DRI_DSID BIGINT,
#     REQUEST_TYPE STRING,
#     STATE STRING,
#     STATUS STRING,
#     STATUS_NOW STRING,
#     STATUS_NEXT STRING,
#     SUBMITTED_AT DATE,
#     TAGS STRING,
#     TARGETED_DATE_END DATE,
#     TARGETED_DATE_START DATE,
#     UPDATED_AT DATE,
#     DISCLOSURE STRING,
#     PROJECT_TYPE STRING,
#     RUN_DT_PST TIMESTAMP_NTZ
# )
# """

#     ret_db_cursor_eb.execute(create_table_query_projects)



#     create_table_query_project_documents = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_project_documents (
#     PROJECT_ID INT,
#     DOCUMENT_NAME STRING,
#     DOCUMENT_URL STRING,
#     RUN_DT_PST TIMESTAMP_NTZ
# )
# """

#     ret_db_cursor_eb.execute(create_table_query_project_documents)






#     create_table_query_wbs = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_wbs (
#     TYPE STRING,
#     ID INT,
#     TASK_ID INT,
#     TASK_NAME STRING,
#     TASK_DESCRIPTION STRING,
#     ASSIGNEE_NAME STRING,
#     ASSIGNEE_ID STRING,
#     TASK_DUE_DATE DATE,
#     COMPLETED BOOLEAN,
#     CREATED_AT DATE,
#     UPDATED_AT DATE,
#     DELETED_AT DATE,
#     RUN_DT_PST TIMESTAMP_NTZ
#     )
# """







#     ret_db_cursor_eb.execute(create_table_query_wbs)


#     create_table_query_available_capacity = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_available_capacity (
#     CAPACITY_MONTH DATE,
#     LOB STRING,
#     TEAM STRING,
#     RESOURCE STRING,
#     CAPACITY_AMOUNT FLOAT,
#     RUN_DT_PST TIMESTAMP_NTZ
#     )
# """

#     ret_db_cursor_eb.execute(create_table_query_available_capacity)

#     create_table_query_dri_roles = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_dri_roles (
#     ID INT,
#     NAME STRING,
#     DS_GROUP_ID INT,
#     CREATED_AT DATE,
#     UPDATED_AT DATE,
#     LEGACY_NAMES STRING,
#     TEAM STRING,
#     RUN_DT_PST TIMESTAMP_NTZ
#     )
# """ 

#     ret_db_cursor_eb.execute(create_table_query_dri_roles)




#     create_table_query_intake_histories = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_intake_histories (
#     ACTIVITY STRING,
#     AMOUNT FLOAT,
#     COMMENT STRING,
#     CREATED_AT DATE,
#     FROM_FIELD STRING,
#     ID INT,
#     INTAKE_CAPACITY_ID INT,
#     INTAKE STRING,
#     REQUEST STRING,
#     LOB STRING,
#     TEAM STRING,
#     RESOURCE STRING,
#     USER_NAME STRING,
#     USER_DSID BIGINT,
#     UPDATED_AT DATE,
#     RUN_DT_PST TIMESTAMP_NTZ
#     )
# """ 

#     ret_db_cursor_eb.execute(create_table_query_intake_histories)



#     create_table_query_teams = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_teams (
#     ID NUMBER,
#     UUID STRING,
#     MANAGER_DSID STRING,
#     NAME STRING,
#     DEFAULT_CAPACITY_POINTS FLOAT,
#     DEFAULT_UNIT STRING,
#     CREATED_AT DATE,
#     UPDATED_AT DATE,
#     RUN_DT_PST TIMESTAMP_NTZ
#     )

#     """

#     ret_db_cursor_eb.execute(create_table_query_teams)



#     create_table_query_team_directs = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_teams_directs (
#     TEAM_ID NUMBER,
#     MANAGER_DSID STRING,
#     DSID STRING,
#     NAME STRING,
#     SOURCE STRING,
#     RUN_DT_PST TIMESTAMP_NTZ
#     )

#     """

#     ret_db_cursor_eb.execute(create_table_query_team_directs)



#     create_table_query_work_allocations = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_work_allocations (
#     ID NUMBER,
#     UUID STRING,
#     IS_ACTIVE BOOLEAN,
#     DSID STRING,
#     NAME STRING,
#     EMAIL STRING,
#     TEAM_ID NUMBER,
#     WEEK_START_DATE DATE,
#     ALLOCATABLE_TYPE STRING,
#     ALLOCATABLE_ID STRING,
#     POINTS_ALLOCATED FLOAT,
#     CREATED_AT DATE,
#     UPDATED_AT DATE,
#     RUN_DT_PST TIMESTAMP_NTZ
#     )

#     """

#     ret_db_cursor_eb.execute(create_table_query_work_allocations)



#     create_table_query_common_categories = """
#     CREATE or REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_common_categories (
#     ID NUMBER,
#     UUID STRING,
#     NAME STRING,
#     TYPE STRING,
#     IS_ACTIVE BOOLEAN,
#     DESCRIPTION STRING,
#     LOB STRING,
#     CREATED_AT DATE,
#     UPDATED_AT DATE,
#     RUN_DT_PST TIMESTAMP_NTZ
#     )

#     """

#     ret_db_cursor_eb.execute(create_table_query_common_categories)


# # Table creation for new campaign analytics API version


# # ============================================================
# # SNOWFLAKE DDL: CREATE OR REPLACE TABLE STATEMENTS
# # ============================================================

# # ------------------------------------------------------------
# # TABLE 1: campaign_analytics_base
# # ------------------------------------------------------------
#     CREATE_CAMPAIGN_ANALYTICS_BASE = """
#         CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_base (
#         ID                                  NUMBER          NOT NULL,
#         CAMPAIGN_ID                         NUMBER,
#         FORECAST_AMOUNT_DEPRECATED          FLOAT,
#         FORECAST_AUDIENCE_DEPRECATED        FLOAT,
#         FORECAST_BASELINE_RATE_DEPRECATED   FLOAT,
#         FORECAST_DAYS_DEPRECATED            FLOAT,
#         FORECAST_EXPECTED_LIFT_DEPRECATED   FLOAT,
#         FORECAST_METRIC_DEPRECATED          VARCHAR,
#         DC_REDACTED                         VARIANT,
#         MEASUREMENT_INTENT                  VARIANT,
#         CREATED_AT                          TIMESTAMP_NTZ,
#         UPDATED_AT                          TIMESTAMP_NTZ,
#         CAMPAIGN_OBFUSCATED_ID              VARCHAR,
#         RUN_DT_PST                          TIMESTAMP_NTZ,
#         CONSTRAINT PK_PMO_JUPITER_CAMPAIGN_ANALYTICS_BASE PRIMARY KEY (ID)
#     );
#     """

#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_BASE)



#     CREATE_CAMPAIGN_ANALYTICS_MEASUREMENT_INTENT = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent (
#         CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#         ID                                  VARCHAR         NOT NULL,
#         ANALYSIS_DRI_NAME                   VARCHAR,
#         ANALYSIS_DRI_DSID                   NUMBER,
#         ANALYSIS_ETA                        TIMESTAMP_NTZ,
#         ANALYTICS_DELIVERY_DATE             TIMESTAMP_NTZ,
#         ASSIGNMENT_DATERANGE                VARCHAR,
#         AUDIENCE_TRAFFIC_SPLIT              VARCHAR,
#         CATEGORY                            VARCHAR,
#         DESCRIPTION                         VARCHAR,
#         EXPERIMENT_END_DATE_ESTIMATE        TIMESTAMP_NTZ,
#         EXPERIMENT_HYPOTHESIS               VARCHAR,
#         EXPERIMENT_TYPE                     VARCHAR,
#         IS_EXPERIMENT                       BOOLEAN,
#         LAST_MODIFIED_BY                    VARCHAR,
#         MEASUREMENT_DESIGN                  VARCHAR,
#         MEASUREMENT_SYSTEM                  VARCHAR,
#         MOD_ID                              NUMBER,
#         REPORTING_CADENCE                   VARCHAR,
#         REQUEST_REVIEW_STATUS               VARCHAR,
#         TIME_TO_REACH_STAT_SIG              VARCHAR,
#         RESULTS_WINNING_BRANCH              VARCHAR,
#         RESULTS_WINNING_SEGMENT             VARCHAR,
#         RESULTS_WINNING_VARIANT             VARCHAR,
#         RUN_DT_PST                          TIMESTAMP_NTZ,
#         CONSTRAINT PK_PMO_JUPITER_MEASUREMENT_INTENT PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, ID),
#         CONSTRAINT FK_PMO_JUPITER_MI_CAMPAIGN_ANALYTICS
#             FOREIGN KEY (CAMPAIGN_ANALYTICS_ID)
#             REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_base (ID)
#     );
#     """

#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_MEASUREMENT_INTENT)


#     CREATE_CAMPAIGN_ANALYTICS_MEASUREMENT_INTENT_BRANCHES = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent_branches (
#     CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#     MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#     ID                                  VARCHAR         NOT NULL,
#     NAME                                VARCHAR,
#     STEP_URL                            VARCHAR,
#     RUN_DT_PST                          TIMESTAMP_NTZ,
#     CONSTRAINT PK_PMO_JUPITER_MI_BRANCHES PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID),
#     CONSTRAINT FK_PMO_JUPITER_MI_BRANCHES_MI
#         FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID)
#         REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent (CAMPAIGN_ANALYTICS_ID, ID)
# );
# """

#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_MEASUREMENT_INTENT_BRANCHES)



#     CREATE_CAMPAIGN_ANALYTICS_MEASUREMENT_INTENT_KPIS = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent_kpis (
#     CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#     MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#     ID                                  VARCHAR         NOT NULL,
#     KPI                                 VARCHAR,
#     ATTRIBUTION_TYPE                    VARCHAR,
#     ATTRIBUTION_WINDOW                  NUMBER,
#     PRIMARY_KPI                         BOOLEAN,
#     RUN_DT_PST                          TIMESTAMP_NTZ,
#     CONSTRAINT PK_PMO_JUPITER_MI_KPIS PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID),
#     CONSTRAINT FK_PMO_JUPITER_MI_KPIS_MI
#         FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID)
#         REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent (CAMPAIGN_ANALYTICS_ID, ID)
# );
# """

#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_MEASUREMENT_INTENT_KPIS)


#     CREATE_CAMPAIGN_ANALYTICS_MEASUREMENT_INTENT_SEGMENTS = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent_segments (
#     CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#     MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#     ID                                  VARCHAR         NOT NULL,
#     NAME                                VARCHAR,
#     NOTES                               VARCHAR,
#     RUN_DT_PST                          TIMESTAMP_NTZ,
#     CONSTRAINT PK_PMO_JUPITER_MI_SEGMENTS PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID),
#     CONSTRAINT FK_PMO_JUPITER_MI_SEGMENTS_MI
#         FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID)
#         REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent (CAMPAIGN_ANALYTICS_ID, ID)
# );
#     """

#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_MEASUREMENT_INTENT_SEGMENTS)



#     CREATE_CAMPAIGN_ANALYTICS_MEASUREMENT_INTENT_VARIANTS = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent_variants (
#     CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#     MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#     ID                                  NUMBER          NOT NULL,
#     NAME                                VARCHAR,
#     NOTES                               VARCHAR,
#     STATE                               VARCHAR,
#     SELECTED                            BOOLEAN,
#     RUN_DT_PST                          TIMESTAMP_NTZ,
#     CONSTRAINT PK_PMO_JUPITER_MI_VARIANTS PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID),
#     CONSTRAINT FK_PMO_JUPITER_MI_VARIANTS_MI
#         FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID)
#         REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent (CAMPAIGN_ANALYTICS_ID, ID)
# );
# """

#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_MEASUREMENT_INTENT_VARIANTS)


#     CREATE_CAMPAIGN_ANALYTICS_MEASUREMENT_SUPPORTING_DOCS = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent_supporting_documents (
#     CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#     MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#     ID                                  NUMBER          NOT NULL,
#     URL                                 VARCHAR,
#     NAME                                VARCHAR,
#     RUN_DT_PST                          TIMESTAMP_NTZ,
#     CONSTRAINT PK_PMO_JUPITER_MI_SUPPORTING_DOCS PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID),
#     CONSTRAINT FK_PMO_JUPITER_MI_SUPPORTING_DOCS_MI
#         FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID)
#         REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent (CAMPAIGN_ANALYTICS_ID, ID)
# );
# """

#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_MEASUREMENT_SUPPORTING_DOCS)


#     CREATE_CAMPAIGN_ANALYTICS_FORECAST_KPIS = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_forecast_kpis (
#     CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#     MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#     ID                                  VARCHAR         NOT NULL,
#     KPI                                 VARCHAR,
#     DAYS                                NUMBER,
#     AMOUNT                              FLOAT,
#     AUDIENCE                            NUMBER,
#     SELECTED                            BOOLEAN,
#     BASELINE_RATE                       FLOAT,
#     AMOUNT_LIFT_RATE                    FLOAT,
#     RUN_DT_PST                          TIMESTAMP_NTZ,
#     CONSTRAINT PK_PMO_JUPITER_FORECAST_KPIS PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID),
#     CONSTRAINT FK_PMO_JUPITER_FORECAST_KPIS_MI
#         FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID)
#         REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent (CAMPAIGN_ANALYTICS_ID, ID)
# );
# """
#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_FORECAST_KPIS)


#     CREATE_CAMPAIGN_ANALYTICS_FORECAST_BRANCHES = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_forecast_branches (
#     CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#     MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#     ID                                  VARCHAR         NOT NULL,
#     NAME                                VARCHAR,
#     RUN_DT_PST                          TIMESTAMP_NTZ,
#     CONSTRAINT PK_PMO_JUPITER_FORECAST_BRANCHES PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID),
#     CONSTRAINT FK_PMO_JUPITER_FORECAST_BRANCHES_MI
#         FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID)
#         REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent (CAMPAIGN_ANALYTICS_ID, ID)
# );
# """
#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_FORECAST_BRANCHES)



#     CREATE_CAMPAIGN_ANALYTICS_FORECAST_BRANCH_KPIS = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_forecast_branch_kpis (
#     CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#     MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#     BRANCH_ID                           VARCHAR         NOT NULL,
#     ID                                  VARCHAR         NOT NULL,
#     KPI                                 VARCHAR,
#     DAYS                                NUMBER,
#     AMOUNT                              FLOAT,
#     AUDIENCE                            NUMBER,
#     SELECTED                            BOOLEAN,
#     BASELINE_RATE                       FLOAT,
#     AMOUNT_LIFT_RATE                    FLOAT,
#     RUN_DT_PST                          TIMESTAMP_NTZ,
#     CONSTRAINT PK_PMO_JUPITER_FORECAST_BRANCH_KPIS PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, BRANCH_ID, ID),
#     CONSTRAINT FK_PMO_JUPITER_FORECAST_BRANCH_KPIS_BRANCH
#         FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, BRANCH_ID)
#         REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_forecast_branches (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID)
# );
# """

#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_FORECAST_BRANCH_KPIS)




#     CREATE_CAMPAIGN_ANALYTICS_FORECAST_SEGMENTS = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_forecast_segments (
#         CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#         MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#         ID                                  VARCHAR         NOT NULL,
#         NAME                                VARCHAR,
#         RUN_DT_PST                          TIMESTAMP_NTZ,
#         CONSTRAINT PK_PMO_JUPITER_FORECAST_SEGMENTS PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID),
#         CONSTRAINT FK_PMO_JUPITER_FORECAST_SEGMENTS_MI
#             FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID)
#             REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent (CAMPAIGN_ANALYTICS_ID, ID)
#     );
# """



#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_FORECAST_SEGMENTS)


#     CREATE_CAMPAIGN_ANALYTICS_FORECAST_SEGMENT_KPIS = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_forecast_segment_kpis (
#         CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#         MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#         SEGMENT_ID                          VARCHAR         NOT NULL,
#         ID                                  VARCHAR         NOT NULL,
#         KPI                                 VARCHAR,
#         DAYS                                NUMBER,
#         AMOUNT                              FLOAT,
#         AUDIENCE                            NUMBER,
#         SELECTED                            BOOLEAN,
#         BASELINE_RATE                       FLOAT,
#         AMOUNT_LIFT_RATE                    FLOAT,
#         RUN_DT_PST                          TIMESTAMP_NTZ,
#         CONSTRAINT PK_PMO_JUPITER_FORECAST_SEGMENT_KPIS PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, SEGMENT_ID, ID),
#         CONSTRAINT FK_PMO_JUPITER_FORECAST_SEGMENT_KPIS_SEGMENT
#             FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, SEGMENT_ID)
#             REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_forecast_segments (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID)
#     );
#     """

#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_FORECAST_SEGMENT_KPIS)



#     CREATE_CAMPAIGN_ANALYTICS_FORECAST_VARIANTS = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_forecast_variants (
#         CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#         MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#         ID                                  VARCHAR         NOT NULL,
#         NAME                                VARCHAR,
#         RUN_DT_PST                          TIMESTAMP_NTZ,
#         CONSTRAINT PK_PMO_JUPITER_FORECAST_VARIANTS PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID),
#         CONSTRAINT FK_PMO_JUPITER_FORECAST_VARIANTS_MI
#             FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID)
#             REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent (CAMPAIGN_ANALYTICS_ID, ID)
#     );

# """
#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_FORECAST_VARIANTS)




#     CREATE_CAMPAIGN_ANALYTICS_FORECAST_VARIANT_KPIS = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_forecast_variant_kpis (
#         CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#         MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#         VARIANT_ID                          VARCHAR         NOT NULL,
#         ID                                  VARCHAR         NOT NULL,
#         KPI                                 VARCHAR,
#         DAYS                                NUMBER,
#         AMOUNT                              FLOAT,
#         AUDIENCE                            NUMBER,
#         SELECTED                            BOOLEAN,
#         BASELINE_RATE                       FLOAT,
#         AMOUNT_LIFT_RATE                    FLOAT,
#         RUN_DT_PST                          TIMESTAMP_NTZ,
#         CONSTRAINT PK_PMO_JUPITER_FORECAST_VARIANT_KPIS PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, VARIANT_ID, ID),
#         CONSTRAINT FK_PMO_JUPITER_FORECAST_VARIANT_KPIS_VARIANT
#             FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, VARIANT_ID)
#             REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_forecast_variants (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID)
#     );
#     """

#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_FORECAST_VARIANT_KPIS)




#     CREATE_CAMPAIGN_ANALYTICS_RESULTS_KPIS = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_results_kpis (
#     CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#     MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#     ID                                  VARCHAR         NOT NULL,
#     KPI                                 VARCHAR,
#     AMOUNT                              FLOAT,
#     AMOUNT_LIFT_RATE                    FLOAT,
#     ANALYSIS_TIMEFRAME                  VARCHAR,
#     AUDIENCE                            NUMBER,
#     HOLDOUT_KPI                         FLOAT,
#     SELECTED                            BOOLEAN,
#     STAT_SIG                            BOOLEAN,
#     TARGET_KPI                          FLOAT,
#     RUN_DT_PST                          TIMESTAMP_NTZ,
#     CONSTRAINT PK_PMO_JUPITER_RESULTS_KPIS PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID),
#     CONSTRAINT FK_PMO_JUPITER_RESULTS_KPIS_MI
#         FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID)
#         REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent (CAMPAIGN_ANALYTICS_ID, ID)
# );
# """

#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_RESULTS_KPIS)



#     CREATE_CAMPAIGN_ANALYTICS_RESULTS_BRANCHES = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_results_branches (
#     CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#     MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#     ID                                  VARCHAR         NOT NULL,
#     NAME                                VARCHAR,
#     COMPARE_TO                          VARCHAR,
#     HOLDOUT_AUDIENCE                    NUMBER,
#     TARGET_AUDIENCE                     NUMBER,
#     WINNING_BRANCH                      BOOLEAN,
#     RUN_DT_PST                          TIMESTAMP_NTZ,
#     CONSTRAINT PK_PMO_JUPITER_RESULTS_BRANCHES PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID),
#     CONSTRAINT FK_PMO_JUPITER_RESULTS_BRANCHES_MI
#         FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID)
#         REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent (CAMPAIGN_ANALYTICS_ID, ID)
# );
# """
#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_RESULTS_BRANCHES)


#     CREATE_CAMPAIGN_ANALYTICS_RESULTS_BRANCH_KPIS = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_results_branch_kpis (
#     CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#     MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#     BRANCH_ID                           VARCHAR         NOT NULL,
#     ID                                  VARCHAR         NOT NULL,
#     KPI                                 VARCHAR,
#     AMOUNT                              FLOAT,
#     AMOUNT_LIFT_RATE                    FLOAT,
#     ANALYSIS_TIMEFRAME                  VARCHAR,
#     AUDIENCE                            NUMBER,
#     HOLDOUT_KPI                         FLOAT,
#     SELECTED                            BOOLEAN,
#     STAT_SIG                            BOOLEAN, 
#     TARGET_KPI                          FLOAT,
#     RUN_DT_PST                          TIMESTAMP_NTZ,
#     CONSTRAINT PK_PMO_JUPITER_RESULTS_BRANCH_KPIS PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, BRANCH_ID, ID),
#     CONSTRAINT FK_PMO_JUPITER_RESULTS_BRANCH_KPIS_BRANCH
#         FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, BRANCH_ID)
#         REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_results_branches (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID)
# );
# """
#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_RESULTS_BRANCH_KPIS)


#     CREATE_CAMPAIGN_ANALYTICS_RESULTS_SEGMENTS = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_results_segments (
#     CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#     MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#     ID                                  VARCHAR         NOT NULL,
#     NAME                                VARCHAR,
#     COMPARE_TO                          VARCHAR,
#     HOLDOUT_AUDIENCE                    NUMBER,
#     TARGET_AUDIENCE                     NUMBER,
#     WINNING_SEGMENT                     BOOLEAN,
#     RUN_DT_PST                          TIMESTAMP_NTZ,
#     CONSTRAINT PK_PMO_JUPITER_RESULTS_SEGMENTS PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID),
#     CONSTRAINT FK_PMO_JUPITER_RESULTS_SEGMENTS_MI
#         FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID)
#         REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent (CAMPAIGN_ANALYTICS_ID, ID)
# );
# """

#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_RESULTS_SEGMENTS)


#     CREATE_CAMPAIGN_ANALYTICS_RESULTS_SEGMENT_KPIS = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_results_segment_kpis (
#         CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#         MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#         SEGMENT_ID                          VARCHAR         NOT NULL,
#         ID                                  VARCHAR         NOT NULL,
#         KPI                                 VARCHAR,
#         AMOUNT                              FLOAT,
#         AMOUNT_LIFT_RATE                    FLOAT,
#         ANALYSIS_TIMEFRAME                  VARCHAR,
#         AUDIENCE                            NUMBER,
#         HOLDOUT_KPI                         FLOAT,
#         SELECTED                            BOOLEAN,
#         STAT_SIG                            BOOLEAN,
#         TARGET_KPI                          FLOAT,
#         RUN_DT_PST                          TIMESTAMP_NTZ,
#         CONSTRAINT PK_PMO_JUPITER_RESULTS_SEGMENT_KPIS PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, SEGMENT_ID, ID),
#         CONSTRAINT FK_PMO_JUPITER_RESULTS_SEGMENT_KPIS_SEGMENT
#             FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, SEGMENT_ID)
#             REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_results_segments (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID)
#     );
# """

#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_RESULTS_SEGMENT_KPIS)

#     CREATE_CAMPAIGN_ANALYTICS_RESULTS_VARIANTS = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_results_variants (
#     CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#     MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#     ID                                  NUMBER          NOT NULL,
#     NAME                                VARCHAR,
#     COMPARE_TO                          VARCHAR,
#     HOLDOUT_AUDIENCE                    NUMBER,
#     TARGET_AUDIENCE                     NUMBER,
#     VARIANT_TYPE                        VARCHAR,
#     WINNING_VARIANT                     BOOLEAN,
#     RUN_DT_PST                          TIMESTAMP_NTZ,
#     CONSTRAINT PK_PMO_JUPITER_RESULTS_VARIANTS PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID),
#     CONSTRAINT FK_PMO_JUPITER_RESULTS_VARIANTS_MI
#         FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID)
#         REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_measurement_intent (CAMPAIGN_ANALYTICS_ID, ID)
# );
# """

#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_RESULTS_VARIANTS)


#     CREATE_CAMPAIGN_ANALYTICS_RESULTS_VARIANT_KPIS = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_results_variant_kpis (
#     CAMPAIGN_ANALYTICS_ID               NUMBER          NOT NULL,
#     MEASUREMENT_INTENT_ID               VARCHAR         NOT NULL,
#     VARIANT_ID                          NUMBER          NOT NULL,
#     ID                                  VARCHAR         NOT NULL,
#     KPI                                 VARCHAR,
#     AMOUNT                              FLOAT,
#     AMOUNT_LIFT_RATE                    FLOAT,
#     ANALYSIS_TIMEFRAME                  VARCHAR,
#     AUDIENCE                            NUMBER,
#     HOLDOUT_KPI                         FLOAT,
#     SELECTED                            BOOLEAN,
#     STAT_SIG                            BOOLEAN,
#     TARGET_KPI                          FLOAT,
#     RUN_DT_PST                          TIMESTAMP_NTZ,
#     CONSTRAINT PK_PMO_JUPITER_RESULTS_VARIANT_KPIS PRIMARY KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, VARIANT_ID, ID),
#     CONSTRAINT FK_PMO_JUPITER_RESULTS_VARIANT_KPIS_VARIANT
#         FOREIGN KEY (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, VARIANT_ID)
#         REFERENCES GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.pmo_jupiter_campaign_analytics_results_variants (CAMPAIGN_ANALYTICS_ID, MEASUREMENT_INTENT_ID, ID)
# );
# """

#     ret_db_cursor_eb.execute(CREATE_CAMPAIGN_ANALYTICS_RESULTS_VARIANT_KPIS)


#     CREATE_MONTHLY_CAPACITY_BY_USER = """
#     CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_MONTHLY_CAPACITY_BY_USER (
#     NAME                                STRING,
#     ROLE                                STRING,
#     CAPACITY_ALLOCATION_DATE                       DATE,
#     CAPACITY_ALLOCATION                          INTEGER,
#     RUN_DT_PST                          TIMESTAMP_NTZ
# );
# """

#     ret_db_cursor_eb.execute(CREATE_MONTHLY_CAPACITY_BY_USER)


#     CREATE_PMO_JUPITER_ANALYTICS_RPT_DQ_CHECK_LOG = """
#         CREATE OR REPLACE TABLE GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.PMO_JUPITER_ANALYTICS_REPORTING_DQ_LOG (
#         LOG_ID              NUMBER          IDENTITY(1,1),
#         RUN_ID              VARCHAR(36),
#         PIPELINE_NAME       VARCHAR(100)    NOT NULL,
#         TABLE_NAME          VARCHAR(200)    NOT NULL,
#         CHECK_NAME          VARCHAR(100)    NOT NULL,
#         CHECK_CATEGORY      VARCHAR(50),
#         CHECK_SEVERITY      VARCHAR(20)     NOT NULL,
#         CHECK_STATUS        VARCHAR(20)     NOT NULL,
#         CHECK_DETAILS       VARCHAR(4000),
#         ROWS_AFFECTED       NUMBER          DEFAULT 0,
#         ROWS_TOTAL          NUMBER,
#         THRESHOLD_VALUE     FLOAT,
#         ACTUAL_VALUE        FLOAT,
#         RUN_START_TIME_PST  TIMESTAMP_NTZ,
#         RUN_TIMESTAMP_UTC   TIMESTAMP_NTZ   NOT NULL,
#         PROCEDURE_NAME      VARCHAR(200),
#         ENVIRONMENT         VARCHAR(20)     DEFAULT 'PROD',
#         CONSTRAINT PK_PMO_JUPITER_DQ_LOG PRIMARY KEY (LOG_ID)
# );


#     """

#     ret_db_cursor_eb.execute(CREATE_PMO_JUPITER_ANALYTICS_RPT_DQ_CHECK_LOG)


    CREATE_PMO_JUPITER_PIPELINE_VALIDATION_LOG = """
    CREATE TABLE IF NOT EXISTS GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.JUPITER_API_VALIDATION_LOG (
    LOG_ID              NUMBER AUTOINCREMENT PRIMARY KEY,
    RUN_ID              VARCHAR(36)  NOT NULL,
    PIPELINE_NAME       VARCHAR(100) NOT NULL,
    ENDPOINT_NAME       VARCHAR(200),
    STAGE               VARCHAR(50)  NOT NULL,   -- 'CONNECT' | 'FETCH' | 'LOAD'
    STATUS              VARCHAR(20)  NOT NULL,   -- 'SUCCESS' | 'ERROR' | 'WARNING'

    -- API pagination / fetch details (answers: how many pages / records / iterations)
    EXPECTED_RECORDS     NUMBER,      -- total record count reported by API before fetch
    RECORDS_READ         NUMBER,      -- actual records fetched from API
    RECORDS_PER_PAGE     NUMBER DEFAULT 500,
    TOTAL_PAGES          NUMBER,      -- ceil(RECORDS_READ / RECORDS_PER_PAGE)
    ITERATIONS_NEEDED    NUMBER,      -- API calls needed at 500/call
    COMPUTED_SIZE_INPUT  NUMBER,      -- size_input actually sent to the API (with buffer)

    -- Load details
    RECORDS_LOADED       NUMBER,
    RECORDS_FAILED       NUMBER,
    TARGET_TABLE          VARCHAR(200),
    LOAD_TYPE             VARCHAR(20),   -- 'INSERT' | 'UPSERT' | 'TRUNCATE_INSERT' etc.

    -- Error / retry details
    HTTP_STATUS_CODE     NUMBER,
    RETRY_COUNT           NUMBER DEFAULT 0,
    ERROR_MESSAGE         VARCHAR(4000),

    -- Timing
    START_TIME             TIMESTAMP_NTZ,
    END_TIME                TIMESTAMP_NTZ,
    DURATION_SECONDS         FLOAT,
    ERROR_TYPE              VARCHAR(100),
    CREATED_AT                TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);"""

    ret_db_cursor_eb.execute(CREATE_PMO_JUPITER_PIPELINE_VALIDATION_LOG)

    print("Snowflake tables created successfully.")

    ret_db_cursor_eb.close()
    get_snowflake_connection().close()
