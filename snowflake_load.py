
import pandas as pd
import numpy as np
import snowflake.connector as sfconnector
from tomlkit import datetime
from loaders.snowflake_table_creation import get_snowflake_connection_using_oauth
import utils.common_functions as common_functions
import json
from pathlib import Path
import snowflake_config as sf_config
from cryptography.hazmat.primitives import serialization
from snowauth.idms_oauth_api import IDMSAPI



# def get_snowflake_connection_using_oauth():
#     access_profile = {
#         "email": 'm_eswarachandra@apple.com',
#         "apple_connect_id": 'meswarachandra',
#         "sf_env": 'ist-gbi',
#         "sf_warehouse": '',
#         "sf_database": '',
#         "sf_schema": '',
#         "sf_role": 'GBI_MARKETING_BAP_DB_CEP_ITS_BIZ_APP_MAIN_ROLE',
#     }

#     sf_connection = IDMSAPI.get_snowflake_connection_using_oauth(access_profile)
#     return sf_connection



from utils.logger import get_logger

logger = get_logger(__name__)

# get snowflake config connection params
def get_snowflake_config_connection_params():
    try:
        snowflake_config = sf_config.load_snowflake_config()
        SNOWFLAKE_CONNECTION_PARAMS = snowflake_config["connection"]
        return SNOWFLAKE_CONNECTION_PARAMS
    except Exception as e:
        logger.error("Failed to load Snowflake configuration")
        logger.exception("Failed to load Snowflake connection parameters: %s", e)
        return None
    
def get_snowflake_connection_using_oauth_with_private_key():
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

# get snowflake config connection tables
def get_snowflake_config_connection_tables():
    try:
        snowflake_config = sf_config.load_snowflake_config()
        SNOWFLAKE_TABLES = snowflake_config["tables"]
        return SNOWFLAKE_TABLES
    except Exception as e:
        logger.error("Failed to load Snowflake configuration")
        logger.exception("Failed to load Snowflake tables: %s", e)
        return None

# # get snowflake connection
# def get_snowflake_connection_using_oauth():
#     SNOWFLAKE_CONNECTION_PARAMS = get_snowflake_config_connection_params()
#     if not SNOWFLAKE_CONNECTION_PARAMS:
#         logger.error("Snowflake connection parameters are missing; cannot create connection")
#         return None
#     try:
#         snowflake_conn = sfconnector.connect(
#         account = SNOWFLAKE_CONNECTION_PARAMS['account'],
#         host = SNOWFLAKE_CONNECTION_PARAMS['host'],
#         user = SNOWFLAKE_CONNECTION_PARAMS['user'],
#         authenticator = SNOWFLAKE_CONNECTION_PARAMS['authenticator'],
#         paramstyle = SNOWFLAKE_CONNECTION_PARAMS['paramstyle']
#         )
#         logger.info("Snowflake connection established successfully")
#         return snowflake_conn
#     except Exception as e:
#         logger.error("Failed to establish Snowflake connection")
#         logger.exception("Snowflake connection error: %s", e)
#         return None
    

# get db cursor
def get_db_cursor(sfconn):
    if sfconn is None:
        logger.error("Snowflake connection is None; cannot get DB cursor")
        return None
    try:
        db_cursor_eb = sfconn.cursor()
        db_cursor_eb.execute("""USE ROLE GBI_MARKETING_BAP_DB_CEP_ITS_BIZ_APP_MAIN_ROLE;""")
        logger.info("Snowflake DB cursor obtained successfully")
        return db_cursor_eb
    except Exception as e:
        logger.error("Failed to obtain Snowflake DB cursor")
        logger.exception("Snowflake DB cursor error: %s", e)
        return None

# delete all data from snowflake table
def delete_all_data_from_snowflake_table(sfconn, table_name):
    db_cursor_eb = get_db_cursor(sfconn)
    delete_query = f"DELETE FROM {table_name}"
    db_cursor_eb.execute(delete_query)
    print(f"All data deleted from table {table_name}.")


    

# def construct_snowflake_insert_query_and_execute(dbcursor, table_name, specified_df):
#     if specified_df is None:
#         return
#     # compute timestamp once
#     run_dt_val = common_functions.get_sf_system_timestamp_pst()

#     # avoid modifying caller's DataFrame when possible; add/overwrite RUN_DT_PST
#     specified_df = specified_df.copy()
#     specified_df['RUN_DT_PST'] = run_dt_val

