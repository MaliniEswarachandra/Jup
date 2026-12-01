from parsers import projects_parser
import transforms.processing as processing
import parsers.campaigns_parser as campaigns_parser
import pandas as pd
import numpy as np
import utils.common_functions as common_functions
import loaders.snowflake_load as snowflake_loader
import snowflake_config as sf_config
from datetime import date

from utils.logger import get_logger

logger = get_logger(__name__)


"""
Steps:
This script fetches all campaigns from the Jupiter Campaigns API data  and cleans the data.
"""

def fetch_campaigns_data():
    """
    Fetches all campaigns from the Jupiter Campaigns API.
    Args:
       N/A
    Returns:
        list: JSON which contains list of campaigns.
    """
    # get all campaigns
    campaigns_json_data = processing.fetch_all_pages('campaigns',page_input = 1, size_input = 200)
    # print(f"campaigns_json_data: {campaigns_json_data}")
    return campaigns_json_data


def map_types(df):
    mapping = {}
    for col, dtype in df.dtypes.items():
        if pd.api.types.is_integer_dtype(dtype):
            mapping[col] = 'NUMBER'
        elif pd.api.types.is_float_dtype(dtype):
            mapping[col] = 'NUMBER'
        elif pd.api.types.is_bool_dtype(dtype):
            mapping[col] = 'BOOLEAN'
        else:
            mapping[col] = 'STRING'
    return mapping

def create_campaigns_dataframe(campaigns_json_data):
    """
    Creates a DataFrame from the JSON data of campaigns.
    Args:
         campaigns_json_data (list): JSON data containing campaigns.
    Returns:
        DataFrame: DataFrame containing cleaned campaigns data.
    """
    campaigns_df = campaigns_parser.parse_campaigns(campaigns_json_data)
    # drop not required columns instead of removing the parsing logic.
    drop_cols = ['Audience Actual', 'Build Actual', 'UAT Actual', 'Audience UAT Actual', 'Audience Estimated', 'Build Estimated', 'UAT Estimated', 'Audience UAT Estimated','project_manager_dri' ]
    # Usage
    campaigns_df = common_functions.drop_columns(campaigns_df, drop_cols)
    #campaigns_df['lob'] = campaigns_df['lob'].apply(lambda x: x[0] if isinstance(x, (list, tuple, np.ndarray, pd.Series)) else None)
    campaigns_df['lob'] = campaigns_df['lob'].apply(
    lambda x: x[0] if isinstance(x, (list, tuple, np.ndarray, pd.Series)) and len(x) > 0 else None
)
    campaigns_df = processing.clean_dates(campaigns_df,['targeted_date_start', 'targeted_date_end','created_at'])
    campaigns_df['id'] = pd.to_numeric(campaigns_df['id'],errors='coerce').fillna(0).astype(int)
    campaigns_df['mod_id'] = pd.to_numeric(campaigns_df['mod_id'],errors='coerce').fillna(0).astype(int)
    campaigns_df['storefronts_count'] = pd.to_numeric(campaigns_df['storefronts_count'],errors='coerce').fillna(0).astype(int)
    campaigns_df['targeted_date_start'] = campaigns_df['targeted_date_start'].replace({np.nan: None})
    campaigns_df['targeted_date_end'] = campaigns_df['targeted_date_end'].replace({np.nan: None})
    # filter out campaigns with disclosure as 'N/A' and created_at date in future
    campaigns_df['disclosure'] = campaigns_df['disclosure'].astype(str)
    campaigns_df['targeted_date_start'] = pd.to_datetime(campaigns_df['targeted_date_start'], errors='coerce').dt.date
    # remove campaigns with disclosure has a valid value other than 'N/A' and targeted_date_start is not in the future and also bring records when disclosure has a value 'N/A' irrespective of targeted_date_start date
    campaigns_df = campaigns_df[((campaigns_df['disclosure'] != 'N/A') & (campaigns_df['targeted_date_start'] < date.today())) | (campaigns_df['disclosure'] == 'N/A')]
    campaigns_df['targeted_date_start'] = campaigns_df['targeted_date_start'].replace({np.nan: None})
    campaigns_df['targeted_date_end'] = campaigns_df['targeted_date_end'].replace({np.nan: None})
    # Earlier logic which is based out of campaign_types field. But new logic will directly source campaign_type field
    campaigns_df['disclosure'] = campaigns_df['disclosure'].astype(str)
    # campaigns_df['campaign_type'] = np.where(
    # campaigns_df['computed_campaign_types']
    #     .astype(str)
    #     .str.lower()
    #     .str.contains('email', regex=False),
    # 'email',
    # 'mercury'
#)
    campaigns_df['campaign_type'] = campaigns_df['campaign_type'].replace({np.nan: None})
    campaigns_df = campaigns_df.rename(columns={'indicator': 'indicator_type'})


    campaigns_df["indicator_type"] = campaigns_df["indicator_type"].apply(
        lambda x: ",".join([str(i) for i in x if pd.notna(i)])
        if isinstance(x, list)
        else x
)

    return campaigns_df


