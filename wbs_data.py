
from parsers import wbs_parser
import transforms.processing as processing
import parsers.capacity_parser as capacity_parser
import loaders.snowflake_load as snowflake_loader
import pandas as pd

"""
Steps:
This script has a function that will handle capacity data. The function will take in the JSON data for wbs, process it and return a dataframe which can then be loaded to snowflake.
"""






def create_wbs_dataframe(wbs_json_data):
    """
    Creates a DataFrame from the JSON data of available  wbs.
    Args:
         wbs_json_data (list): JSON data containing wbs.
    Returns:
        list: DataFrame containing cleaned wbs data.
    """
    wbs_df = wbs_parser.parse_wbs(wbs_json_data)
    # print(f"wbs_df: {wbs_df.values}")
    
    wbs_df = wbs_df.where(pd.notnull(wbs_df), None)
    for col in wbs_df.select_dtypes(include=['datetime64', 'datetimetz']).columns:
        wbs_df[col] = wbs_df[col].astype(str)
    wbs_df = wbs_df.rename(columns={'taskable_id': 'task_id','name': 'task_name', 'description': 'task_description', 'due_date': 'task_due_date', 'taskable_type': 'type'})
    wbs_df["type"] = wbs_df["type"].str.extract(r'([^\\]+)$')
    return wbs_df
    

