
import transforms.processing as processing
import parsers.teams_parser as teams_parser
import loaders.snowflake_load as snowflake_loader
import pandas as pd

"""
Steps:
This script has a function that will handle dris for both campaign dris and project dris. The function will take in the JSON data for dris, process it and return a dataframe which can then be loaded to snowflake. The function will be called separately for campaign dris and project dris data.
"""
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

def create_teams_dataframe(teams_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """

    NAME_COLUMNS = ["name", "manager_name", "owner_name"]
    teams_df, directs_df = teams_parser.parse_teams(teams_json_data)
    def clean_configured_columns(df):
        if df is None or df.empty:
            return df
        for col in NAME_COLUMNS:
            if col in df.columns:           # only clean columns that exist
                df[col] = df[col].apply(clean_name)
        return df

    teams_df   = clean_configured_columns(teams_df)
    directs_df = clean_configured_columns(directs_df)

    return teams_df, directs_df
    
