
import transforms.processing as processing
import parsers.forecast_parser as forecast_parser
import loaders.snowflake_load as snowflake_loader
import pandas as pd

"""
Steps:
This script has a function that will handle dris for both campaign dris and project dris. The function will take in the JSON data for dris, process it and return a dataframe which can then be loaded to snowflake. The function will be called separately for campaign dris and project dris data.
"""

def create_forecast_dataframe(forecast_json_data, campaigns_df):
    """
    Creates a DataFrame from the JSON data of forecast.
    Args:
         forecast_json_data (list): JSON data containing forecast.
    Returns:
        list: DataFrame containing cleaned campaigns forecast data.
    """
    forecast_df = forecast_parser.parse_forecast(forecast_json_data)
    # print(f"forecast_df: {forecast_df.values}")
    forecast_df = forecast_df.where(pd.notnull(forecast_df), None)


    # Step 3: Merge to get obfuscated campaign ID
    forecast_df = forecast_df.merge(
        campaigns_df[['id', 'obfuscated_id']],
        left_on='campaign_id',
        right_on='id',
        how='left'
    )

    # Step 4: Rename the merged column to a clear name
    forecast_df = forecast_df.rename(
        columns={'obfuscated_id': 'campaign_obfuscated_id'}
    )

    # Step 5: Drop duplicate 'id' column from campaigns_df
    if 'id' in forecast_df.columns:
        forecast_df = forecast_df.drop(columns=['id'])

    # for col in forecast_df.columns:
    #     print("Column:", col)
    #     print(forecast_df[col].values)
    #     print()

    forecast_df = forecast_df.rename(columns={'obfuscated_id_x': 'obfuscated_id', 'obfuscated_id_y': 'campaign_obfuscated_id'})

    # for col in forecast_df.columns:
    #     print("Column:", col)
    #     print(forecast_df[col].values)
    #     print()

    forecast_df['campaign_obfuscated_id'] = forecast_df[
    'campaign_obfuscated_id'
].astype(object).where(pd.notna(forecast_df['campaign_obfuscated_id']), None)
    return forecast_df
    





def create_campaign_analytics_dataframe(campaign_analytics_json_data, campaigns_df):
    """
    Creates a DataFrame from the JSON data of forecast.
    Args:
         campaign_analytics_json_data (list): JSON data containing forecast.
    Returns:
        list: DataFrame containing cleaned campaigns forecast data.
    """
    campaign_analytics_df = forecast_parser.parse_campaign_analytics_base(campaign_analytics_json_data)
    # print(campaign_analytics_df.head(1)) 
    campaign_analytics_df = campaign_analytics_df.where(pd.notnull(campaign_analytics_df), None)


    # Step 3: Merge to get obfuscated campaign ID
    campaign_analytics_df = campaign_analytics_df.merge(
        campaigns_df[['id', 'obfuscated_id']],
        left_on='campaign_id',
        right_on='id',
        how='left'
    )

    # Step 4: Rename the merged column to a clear name
    campaign_analytics_df = campaign_analytics_df.rename(
        columns={'obfuscated_id': 'campaign_obfuscated_id'}
    )

    # Step 5: Drop duplicate 'id' column from campaigns_df
    if 'id' in campaign_analytics_df.columns:
        campaign_analytics_df = campaign_analytics_df.drop(columns=['id'])

    # for col in campaign_analytics_df.columns:
    #     print("Column:", col)
    #     print(campaign_analytics_df[col].values)
    #     print()

    campaign_analytics_df = campaign_analytics_df.rename(columns={'obfuscated_id_x': 'obfuscated_id', 'obfuscated_id_y': 'campaign_obfuscated_id', 'id_x' : 'id'})

    # for col in campaign_analytics_df.columns:
    #     print("Printing campaign Analytics dataframe:", col)
    #     print(campaign_analytics_df[col].values)
    #     print()

    campaign_analytics_df['campaign_obfuscated_id'] = campaign_analytics_df[
    'campaign_obfuscated_id'
].astype(object).where(pd.notna(campaign_analytics_df['campaign_obfuscated_id']), None)
    campaign_analytics_df = campaign_analytics_df.drop(columns=['id_y'])
    return campaign_analytics_df
    



def create_campaign_analytics_measurement_intent_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_measurement_intent_df = forecast_parser.parse_campaign_analytics_measurement_intent(campaign_analytics_json_data)
    return campaign_analytics_measurement_intent_df
    


def create_campaign_analytics_measurement_intent_branches_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_measurement_intent_branches_df = forecast_parser.parse_campaign_analytics_measurement_intent_branches(campaign_analytics_json_data)
    return campaign_analytics_measurement_intent_branches_df


def create_campaign_analytics_measurement_intent_kpis_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_measurement_intent_kpis_df = forecast_parser.parse_campaign_analytics_measurement_intent_kpis(campaign_analytics_json_data)
    return campaign_analytics_measurement_intent_kpis_df


