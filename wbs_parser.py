from xml.sax import default_parser_list
import pandas as pd
import numpy as np
import math
import utils.common_functions as common_functions


def parse_wbs(tasks_json):
    column_list = [
        'id',
        'assignee_id',
        'assignee_name',
        'completed',
        'created_at',
        'updated_at',
        'deleted_at',
        'description',
        'due_date',
        'name',
        'taskable_id',
        'taskable_type'
    ]

    extracted_data = []
    if not tasks_json:
        return pd.DataFrame(extracted_data)

    for task in tasks_json:
        # Use None for missing values
        task_info = {key: task.get(key, None) for key in column_list}
        extracted_data.append(task_info)

    # Build DataFrame once after collecting all rows
    tasks_df = pd.DataFrame(extracted_data)

    tasks_df = common_functions.normalize_date(
    tasks_df,
    ['due_date']
)

    # Clean datetime columns
    tasks_df = common_functions.clean_dates(
        tasks_df,
        ['created_at', 'updated_at', 'deleted_at', 'due_date']
    )
     

    # Convert numeric-like columns
    tasks_df['id'] = pd.to_numeric(tasks_df.get('id'), errors='coerce')
    tasks_df['assignee_id'] = pd.to_numeric(tasks_df.get('assignee_id'), errors='coerce')
    tasks_df['taskable_id'] = pd.to_numeric(tasks_df.get('taskable_id'), errors='coerce')

    # Ensure completed is boolean (handles None safely)
    tasks_df['completed'] = tasks_df.get('completed').astype('boolean')

    # Replace remaining NaN with None for DB compatibility
    tasks_df = tasks_df.replace({np.nan: None})

    return tasks_df