def create_campaigns_scores_dataframe(campaigns_json_data):
    """
    Creates a DataFrame from the JSON data of scores for the campaigns.
    Args:
         campaigns_json_data (list): JSON data containing campaigns.
    Returns:
        DataFrame: DataFrame containing flattened scores for campaigns.
    """
    scores_df = campaigns_parser.flatten_scores(campaigns_json_data)
    return scores_df


def run_campaigns_main():
    pass

def get_campaigns_dataframe(campaigns_json_data):
    """
    Main function to fetch, process, and store campaigns data and scored
    Args:
         None
    Returns:
        None
    """
    if not campaigns_json_data:
        logger.warning("No campaigns data in the JSON parameter to be put in dataframes.")
        return None, None
    ''' Get campaigns dataframe and scores details'''
    campaigns_df = create_campaigns_dataframe(campaigns_json_data)
    if campaigns_df is None or campaigns_df.empty:
        logger.warning("No campaigns data in the JSON parameter to be put in dataframes.")
        return None, None

    # flatten campaign scores
    scores_df = create_campaigns_scores_dataframe(campaigns_json_data)
    if scores_df is None or scores_df.empty:
        logger.warning("No scores data found in the campaigns JSON parameter to be put in dataframes.")
        return campaigns_df, None

    campaigns_df = common_functions.normalize_date(
    campaigns_df,
    ['created_at', 'targeted_date_start', 'targeted_date_end']
)

    campaigns_df = campaigns_df.where(pd.notnull(campaigns_df), None)

    campaign_table_columns = ['id','created_at','targeted_date_start', 'targeted_date_end','mod_id','obfuscated_id', 'classification']
    final_campaign_monthly_columns = ['id','created_at','targeted_date_start', 'targeted_date_end','mod_id','obfuscated_id',
                                      'score_month','Audience Actual', 'Build Actual', 'UAT Actual', 'Audience UAT Actual',
                                      'Audience Estimated', 'Build Estimated', 'UAT Estimated', 'Audience UAT Estimated', 'Total Actual']
    # Join campaigns with scores monthly left join. For every campaign we need to have scores even if they are null.
    score_details = campaigns_df[campaign_table_columns].merge(scores_df,how = 'left', left_on = 'id', right_on = 'id')
    score_details['type'] = 'campaign'
    score_details = score_details[final_campaign_monthly_columns]


    var_score_cols = ['Audience Actual','Audience Estimated','Audience UAT Actual','Audience UAT Estimated','Build Actual','Build Estimated','UAT Actual','UAT Estimated', 'Total Actual']
    # normalize score numeric columns
    for each in var_score_cols:
        score_details[each] = score_details[each].fillna(0)

    
    score_details = processing.clean_dates(score_details,['targeted_date_start', 'targeted_date_end','created_at', 'score_month'])
    score_details = score_details.rename(columns={'Audience Actual': 'audience_actual', 'Build Actual': 'build_actual', 'UAT Actual': 'uat_actual', 'Audience UAT Actual': 'audience_uat_actual',
                                                    'Audience Estimated': 'audience_estimated', 'Build Estimated': 'build_estimated', 'UAT Estimated': 'uat_estimated', 'Audience UAT Estimated': 'audience_uat_estimated', 'Total Actual': 'total_actual', 'Total Estimated': 'total_estimated'})
    # print(f"Final Campaign Monthly Scores DF: {score_details}")
    score_details['targeted_date_start'] = score_details['targeted_date_start'].replace({np.nan: None})
    score_details['targeted_date_end'] = score_details['targeted_date_end'].replace({np.nan: None})
    score_details['score_month'] = score_details['score_month'].replace({np.nan: None})
    # for col in campaigns_df.columns:
    #     print("Column:", col)
    #     print(campaigns_df[col].values)
    #     print()
    return campaigns_df, score_details


def combine_campaign_and_campaign_dri_df(campaign_df, campaign_dri_details_df):
    """
    Creates a DataFrame with campaigns data and dri info
    Args:
         campaigns_json_data (list): JSON data containing campaigns.
    Returns:
        list: DataFrame containing campaigns with dri contacts in different _dri fields.
    """
    campaigns_df_with_dri_info = campaigns_parser.combine_campaign_and_campaign_dri_dataframes(campaign_df,campaign_dri_details_df)
    return campaigns_df_with_dri_info


def create_campaign_linked_documents_dataframe(campaigns_json_data):
    """
    Creates a DataFrame from the JSON data of campaigns.
    Args:
         campaigns_json_data (list): JSON data containing campaigns.
    Returns:
        list: DataFrame containing cleaned campaigns data.
    """
    linked_documents_df = campaigns_parser.parse_campaign_linked_documents(campaigns_json_data)
    return linked_documents_df
    


def create_campaign_journey_links_dataframe(campaigns_json_data):
    """
    Creates a DataFrame from the JSON data of campaigns.
    Args:
         campaigns_json_data (list): JSON data containing campaigns.
    Returns:
        list: DataFrame containing cleaned campaigns data.
    """
    journey_links_df = campaigns_parser.parse_campaign_journey_links(campaigns_json_data)
    return journey_links_df
    