def create_campaign_analytics_measurement_intent_segments_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_measurement_intent_segments_df = forecast_parser.parse_campaign_analytics_measurement_intent_segments(campaign_analytics_json_data)
    return campaign_analytics_measurement_intent_segments_df


def create_campaign_analytics_measurement_intent_variants_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_measurement_intent_variants_df = forecast_parser.parse_campaign_analytics_measurement_intent_variants(campaign_analytics_json_data)
    return campaign_analytics_measurement_intent_variants_df


def create_campaign_analytics_measurement_intent_supporting_documents_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_measurement_intent_supporting_documents_df = forecast_parser.parse_campaign_analytics_measurement_intent_supporting_docs(campaign_analytics_json_data)
    return campaign_analytics_measurement_intent_supporting_documents_df



def create_campaign_analytics_forecast_kpis_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_forecast_kpis_df = forecast_parser.parse_campaign_analytics_forecast_kpis(campaign_analytics_json_data)
    return campaign_analytics_forecast_kpis_df

def create_campaign_analytics_forecast_branches_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_forecast_branches_df = forecast_parser.parse_campaign_analytics_forecast_branches(campaign_analytics_json_data)
    return campaign_analytics_forecast_branches_df


def create_campaign_analytics_forecast_branches_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_forecast_branches_df = forecast_parser.parse_campaign_analytics_forecast_branches(campaign_analytics_json_data)
    return campaign_analytics_forecast_branches_df




def create_campaign_analytics_forecast_branch_kpis_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_forecast_branch_kpis_df = forecast_parser.parse_campaign_analytics_forecast_branch_kpis(campaign_analytics_json_data)
    return campaign_analytics_forecast_branch_kpis_df


def create_campaign_analytics_forecast_segments_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_forecast_segments_df = forecast_parser.parse_campaign_analytics_forecast_segments(campaign_analytics_json_data)
    return campaign_analytics_forecast_segments_df


def create_campaign_analytics_forecast_segment_kpis_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_forecast_segment_kpis_df = forecast_parser.parse_campaign_analytics_forecast_segment_kpis(campaign_analytics_json_data)
    return campaign_analytics_forecast_segment_kpis_df





def create_campaign_analytics_forecast_variants_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_forecast_variants_df = forecast_parser.parse_campaign_analytics_forecast_variants(campaign_analytics_json_data)
    return campaign_analytics_forecast_variants_df



def create_campaign_analytics_forecast_variant_kpis_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_forecast_variant_kpis_df = forecast_parser.parse_campaign_analytics_forecast_variant_kpis(campaign_analytics_json_data)
    return campaign_analytics_forecast_variant_kpis_df





def create_campaign_analytics_results_kpis_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_results_kpis_df = forecast_parser.parse_campaign_analytics_results_kpis(campaign_analytics_json_data)
    return  campaign_analytics_results_kpis_df




def create_campaign_analytics_results_branches_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_forecast_results_branches_df = forecast_parser.parse_campaign_analytics_results_branches(campaign_analytics_json_data)
    return  campaign_analytics_forecast_results_branches_df



def create_campaign_analytics_results_branch_kpis_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_results_branch_kpis_dataframe = forecast_parser.parse_campaign_analytics_results_branch_kpis(campaign_analytics_json_data)
    return  campaign_analytics_results_branch_kpis_dataframe



def create_campaign_analytics_results_branch_kpis_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    create_campaign_analytics_results_branch_kpis_dataframe = forecast_parser.parse_campaign_analytics_results_branch_kpis(campaign_analytics_json_data)
    return  create_campaign_analytics_results_branch_kpis_dataframe


def create_campaign_analytics_results_segments_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_forecast_results_segments_df = forecast_parser.parse_campaign_analytics_results_segments(campaign_analytics_json_data)
    return  campaign_analytics_forecast_results_segments_df



def create_campaign_analytics_results_segment_kpis_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_forecast_results_segment_kpis_df = forecast_parser.parse_campaign_analytics_results_segment_kpis(campaign_analytics_json_data)
    return  campaign_analytics_forecast_results_segment_kpis_df



def create_campaign_analytics_results_variants_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_forecast_results_variants_df = forecast_parser.parse_campaign_analytics_results_variants(campaign_analytics_json_data)
    return  campaign_analytics_forecast_results_variants_df


def create_campaign_analytics_results_variant_kpis_dataframe(campaign_analytics_json_data):
    """
    Creates a DataFrame from the JSON data of projects.
    Args:
         projects_json_data (list): JSON data containing projects.
    Returns:
        list: DataFrame containing cleaned projects data.
    """
    campaign_analytics_forecast_results_variant_kpis_df = forecast_parser.parse_campaign_analytics_results_variant_kpis(campaign_analytics_json_data)
    return  campaign_analytics_forecast_results_variant_kpis_df