#     # prepare column list and placeholders (use unquoted uppercase identifiers)
#     cols = specified_df.columns.tolist()
#     col_list = ','.join([c.upper() for c in cols])
#     #placeholders = ','.join(['?'] * len(cols))
#     placeholders = ','.join(['%s'] * len(cols))

#     # cast to object once and produce rows
#     rows = specified_df.astype(object).values.tolist()

#     # delete existing data then bulk insert if any rows
#     dbcursor.execute(f"DELETE FROM {table_name}")
#     if rows:
#         logger.info(f"Inserting {len(rows)} rows into table {table_name}.")
#         sql = f"INSERT INTO {table_name} ({col_list}) VALUES ({placeholders})"
#         print(f"Executing SQL: {sql} ")
#         for row in rows:
#             debug_sql = f"INSERT INTO {table_name} ({col_list}) VALUES " + \
#                     "(" + ",".join([repr(v) for v in row]) + ")"
#             print(debug_sql)



#         dbcursor.executemany(sql, rows)
#         if dbcursor.rowcount is not None:
#             logger.info(f"Inserted {dbcursor.rowcount} rows into table {table_name}.")
#         else:
#             logger.warning(f"Row count after insert into table {table_name} is unknown.")
#     else:
#         logger.info(f"No rows to insert into table {table_name}.")
  


def construct_snowflake_insert_query_and_execute(dbcursor, table_name, specified_df):
    if specified_df is None:
        return

    run_dt_val = common_functions.get_sf_system_timestamp_pst()

    specified_df = specified_df.copy()
    specified_df['RUN_DT_PST'] = run_dt_val

    

    cols = specified_df.columns.tolist()
    col_list = ','.join([c.upper() for c in cols])
    placeholders = ','.join(['%s'] * len(cols))

    rows = specified_df.astype(object).values.tolist()

    # STEP 1: replace ALL None-like values with proper None
    specified_df = specified_df.replace({"None": None})  # string "None" → None
    specified_df = specified_df.where(pd.notna(specified_df), None)  # NaN → None
    specified_df = specified_df.where(pd.notna(specified_df), None).replace({np.nan: None})  # any remaining np.nan → None

    def normalize_nulls(df):
        return df.where(pd.notna(df), None)

    specified_df = normalize_nulls(specified_df)

    dbcursor.execute(f"DELETE FROM {table_name}")

    if rows:
        logger.info(f"Inserting {len(rows)} rows into table {table_name}.")
        sql = f"INSERT INTO {table_name} ({col_list}) VALUES ({placeholders})"
        # Uncomment this section of the code if you want to print the insert statements.
        # Comment them out after testing because this will take a lot of time in printing
        # each of the statement.
        # print(f"Executing SQL: {sql}")

        # for row in rows:
        #     debug_sql = f"INSERT INTO {table_name} ({col_list}) VALUES " + \
        #                 "(" + ",".join([repr(v) for v in row]) + ")"
        #     print(debug_sql)

        dbcursor.executemany(sql, rows)

        if dbcursor.rowcount is not None:
            logger.info(f"Inserted {dbcursor.rowcount} rows into table {table_name}.")
        else:
            logger.warning(f"Row count after insert into table {table_name} is unknown.")
    else:
        logger.info(f"No rows to insert into table {table_name}.")




def snowflake_insert_data_into_table(table_data_frame, snow_flake_table_name):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    # insert into campaigns table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_table_name, table_data_frame)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()



