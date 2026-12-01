# pipeline_config.py
"""
Central config mapping each Jupiter API endpoint (as defined in
apiconnect.JupiterURLBuild.endpoint_urls) to its Snowflake target table
and load strategy. Used by pipeline_validator.py to drive
CONNECTIVITY -> EXTRACT -> LOAD -> VALIDATION for every endpoint.

LOAD_TYPE:
    INCREMENTAL -> append/merge new rows into target table
    FULL        -> full refresh (overwrite=True on write_pandas)

Adjust TARGET_TABLE / LOAD_TYPE per endpoint as needed for your actual
Snowflake schema and refresh cadence.
"""

SF_DB = "GBI_MARKETING_BAP_DB"
SF_SCHEMA = "CEP_ITS_BIZ_APP"

def _tbl(name: str) -> str:
    return f"{SF_DB}.{SF_SCHEMA}.{name}"


# endpoint_name -> (target_table, load_type, page_size)
ENDPOINT_CONFIG = {
    "campaigns": {
        "target_table": _tbl("CAMPAIGNS"),
        "load_type": "FULL",
        "page_size": 500,
    },
    "projects": {
        "target_table": _tbl("PROJECTS"),
        "load_type": "FULL",
        "page_size": 500,
    },
    "events": {
        "target_table": _tbl("EVENTS"),
        "load_type": "FULL",
        "page_size": 500,
    },
    "change_requests": {
        "target_table": _tbl("CAMPAIGN_CHANGE_REQUESTS"),
        "load_type": "FULL",
        "page_size": 500,
    },
    "campaign_variants": {
        "target_table": _tbl("CAMPAIGN_VARIANTS"),
        "load_type": "FULL",
        "page_size": 500,
    },
    "campaign_analytics": {
        "target_table": _tbl("CAMPAIGN_ANALYTICS"),
        "load_type": "FULL",
        "page_size": 500,
    },
    "campaign_dris": {
        "target_table": _tbl("CAMPAIGN_DRIS"),
        "load_type": "FULL",
        "page_size": 500,
    },
    "project_dris": {
        "target_table": _tbl("PROJECT_DRIS"),
        "load_type": "FULL",
        "page_size": 500,
    },
    "tasks": {
        "target_table": _tbl("TASKS"),
        "load_type": "FULL",
        "page_size": 500,
    },
    "available_capacities": {
        "target_table": _tbl("AVAILABLE_CAPACITIES"),
        "load_type": "FULL",
        "page_size": 500,
    },
    "dri_roles": {
        "target_table": _tbl("DRI_ROLES"),
        "load_type": "FULL",
        "page_size": 500,
    },
    "intake_histories": {
        "target_table": _tbl("INTAKE_HISTORIES"),
        "load_type": "FULL",
        "page_size": 500,
    },
    "teams": {
        "target_table": _tbl("TEAMS"),
        "load_type": "FULL",
        "page_size": 500,
    },
    "work_allocations": {
        "target_table": _tbl("WORK_ALLOCATIONS"),
        "load_type": "INCREMENTAL",
        "page_size": 500,
    },
    "categories": {
        "target_table": _tbl("CATEGORIES"),
        "load_type": "FULL",
        "page_size": 500,
    },
}


def get_endpoint_config(endpoint_name: str) -> dict:
    if endpoint_name not in ENDPOINT_CONFIG:
        raise ValueError(f"No pipeline config found for endpoint: {endpoint_name}")
    return ENDPOINT_CONFIG[endpoint_name]