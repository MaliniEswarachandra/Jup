from xml.sax import default_parser_list
import pandas as pd
import numpy as np
import math
import utils.common_functions as common_functions


def parse_campaign_dris(dris_json): #changed data -> campaigns_dris_json for better clarity
    column_list = ['id', 'campaign_id','dri_role_id','name', 'dsid', 'dri_type', 'created_at', 'updated_at', 'deleted_at', 'email']
    extracted_data = []
    if not dris_json:
        return pd.DataFrame(extracted_data)

    for dris in dris_json:
        # Use None for missing values so numeric coercion doesn't introduce string placeholders
        dri_info = {key: dris.get(key, None) for key in column_list}
        extracted_data.append(dri_info)

    # Build DataFrame once after collecting all rows
    dris_df = pd.DataFrame(extracted_data)
    dris_df = common_functions.clean_dates(dris_df, ['created_at', 'updated_at', 'deleted_at'])

    # Convert numeric-like columns to numeric (coerce invalid to NaN)
    dris_df['campaign_id'] = pd.to_numeric(dris_df.get('campaign_id'), errors='coerce')
    dris_df['dri_role_id'] = pd.to_numeric(dris_df.get('dri_role_id'), errors='coerce')
    dris_df['id'] = pd.to_numeric(dris_df.get('id'), errors='coerce')
    dris_df['dsid'] = pd.to_numeric(dris_df.get('dsid'), errors='coerce')

    # Replace any remaining NaN with None so the DB driver sends NULLs, not nan
    dris_df = dris_df.replace({np.nan: None})

    return dris_df




def parse_project_dris(dris_json): #changed data -> campaigns_dris_json for better clarity
    column_list = ['id', 'project_id','dri_role_id','name', 'dsid', 'dri_type', 'created_at', 'updated_at', 'deleted_at', 'email']
    extracted_data = []
    if not dris_json:
        return pd.DataFrame(extracted_data)

    for dris in dris_json:
        # Use None for missing values so numeric coercion doesn't introduce string placeholders
        dri_info = {key: dris.get(key, None) for key in column_list}
        extracted_data.append(dri_info)

    # Build DataFrame once after collecting all rows
    dris_df = pd.DataFrame(extracted_data)
    dris_df = common_functions.clean_dates(dris_df, ['created_at', 'updated_at', 'deleted_at'])

    # Convert numeric-like columns to numeric (coerce invalid to NaN)
    dris_df['project_id'] = pd.to_numeric(dris_df.get('project_id'), errors='coerce')
    dris_df['dri_role_id'] = pd.to_numeric(dris_df.get('dri_role_id'), errors='coerce')
    dris_df['id'] = pd.to_numeric(dris_df.get('id'), errors='coerce')
    dris_df['dsid'] = pd.to_numeric(dris_df.get('dsid'), errors='coerce')

    # Replace any remaining NaN with None so the DB driver sends NULLs, not nan
    dris_df = dris_df.replace({np.nan: None})

    return dris_df


def parse_dri_roles(dri_roles_json):
    column_list = ['id', 'name', 'ds_group_id', 'created_at', 'updated_at', 'legacy_names', 'team']
    extracted_data = []
    if not dri_roles_json:
        return pd.DataFrame(extracted_data)

    for dri_role in dri_roles_json:
        # Use None for missing values so numeric coercion doesn't introduce string placeholders
        dri_role_info = {key: dri_role.get(key, None) for key in column_list}
        
        # Ensure ARRAY compatibility for Snowflake
        dri_role_info['legacy_names'] = dri_role.get('legacy_names') or []

        extracted_data.append(dri_role_info)
        dri_role_info['legacy_names'] = common_functions.list_to_string(dri_role.get('legacy_names'))

        
    # Build DataFrame once after collecting all rows
    dri_roles_df = pd.DataFrame(extracted_data)
    dri_roles_df = common_functions.clean_dates(dri_roles_df, ['created_at', 'updated_at'])

    # Convert numeric-like columns to numeric (coerce invalid to NaN)
    dri_roles_df['id'] = pd.to_numeric(dri_roles_df.get('id'), errors='coerce')

    # Replace any remaining NaN with None so the DB driver sends NULLs, not nan
    dri_roles_df = dri_roles_df.replace({np.nan: None})

    

    return dri_roles_df


def combine_and_pivot_campaign_dris(campaign_dris_df, dri_roles_df):
    TARGET_ROLES = [
        'strategy_dri',
        'build_dri',
        'uat_dri',
        'audience_dri',
        'audience_uat_dri',
        'forecast_dri',
        'analytics_dri',
        'analysis_dri'
    ]

    if campaign_dris_df.empty or dri_roles_df.empty:
        return pd.DataFrame(columns=['campaign_id'] + TARGET_ROLES)

    merged_df = campaign_dris_df.merge(
        dri_roles_df[['id', 'legacy_names']],
        how='left',
        left_on='dri_role_id',
        right_on='id',
        suffixes=('', '_role')
    )

    # Split comma-separated legacy_names into a list and lowercase for consistent matching
    merged_df['legacy_names_list'] = merged_df['legacy_names'].apply(
        lambda x: [entry.strip().lower() for entry in x.split(',')]
        if pd.notna(x) and x
        else []
    )

    exploded_df = merged_df.explode('legacy_names_list')

    exploded_df = exploded_df[exploded_df['legacy_names_list'].isin(set(TARGET_ROLES))]

    pivoted_df = exploded_df.pivot_table(
        index='campaign_id',
        columns='legacy_names_list',
        values='name',
        aggfunc='first'
    ).reset_index()

    pivoted_df.columns.name = None

    # Guarantee all target columns are present even if no DRI was assigned
    for col in TARGET_ROLES:
        if col not in pivoted_df.columns:
            pivoted_df[col] = None

    # print("debug", ['campaign_id'] + TARGET_ROLES)

    return pivoted_df[['campaign_id'] + TARGET_ROLES]




