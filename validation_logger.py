"""
Validation / audit logging for the Jupiter API pipeline.
Writes one row per CONNECT / FETCH / LOAD event to
GBI_MARKETING_BAP_DB.CEP_ITS_BIZ_APP.JUPITER_API_VALIDATION_LOG.
"""

import math
import uuid
import traceback
from datetime import datetime, timezone

import pandas as pd

import loaders.snowflake_load as snowflake_loader
from utils.logger import get_logger

logger = get_logger(__name__)

PIPELINE_NAME = "JUPITER_CAMPAIGN_PIPELINE"
RECORDS_PER_PAGE = 500

# One RUN_ID per process execution — groups every endpoint's rows for a single run
RUN_ID = str(uuid.uuid4())


def _now():
    return datetime.now(timezone.utc)


def _base_row(endpoint_name, stage, status, start_time, end_time=None):
    end_time = end_time or _now()
    return {
        "RUN_ID": RUN_ID,
        "PIPELINE_NAME": PIPELINE_NAME,
        "ENDPOINT_NAME": endpoint_name,
        "STAGE": stage,
        "STATUS": status,
        "EXPECTED_RECORDS": None,
        "RECORDS_READ": None,
        "RECORDS_PER_PAGE": RECORDS_PER_PAGE,
        "TOTAL_PAGES": None,
        "ITERATIONS_NEEDED": None,
        "COMPUTED_SIZE_INPUT": None,
        "RECORDS_LOADED": None,
        "RECORDS_FAILED": None,
        "TARGET_TABLE": None,
        "LOAD_TYPE": None,
        "HTTP_STATUS_CODE": None,
        "RETRY_COUNT": 0,
        "ERROR_TYPE": None,
        "ERROR_MESSAGE": None,
        "START_TIME": start_time,
        "END_TIME": end_time,
        "DURATION_SECONDS": (end_time - start_time).total_seconds(),
    }


def _write_log_row(row: dict):
    try:
        df = pd.DataFrame([row])
        snowflake_loader.snowflake_insert_validation_log(df)
    except Exception as e:
        # A logging failure must never break the pipeline itself
        logger.error(f"Failed to write validation log row to Snowflake: {e}")
        logger.error(traceback.format_exc())


# ---------------------------------------------------------------------------
# CONNECT stage — did we successfully reach the endpoint at all
# ---------------------------------------------------------------------------

def log_connect_success(endpoint_name, start_time, http_status_code=200):
    row = _base_row(endpoint_name, "CONNECT", "SUCCESS", start_time)
    row["HTTP_STATUS_CODE"] = http_status_code
    logger.info(f"[VALIDATION] {endpoint_name}: CONNECT SUCCESS ({http_status_code})")
    _write_log_row(row)


def log_connect_error(endpoint_name, error, start_time, http_status_code=None, retry_count=0):
    row = _base_row(endpoint_name, "CONNECT", "ERROR", start_time)
    row["HTTP_STATUS_CODE"] = http_status_code or getattr(error, "status_code", None)
    row["RETRY_COUNT"] = retry_count
    row["ERROR_TYPE"] = type(error).__name__
    row["ERROR_MESSAGE"] = str(error)[:4000]
    logger.error(f"[VALIDATION] {endpoint_name}: CONNECT ERROR - {error}")
    _write_log_row(row)


# ---------------------------------------------------------------------------
# FETCH stage — pagination math (pages / records / iterations at 500/call)
# ---------------------------------------------------------------------------

def log_fetch_success(endpoint_name, expected_records, fetched_records,
                       computed_size_input, start_time, end_time=None):
    end_time = end_time or _now()
    total_pages = math.ceil(fetched_records / RECORDS_PER_PAGE) if fetched_records else 0

    row = _base_row(endpoint_name, "FETCH", "SUCCESS", start_time, end_time)
    row["EXPECTED_RECORDS"] = expected_records
    row["RECORDS_READ"] = fetched_records
    row["TOTAL_PAGES"] = total_pages
    row["ITERATIONS_NEEDED"] = total_pages
    row["COMPUTED_SIZE_INPUT"] = computed_size_input

    if expected_records and fetched_records != expected_records:
        row["STATUS"] = "WARNING"
        row["ERROR_MESSAGE"] = f"Expected {expected_records} but fetched {fetched_records}"

    logger.info(
        f"[VALIDATION] {endpoint_name}: FETCH {row['STATUS']} - expected={expected_records}, "
        f"fetched={fetched_records}, pages={total_pages}, iterations={total_pages}"
    )
    _write_log_row(row)


def log_fetch_error(endpoint_name, error, start_time, http_status_code=None, retry_count=0):
    row = _base_row(endpoint_name, "FETCH", "ERROR", start_time)
    row["HTTP_STATUS_CODE"] = http_status_code or getattr(error, "status_code", None)
    row["RETRY_COUNT"] = retry_count
    row["ERROR_TYPE"] = type(error).__name__
    row["ERROR_MESSAGE"] = str(error)[:4000]
    logger.error(f"[VALIDATION] {endpoint_name}: FETCH ERROR - {error}")
    _write_log_row(row)


# ---------------------------------------------------------------------------
# LOAD stage — Snowflake insert outcome
# ---------------------------------------------------------------------------

def log_load_success(endpoint_name, target_table, records_loaded, load_type,
                      start_time, records_failed=0, end_time=None):
    row = _base_row(
        endpoint_name, "LOAD", "SUCCESS" if records_failed == 0 else "WARNING",
        start_time, end_time
    )
    row["TARGET_TABLE"] = target_table
    row["LOAD_TYPE"] = load_type
    row["RECORDS_LOADED"] = records_loaded
    row["RECORDS_FAILED"] = records_failed
    logger.info(f"[VALIDATION] {endpoint_name}: LOAD SUCCESS -> {target_table} ({records_loaded} rows)")
    _write_log_row(row)


def log_load_error(endpoint_name, target_table, error, start_time, load_type=None):
    row = _base_row(endpoint_name, "LOAD", "ERROR", start_time)
    row["TARGET_TABLE"] = target_table
    row["LOAD_TYPE"] = load_type
    row["ERROR_TYPE"] = type(error).__name__
    row["ERROR_MESSAGE"] = str(error)[:4000]
    logger.error(f"[VALIDATION] {endpoint_name}: LOAD ERROR -> {target_table} - {error}")
    _write_log_row(row)


# ---------------------------------------------------------------------------
# Convenience wrapper so main.py doesn't need try/except around every
# snowflake_loader.snowflake_insert_* call.
# ---------------------------------------------------------------------------

def log_and_load(endpoint_name, target_table, load_type, insert_func, df):
    """
    Wraps a snowflake_loader.snowflake_insert_* call with LOAD-stage validation logging.

    Usage:
        validation_logger.log_and_load(
            "campaigns", "PMO_JUPITER_CAMPAIGN_DETAILS", "INSERT",
            snowflake_loader.snowflake_insert_campaigns, combined_campaigns_dataframe
        )
    """
    load_start = _now()
    try:
        insert_func(df)
        records_loaded = len(df) if df is not None else 0
        log_load_success(endpoint_name, target_table, records_loaded, load_type, load_start)
    except Exception as e:
        log_load_error(endpoint_name, target_table, e, load_start, load_type)
        raise