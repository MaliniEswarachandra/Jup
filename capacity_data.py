
from parsers import dris_parser
import transforms.processing as processing
import parsers.capacity_parser as capacity_parser
import loaders.snowflake_load as snowflake_loader
import pandas as pd

"""
Steps:
This script has a function that will handle capacity data. The function will take in the JSON data for capacity, process it and return a dataframe which can then be loaded to snowflake.
"""

def create_available_capacity_dataframe(capacity_json_data):
    """
    Creates a DataFrame from the JSON data of available  capacity.
    Args:
         capacity_json_data (list): JSON data containing capacity.
    Returns:
        list: DataFrame containing cleaned capacity data.
    """
    available_capacity_df = capacity_parser.parse_capacity(capacity_json_data)
    # print(f"available_capacity_df: {available_capacity_df.values}")
    
    available_capacity_df = available_capacity_df.where(pd.notnull(available_capacity_df), None)
    available_capacity_df = available_capacity_df.rename(columns={'month': 'capacity_month','capacity': 'capacity_amount'})
    return available_capacity_df
    