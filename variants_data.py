
import transforms.processing as processing
import parsers.variants_parser as variants_parser
import loaders.snowflake_load as snowflake_loader
from utils import common_functions
import pandas as pd

"""
Steps:
This script fetches all campaigns from the Jupiter Campaigns API data  and cleans the data.
"""

def fetch_campaign_variants_data():
    """
    Fetches all campaigns from the Jupiter Campaigns Variants API.
    Args:
       N/A
    Returns:
        list: JSON which contains list of campaigns variants data.
    """
    # get all campaigns
    campaigns_variants_json_data = processing.fetch_all_pages('campaign_variants',page_input = 1, size_input = 200)
    print(f"campaigns_variants_json_data: {campaigns_variants_json_data}")
    return campaigns_variants_json_data


def create_campaigns_variants_dataframe1(campaigns_variants_json_data, campaigns_df):
    """
    Creates a DataFrame from the JSON data of campaigns variants.
    Args:
         campaigns_variants_json_data (list): JSON data containing campaigns variants.
    Returns:
        list: DataFrame containing cleaned campaigns variants data.
    """

    campaigns_variants_df = variants_parser.clean_all_variants(campaigns_variants_json_data)

    # Convert campaigns_variants_df['campaign_id'] to int64
    campaigns_variants_df['campaign_id'] = pd.to_numeric(campaigns_variants_df['campaign_id'], errors='coerce').astype('Int64')

# Convert campaigns_df['id'] to int64
    campaigns_df['id'] = pd.to_numeric(campaigns_df['id'], errors='coerce').astype('Int64')

    # print(campaigns_variants_df['campaign_id'].dtype)
    # print(campaigns_df['id'].dtype)
    campaigns_variants_df = campaigns_variants_df.merge(
    campaigns_df[['id', 'obfuscated_id']],
    left_on='campaign_id',
    right_on='id',
    how='left'
).drop(columns=['id'])
    # print(f"campaigns_variants_df after merge: {campaigns_variants_df.values}")
    drop_cols = ['id']  # drop the duplicate 'id' column from campaigns_df after merge
    campaigns_variants_df = common_functions.drop_columns(campaigns_variants_df, drop_cols)
 
    campaigns_df = campaigns_df.rename(columns={'obfuscated_id': 'campaign_obfuscated_id'})
    campaigns_variants_df = campaigns_variants_df.rename(columns={'obfuscated_id_x': 'obfuscated_id', 'obfuscated_id_y': 'campaign_obfuscated_id'})
    return campaigns_variants_df
    


import pandas as pd

def create_campaigns_variants_dataframe(campaigns_variants_json_data, campaigns_df):
    """
    Creates a DataFrame from the JSON data of campaign variants, 
    merging with campaigns_df to get the obfuscated campaign ID.

    Args:
        campaigns_variants_json_data (list): JSON data containing campaign variants.
        campaigns_df (DataFrame): DataFrame containing campaign info with 'id' and 'obfuscated_id'.

    Returns:
        DataFrame: Campaign variants DataFrame with 'campaign_obfuscated_id'.
    """

    # Step 1: Parse and clean variants JSON
    campaigns_variants_df = variants_parser.clean_all_variants(campaigns_variants_json_data)

    # Step 2: Ensure campaign_id and id columns are numeric and matching
    campaigns_variants_df['campaign_id'] = pd.to_numeric(
        campaigns_variants_df['campaign_id'], errors='coerce'
    ).astype('Int64')
    campaigns_df['id'] = pd.to_numeric(campaigns_df['id'], errors='coerce').astype('Int64')

    # Optional: remove duplicates if any
    campaigns_df = campaigns_df.drop_duplicates(subset=['id'])

    # Step 3: Merge to get obfuscated campaign ID
    campaigns_variants_df = campaigns_variants_df.merge(
        campaigns_df[['id', 'obfuscated_id']],
        left_on='campaign_id',
        right_on='id',
        how='left'
    )

    # Step 4: Rename the merged column to a clear name
    campaigns_variants_df = campaigns_variants_df.rename(
        columns={'obfuscated_id': 'campaign_obfuscated_id'}
    )

    # Step 5: Drop duplicate 'id' column from campaigns_df
    if 'id' in campaigns_variants_df.columns:
        campaigns_variants_df = campaigns_variants_df.drop(columns=['id'])

    # for col in campaigns_variants_df.columns:
    #     print("Column:", col)
    #     print(campaigns_variants_df[col].values)
    #     print()

    campaigns_variants_df = campaigns_variants_df.rename(columns={'obfuscated_id_x': 'obfuscated_id', 'obfuscated_id_y': 'campaign_obfuscated_id'})

    # for col in campaigns_variants_df.columns:
    #     print("Column:", col)
    #     print(campaigns_variants_df[col].values)
    #     print()

    campaigns_variants_df['campaign_obfuscated_id'] = campaigns_variants_df[
    'campaign_obfuscated_id'
].astype(object).where(pd.notna(campaigns_variants_df['campaign_obfuscated_id']), None)
    return campaigns_variants_df









# def run_variants_main():
#     """
#     Main function to fetch, process, and store variants data and scored
#     Args:
#          None
#     Returns:
#         None
#     """
#     # # # get all campaigns
#     # campaigns_variants_json_data = fetch_campaign_variants_data()
#     # campaigns_variants_df = create_campaigns_variants_dataframe(campaigns_variants_json_data)
#     # print(f"Campaigns Variants DF: {campaigns_variants_df}")

#     variants_data = fetch_campaign_variants_data()
#     if len(variants_data) == 0:
#         print("No campaign variants data fetched.")
#         return

#     campaign_variants_data = create_campaigns_variants_dataframe(variants_data)    

#     snowflake_loader.snowflake_insert_variants(campaign_variants_data)
