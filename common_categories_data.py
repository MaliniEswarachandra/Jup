
import transforms.processing as processing
import parsers.common_categories as common_categories
import loaders.snowflake_load as snowflake_loader
import pandas as pd

"""
Steps:
This script has a function that will handle dris for both campaign dris and project dris. The function will take in the JSON data for dris, process it and return a dataframe which can then be loaded to snowflake. The function will be called separately for campaign dris and project dris data.
"""

def create_common_categories_dataframe(common_categories_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    common_categories_df = common_categories.parse_common_categories(common_categories_json_data)
    return common_categories_df
    