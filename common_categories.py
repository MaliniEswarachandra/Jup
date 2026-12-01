import pandas as pd
import numpy as np
import utils.common_functions as common_functions


def parse_common_categories(categories_json):
    """
    Parses the 'categories' JSON array into a cleaned pandas DataFrame.
    Expects categories_json to be the list under the 'categories' key.
    e.g., parse_categories(response_json.get('categories', []))
    """

    column_list = [
        'id',
        'uuid',
        'name',
        'type',
        'is_active',
        'description',
        'lob',
        'created_at',
        'updated_at'
    ]

    extracted_data = []
    if not categories_json:
        return pd.DataFrame(extracted_data)

    for category in categories_json:
        # Use None for missing values
        category_info = {key: category.get(key, None) for key in column_list}
        extracted_data.append(category_info)

    # Build DataFrame once after collecting all rows
    categories_df = pd.DataFrame(extracted_data)

    # Clean datetime columns
    categories_df = common_functions.clean_dates(
        categories_df,
        ['created_at', 'updated_at']
    )

    # Convert numeric-like columns
    categories_df['id'] = pd.to_numeric(
        categories_df.get('id'), errors='coerce'
    )

    # Ensure is_active is boolean (handles None safely)
    categories_df['is_active'] = categories_df.get('is_active').astype('boolean')

    # Replace remaining NaN with None for DB compatibility
    categories_df = categories_df.replace({np.nan: None})

    return categories_df
