
import transforms.processing as processing
import parsers.work_allocations_parser as work_allocation_parser
import loaders.snowflake_load as snowflake_loader
import pandas as pd


import re

def clean_name(name):
    """Strip a trailing ' (V)' or ' (C)' suffix from a name (case-insensitive).
    'Lina Hovanessian (V)' -> 'Lina Hovanessian'
    'Afa Gadimova (C)'     -> 'Afa Gadimova'
    Returns the value unchanged if it's None or not a string.
    """
    if not isinstance(name, str):
        return name
    return re.sub(r"\s*\([VC]\)\s*$", "", name, flags=re.IGNORECASE).strip()



def create_work_allocations_dataframe(work_allocations_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """

    NAME_COLUMNS = ["name", "manager_name", "owner_name"]

    work_allocations_parser_df = work_allocation_parser.parse_work_allocations(work_allocations_json_data)
    def clean_configured_columns(df):
        if df is None or df.empty:
            return df
        for col in NAME_COLUMNS:
            if col in df.columns:           # only clean columns that exist
                df[col] = df[col].apply(clean_name)
        return df

    work_allocations_parser_df   = clean_configured_columns(work_allocations_parser_df)
    return work_allocations_parser_df

