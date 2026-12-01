
import transforms.processing as processing
import parsers.projects_parser as projects_parser
import loaders.snowflake_load as snowflake_loader
import pandas as pd

"""
Steps:
This script has a function that will handle dris for both campaign dris and project dris. The function will take in the JSON data for dris, process it and return a dataframe which can then be loaded to snowflake. The function will be called separately for campaign dris and project dris data.
"""

def create_projects_dataframe(projects_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    projects_df, dris_df, documents_df = projects_parser.parse_projects(projects_json_data)
    return projects_df, dris_df, documents_df
    
