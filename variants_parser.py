from xml.sax import default_parser_list
import connectors.apiconnect as apiconnect
import pandas as pd
import math
import utils.common_functions as common_functions
import numpy as np


def clean_all_variants_old(variants): #not for a subset, for everything
    # print(f"Variants sample data: {variants[0]}")
    column_list = ['campaign_id','id','created_at','targeted_launch_datetime','segments','description','state', 'computed_locales', 'build_status','uat_status','build_actual_capacity', 'uat_actual_capacity','build_estimated_capacity','uat_estimated_capacity', 'obfuscated_id', 'name']
    nested_cols = ['build_dri','uat_dri']
    score_cols_actual = ['build_actual_capacity', 'uat_actual_capacity']
    score_cols_estimated = ['build_estimated_capacity', 'uat_estimated_capacity']
    all_score_cols = ['build_actual_capacity', 'uat_actual_capacity','build_estimated_capacity','uat_estimated_capacity']
    extracted_data = []
    if variants:
        for variant in variants:
            variant_info = {key: variant.get(key, 'N/A') for key in column_list}
            for col in nested_cols:
                nested_field = variant.get(col,{})
                if not nested_field:
                    nested_value = 'N/A'
                else:
                    nested_value = nested_field.get('Name','N/A')
                variant_info[col] = nested_value
            extracted_data.append(variant_info)
        var_df = pd.DataFrame(extracted_data)
        var_df['score_month'] = pd.to_datetime(var_df['targeted_launch_datetime']).dt.to_period('M').dt.to_timestamp()
        var_df = common_functions.clean_dates(var_df, ['targeted_launch_datetime', 'created_at', 'score_month' ])
        for each in all_score_cols:
            var_df[col] = pd.to_numeric(var_df[col], errors='coerce').fillna(0)
        var_df['total_actual'] = var_df[score_cols_actual].sum(axis=1)  
        var_df['total_estimated'] = var_df[score_cols_estimated].sum(axis=1)
        var_df.rename(columns={'id': 'variant_id', 'targeted_launch_datetime': 'targeted_launch_dt', 'build_actual_capacity': 'build_actual', 'uat_actual_capacity': 'uat_actual', 'build_estimated_capacity': 'build_estimated', 'uat_estimated_capacity': 'uat_estimated'},inplace = True)
        var_df['targeted_launch_dt'] = var_df['targeted_launch_dt'].replace({np.nan: None})
        var_df['score_month'] = var_df['score_month'].replace({np.nan: None})
        float_cols = [
        'build_actual',
        'uat_actual',
        'build_estimated',
        'uat_estimated',
        'total_actual',
        'total_estimated'
    ]
        var_df[float_cols] = var_df[float_cols].replace({np.nan: None})

    else:
        return pd.DataFrame(extracted_data)
    return var_df




def clean_all_variants(variants):  # not for a subset, for everything
    import pandas as pd
    import numpy as np

    if not variants:
        return pd.DataFrame()

    column_list = [
        'campaign_id', 'id', 'created_at', 'targeted_launch_datetime',
        'segments', 'description', 'state', 'computed_locales',
        'build_status', 'uat_status',
        'build_actual_capacity', 'uat_actual_capacity',
        'build_estimated_capacity', 'uat_estimated_capacity', 'obfuscated_id', 'name'
    ]

    nested_cols = ['build_dri', 'uat_dri']

    score_cols_actual = ['build_actual_capacity', 'uat_actual_capacity']
    score_cols_estimated = ['build_estimated_capacity', 'uat_estimated_capacity']
    all_score_cols = score_cols_actual + score_cols_estimated

    extracted_data = []

    for variant in variants:
        # Do NOT default to 'N/A'
        variant_info = {key: variant.get(key) for key in column_list}

        # Handle nested fields safely
        for col in nested_cols:
            nested_field = variant.get(col)
            nested_value = nested_field.get('Name') if isinstance(nested_field, dict) else None
            variant_info[col] = nested_value

        extracted_data.append(variant_info)

    var_df = pd.DataFrame(extracted_data)

    # Safe datetime conversion
    var_df['targeted_launch_datetime'] = pd.to_datetime(
        var_df['targeted_launch_datetime'], errors='coerce'
    )

    var_df['score_month'] = (
        var_df['targeted_launch_datetime']
        .dt.to_period('M')
        .dt.to_timestamp()
    )

    var_df = common_functions.clean_dates(
        var_df, ['targeted_launch_datetime', 'created_at', 'score_month']
    )

    # Proper numeric coercion (no 'N/A', no fillna(0))
    for col in all_score_cols:
        var_df[col] = pd.to_numeric(var_df[col], errors='coerce')

    # Calculate totals
    var_df['total_actual'] = var_df[score_cols_actual].sum(axis=1, min_count=1)
    var_df['total_estimated'] = var_df[score_cols_estimated].sum(axis=1, min_count=1)

    # Rename columns
    var_df.rename(columns={
        'id': 'variant_id',
        'targeted_launch_datetime': 'targeted_launch_dt',
        'build_actual_capacity': 'build_actual',
        'uat_actual_capacity': 'uat_actual',
        'build_estimated_capacity': 'build_estimated',
        'uat_estimated_capacity': 'uat_estimated'
    }, inplace=True)

    # Convert NaN → None for Snowflake compatibility
    var_df = var_df.where(pd.notnull(var_df), None)
    df = var_df.astype(object).where(pd.notnull(var_df), None)
    
    return df