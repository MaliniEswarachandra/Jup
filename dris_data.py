
import transforms.processing as processing
import parsers.dris_parser as dris_parser
import loaders.snowflake_load as snowflake_loader
import pandas as pd

"""
Steps:
This script has a function that will handle dris for both campaign dris and project dris. The function will take in the JSON data for dris, process it and return a dataframe which can then be loaded to snowflake. The function will be called separately for campaign dris and project dris data.
"""

def create_campaign_dris_dataframe(dris_json_data):
    """
    Creates a DataFrame from the JSON data of dris.
    Args:
         dris_json_data (list): JSON data containing dris.
    Returns:
        list: DataFrame containing cleaned campaigns dris data.
    """
    dris_df = dris_parser.parse_campaign_dris(dris_json_data)
    #print(f"dris_df: {dris_df.values}")
    dris_df = dris_df.where(pd.notnull(dris_df), None)
    return dris_df
    


def create_project_dris_dataframe(dris_json_data):
    """
    Creates a DataFrame from the JSON data of dris.
    Args:
         dris_json_data (list): JSON data containing dris.
    Returns:
        list: DataFrame containing cleaned projects dris data.
    """
    dris_df = dris_parser.parse_project_dris(dris_json_data)
    #print(f"dris_df: {dris_df.values}")
    dris_df = dris_df.where(pd.notnull(dris_df), None)
    return dris_df



def create_dri_roles_dataframe(dri_roles_json_data):
    """
    Creates a DataFrame from the JSON data of dri roles.
    Args:
         dri_roles_json_data (list): JSON data containing dri roles.
    Returns:
        list: DataFrame containing cleaned dri roles data.
    """
    dri_roles_df = dris_parser.parse_dri_roles(dri_roles_json_data)
    #print(f"dri_roles_df: {dri_roles_df.values}")
    dri_roles_df = dri_roles_df.where(pd.notnull(dri_roles_df), None)
    return dri_roles_df




def create_campaign_dri_details_dataframe(campaign_dri_df, dri_roles_df):
    """
    Creates a DataFrame from the JSON data of dri roles.
    Args:
         dri_roles_json_data (list): JSON data containing dri roles.
    Returns:
        list: DataFrame containing cleaned dri roles data.
    """
    campaign_dri_roles_df = dris_parser.combine_and_pivot_campaign_dris(campaign_dri_df,dri_roles_df)
    #print(f"campaign_dris: {campaign_dri_roles_df.values}")
    #campaign_dri_roles_df = dri_roles_df.where(pd.notnull(campaign_dri_roles_df), None)
    return campaign_dri_roles_df