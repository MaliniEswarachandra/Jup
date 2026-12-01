
import json
import pandas as pd
import numpy as np
from datetime import datetime
from zoneinfo import ZoneInfo
from datetime import datetime


def drop_columns(df, columns_to_drop):
    """
    Safely drops a list of columns from a DataFrame.
    """
    # Only attempt to drop columns that actually exist in the DF
    existing_cols = [c for c in columns_to_drop if c in df.columns]
    
    return df.drop(columns=existing_cols)


def drop_enclosures(value, sep=", "):
    """
    Removes brackets/parentheses by joining elements into a single string.
    """
    # Define the types of 'enclosures' 
    enclosure_types = (list, tuple, np.ndarray, pd.Series)
    
    if isinstance(value, enclosure_types):
        # map(str, value) ensures numbers like [1, 2] don't cause errors
        return sep.join(map(str, value))
    
    # If it's not a list/tuple (e.g., a standalone Apple), return as is
    return value



def clean_value(col_val):
    ''' Input: value
        Output: value as integer or return 0'''
    try:
        new_val = int(col_val)
    except (ValueError, TypeError):
        new_val = 0
    return new_val


# def clean_dates(df, columns):
#     for column in columns:
#         df[column] = pd.to_datetime(df[column]).dt.strftime('%Y-%m-%d')
#     return df

# def clean_dates(df, columns, format=None):
#     for column in columns:
#         fmt = format if format else 'mixed'
#         df[column] = pd.to_datetime(df[column], format=fmt).dt.strftime('%Y-%m-%d')
#     return df
def clean_dates(df, columns, fmt=None):
    """
    Cleans date columns by normalizing null-like string sentinels
    (e.g. "null", "None", "") to NaN and safely parsing dates,
    coercing unparsable values to NaT instead of raising.
    """
    if df.empty:
        return df

    null_like = {"null", "none", ""}

    for column in columns:
        # Normalize literal string sentinels to real missing values
        # (avoids regex=True replace, which breaks on 0-length arrays)
        mask = df[column].astype(str).str.strip().str.lower().isin(null_like)
        df.loc[mask, column] = pd.NA

        # Parse dates; unparsable values become NaT instead of crashing
        df[column] = pd.to_datetime(
            df[column], format=fmt, errors='coerce'
        ).dt.strftime('%Y-%m-%d')

    return df



def get_sf_system_timestamp_pst() -> str:
    """
    Returns current system date & time in Pacific Time (PST/PDT),
    formatted for Snowflake TIMESTAMP columns.
    """
    pacific_tz = ZoneInfo("America/Los_Angeles")
    return datetime.now(pacific_tz).strftime("%Y-%m-%d %H:%M:%S")




def list_to_string(value):
    if isinstance(value, list):
        return ",".join(map(str, value))
    if isinstance(value, str):
        return value
    return None





def normalize_date(df, columns):
    for col in columns:
        df[col] = pd.to_datetime(
            df[col],
            format="mixed",     # handles multiple input formats
            errors="coerce"     # invalid → NaT
        ).dt.strftime("%m/%d/%Y")
    
    return df



def to_safe_string(value):
    """Convert dict/list to JSON string; leave everything else unchanged."""
    if isinstance(value, (dict, list)):
        return json.dumps(value)
    return value