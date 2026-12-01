import pandas as pd
import numpy as np
import utils.common_functions as common_functions


def parse_work_allocations(work_allocations_json):
    """
    Parses the 'work_allocations' JSON array into a cleaned pandas DataFrame.
    Expects work_allocations_json to be the list under the 'work_allocations' key.
    e.g., parse_work_allocations(response_json.get('work_allocations', []))
    """

    column_list = [
        'id',
        'uuid',
        'is_active',
        'dsid',
        'name',
        'email',
        'team_id',
        'week_start_date',
        'allocatable_type',
        'allocatable_id',
        'points_allocated',
        'created_at',
        'updated_at'
    ]

    extracted_data = []
    if not work_allocations_json:
        return pd.DataFrame(extracted_data)

    for allocation in work_allocations_json:
        # Use None for missing values
        allocation_info = {key: allocation.get(key, None) for key in column_list}
        extracted_data.append(allocation_info)

    # Build DataFrame once after collecting all rows
    work_allocations_df = pd.DataFrame(extracted_data)

    # Normalize standalone date column
    work_allocations_df = common_functions.normalize_date(
        work_allocations_df,
        ['week_start_date']
    )

    # Clean datetime columns
    work_allocations_df = common_functions.clean_dates(
        work_allocations_df,
        ['created_at', 'updated_at', 'week_start_date']
    )

    # Convert numeric-like columns
    work_allocations_df['id'] = pd.to_numeric(
        work_allocations_df.get('id'), errors='coerce'
    )
    work_allocations_df['team_id'] = pd.to_numeric(
        work_allocations_df.get('team_id'), errors='coerce'
    )
    work_allocations_df['points_allocated'] = pd.to_numeric(
        work_allocations_df.get('points_allocated'), errors='coerce'
    )

    # Ensure is_active is boolean (handles None safely)
    work_allocations_df['is_active'] = work_allocations_df.get('is_active').astype('boolean')

    # Replace remaining NaN with None for DB compatibility
    work_allocations_df = work_allocations_df.replace({np.nan: None})

    return work_allocations_df
