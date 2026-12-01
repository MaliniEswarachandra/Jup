from xml.sax import default_parser_list
import pandas as pd
import numpy as np
import math
import utils.common_functions as common_functions


def parse_capacity(data_json):
    column_list = ['month', 'lob', 'team', 'resource', 'capacity']
    extracted_data = []

    if not data_json:
        return pd.DataFrame(extracted_data)

    for item in data_json:
        # Use None for missing values
        row = {key: item.get(key, None) for key in column_list}
        extracted_data.append(row)

    # Build DataFrame once
    capacity_df = pd.DataFrame(extracted_data)

    # Clean date columns (assuming common_functions.clean_dates handles ISO strings)
    capacity_df = common_functions.clean_dates(capacity_df, ['month'])

    # Convert numeric-like columns
    capacity_df['capacity'] = pd.to_numeric(
        capacity_df.get('capacity'), errors='coerce'
    )

    # Replace NaN with None for DB compatibility
    capacity_df = capacity_df.replace({np.nan: None})

    return capacity_df


def parse_intake_history(data_json):
    column_list = [
        'activity', 'amount', 'comment', 'created_at',
        'from', 'id', 'intake_capacity_id', 'intake', 'request',
        'lob', 'team', 'resource',
        'user_name', 'user_dsid',
        'updated_at'
    ]

    extracted_data = []

    if not data_json:
        return pd.DataFrame(extracted_data)

    for item in data_json:
        row = {}

        # Top-level fields
        row['activity'] = item.get('activity')
        row['amount'] = item.get('amount')
        row['comment'] = item.get('comment')
        row['created_at'] = item.get('created_at')
        row['from'] = item.get('from')
        row['id'] = item.get('id')
        row['intake_capacity_id'] = item.get('intake_capacity_id')
        row['intake'] = item.get('intake')
        row['request'] = item.get('request')
        row['updated_at'] = item.get('updated_at')

        # Nested "to" object
        to_obj = item.get('to') or {}
        row['lob'] = to_obj.get('lob')
        row['team'] = to_obj.get('team')
        row['resource'] = to_obj.get('resource')

        # Nested "user" object
        user_obj = item.get('user') or {}
        row['user_name'] = user_obj.get('Name')
        row['user_dsid'] = user_obj.get('-dsid')

        extracted_data.append(row)

    # Build DataFrame once
    df = pd.DataFrame(extracted_data, columns=column_list)

    # Clean date columns
    df = common_functions.clean_dates(df, ['created_at', 'updated_at'])

    # Convert numeric columns
    df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
    df['id'] = pd.to_numeric(df['id'], errors='coerce')
    df['intake_capacity_id'] = pd.to_numeric(df['intake_capacity_id'], errors='coerce')
    df['user_dsid'] = pd.to_numeric(df['user_dsid'], errors='coerce')

    # Replace NaN with None
    df = df.replace({np.nan: None})

    return df



   