# Insert to snowflake functions
def snowflake_insert_campaigns(campaigns_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    # insert into campaigns table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_details'], campaigns_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaigns_capacity(scores_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    # insert into campaigns capacity scores monthly table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_capacity'], scores_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()

def snowflake_insert_variants_capacity(variants_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    # insert into campaigns and variants monthly capacity table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_variants_capacity'], variants_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()

def snowflake_insert_monthly_capacity(combined_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:    
        logger.error("Snowflake DB cursor could not be established")
        return
    # insert into campaigns and variants monthly capacity table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_monthly_capacity'], combined_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_dris(campaign_dris_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:    
        logger.error("Snowflake DB cursor could not be established")
        return
    # insert into campaigns dris table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_dris'], campaign_dris_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_project_dris(project_dris_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:    
        logger.error("Snowflake DB cursor could not be established")
        return
    # insert into project dris table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_project_dris'], project_dris_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close() 


def snowflake_insert_projects(project_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:    
        logger.error("Snowflake DB cursor could not be established")
        return
    # insert into project dris table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_projects'], project_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close() 


def snowflake_insert_project_documents(project_documents_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:    
        logger.error("Snowflake DB cursor could not be established")
        return
    # insert into project documents table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_project_documents'], project_documents_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close() 

def snowflake_insert_forecast(forecast_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:    
        logger.error("Snowflake DB cursor could not be established")
        return
    # insert into forecast table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_forecast'], forecast_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close() 


def snowflake_insert_wbs(wbs_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:    
        logger.error("Snowflake DB cursor could not be established")
        return
    # insert into wbs table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_wbs'], wbs_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close() 


def snowflake_insert_available_capacity(available_capacity_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:    
        logger.error("Snowflake DB cursor could not be established")
        return
    # insert into available capacity table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_available_capacity'], available_capacity_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close() 


def snowflake_insert_dri_roles(dri_roles_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:    
        logger.error("Snowflake DB cursor could not be established")
        return
    # insert into dri roles table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_dri_roles'], dri_roles_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_linked_documents(campaign_linked_documents_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:    
        logger.error("Snowflake DB cursor could not be established")
        return
    # insert into campaign linked documents table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_linked_documents'], campaign_linked_documents_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_journey_links(campaign_journey_links_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:    
        logger.error("Snowflake DB cursor could not be established")
        return
    # insert into campaign journey links table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_journey_links'], campaign_journey_links_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()



def snowflake_insert_teams(teams_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:    
        logger.error("Snowflake DB cursor could not be established")
        return
    # insert into campaign journey links table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_teams'], teams_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()

def snowflake_insert_teams_directs(teams_directs_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:    
        logger.error("Snowflake DB cursor could not be established")
        return
    # insert into campaign journey links table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_teams_directs'], teams_directs_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()



def snowflake_insert_work_allocations(work_allocations_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:    
        logger.error("Snowflake DB cursor could not be established")
        return
    # insert into campaign journey links table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_work_allocations'], work_allocations_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_common_categories(common_caetgories_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:    
        logger.error("Snowflake DB cursor could not be established")
        return
    # insert into campaign journey links table
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_common_categories'], common_caetgories_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


# New set of Functions to insert into campaign analytics tables.


# ──────────────────────────────────────────────
# BASE
# ──────────────────────────────────────────────

def snowflake_insert_campaign_analytics_base(campaign_analytics_base_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_base'], campaign_analytics_base_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


# ──────────────────────────────────────────────
# MEASUREMENT INTENT
# ──────────────────────────────────────────────

def snowflake_insert_campaign_analytics_measurement_intent(campaign_analytics_measurement_intent_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_measurement_intent'], campaign_analytics_measurement_intent_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_measurement_intent_branches(campaign_analytics_measurement_intent_branches_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_measurement_intent_branches'], campaign_analytics_measurement_intent_branches_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_measurement_intent_kpis(campaign_analytics_measurement_intent_kpis_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_measurement_intent_kpis'], campaign_analytics_measurement_intent_kpis_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_measurement_intent_segments(campaign_analytics_measurement_intent_segments_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_measurement_intent_segments'], campaign_analytics_measurement_intent_segments_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_measurement_intent_variants(campaign_analytics_measurement_intent_variants_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_measurement_intent_variants'], campaign_analytics_measurement_intent_variants_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_measurement_intent_supporting_documents(campaign_analytics_measurement_intent_supporting_documents_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_measurement_intent_supporting_documents'], campaign_analytics_measurement_intent_supporting_documents_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


# ──────────────────────────────────────────────
# FORECAST
# ──────────────────────────────────────────────

def snowflake_insert_campaign_analytics_forecast_kpis(campaign_analytics_forecast_kpis_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_forecast_kpis'], campaign_analytics_forecast_kpis_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_forecast_branches(campaign_analytics_forecast_branches_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_forecast_branches'], campaign_analytics_forecast_branches_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_forecast_branch_kpis(campaign_analytics_forecast_branch_kpis_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_forecast_branch_kpis'], campaign_analytics_forecast_branch_kpis_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_forecast_segments(campaign_analytics_forecast_segments_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_forecast_segments'], campaign_analytics_forecast_segments_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_forecast_segment_kpis(campaign_analytics_forecast_segment_kpis_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_forecast_segment_kpis'], campaign_analytics_forecast_segment_kpis_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_forecast_variants(campaign_analytics_forecast_variants_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_forecast_variants'], campaign_analytics_forecast_variants_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_forecast_variant_kpis(campaign_analytics_forecast_variant_kpis_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_forecast_variant_kpis'], campaign_analytics_forecast_variant_kpis_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


# ──────────────────────────────────────────────
# RESULTS
# ──────────────────────────────────────────────

def snowflake_insert_campaign_analytics_results_kpis(campaign_analytics_results_kpis_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_results_kpis'], campaign_analytics_results_kpis_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_results_branches(campaign_analytics_results_branches_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_results_branches'], campaign_analytics_results_branches_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_results_branch_kpis(campaign_analytics_results_branch_kpis_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_results_branch_kpis'], campaign_analytics_results_branch_kpis_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_results_segments(campaign_analytics_results_segments_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_results_segments'], campaign_analytics_results_segments_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_results_segment_kpis(campaign_analytics_results_segment_kpis_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_results_segment_kpis'], campaign_analytics_results_segment_kpis_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_results_variants(campaign_analytics_results_variants_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_results_variants'], campaign_analytics_results_variants_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()


def snowflake_insert_campaign_analytics_results_variant_kpis(campaign_analytics_results_variant_kpis_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_jupiter_campaign_analytics_results_variant_kpis'], campaign_analytics_results_variant_kpis_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()



def snowflake_insert_pmo_capacity_by_user(pmo_capacity_df):
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    construct_snowflake_insert_query_and_execute(ret_db_cursor_eb, snow_flake_tables['pmo_monthly_capacity_by_user'], pmo_capacity_df)
    ret_db_cursor_eb.close()
    snow_flake_conn.close()

def construct_snowflake_append_insert_and_execute(dbcursor, table_name, specified_df):
    import datetime as _dt

    if specified_df is None or specified_df.empty:
        logger.info(f"No rows to insert into table {table_name}.")
        return

    df = specified_df.copy()
    df = df.where(pd.notna(df), None).replace({np.nan: None, "None": None})

    def _normalize_datetime(v):
        if v is None:
            return None
        if isinstance(v, pd.Timestamp):
            v = v.to_pydatetime()
        if isinstance(v, _dt.datetime) and v.tzinfo is not None:
            v = v.replace(tzinfo=None)
        return v

    cols = df.columns.tolist()
    col_list = ','.join([c.upper() for c in cols])
    placeholders = ','.join(['%s'] * len(cols))

    rows = df.astype(object).values.tolist()
    rows = [[_normalize_datetime(v) for v in row] for row in rows]  # NEW

    sql = f"INSERT INTO {table_name} ({col_list}) VALUES ({placeholders})"
    logger.info(f"Appending {len(rows)} row(s) into table {table_name}.")
    dbcursor.executemany(sql, rows)

    if dbcursor.rowcount is not None:
        logger.info(f"Inserted {dbcursor.rowcount} row(s) into table {table_name}.")
    else:
        logger.warning(f"Row count after insert into table {table_name} is unknown.")


def snowflake_insert_validation_log(validation_log_df):
    """
    Appends validation/audit rows to JUPITER_API_VALIDATION_LOG.
    Never deletes prior rows (unlike the other snowflake_insert_* functions).
    """
    snow_flake_conn = get_snowflake_connection_using_oauth()
    if snow_flake_conn is None:
        logger.error("Snowflake connection could not be established")
        return
    snow_flake_tables = get_snowflake_config_connection_tables()
    if snow_flake_tables is None:
        logger.error("Snowflake tables configuration could not be retrieved")
        return
    ret_db_cursor_eb = get_db_cursor(snow_flake_conn)
    if ret_db_cursor_eb is None:
        logger.error("Snowflake DB cursor could not be established")
        return
    try:
        construct_snowflake_append_insert_and_execute(
            ret_db_cursor_eb,
            snow_flake_tables['pmo_jupiter_api_validation_log'],
            validation_log_df
        )
    except Exception as e:
        logger.error("Failed to insert validation log rows into Snowflake")
        logger.exception("Validation log insert error: %s", e)
    finally:
        ret_db_cursor_eb.close()
        snow_flake_conn.close()