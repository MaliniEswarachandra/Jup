import pandas as pd
import numpy as np
import json
import utils.common_functions as common_functions


# def parse_teams(teams_json):
#     """
#     Parses the 'teams' JSON array into a cleaned pandas DataFrame.
#     Expects teams_json to be the list under the 'teams' key.
#     e.g., parse_teams(response_json.get('teams', []))
#     """

#     column_list = [
#         'id',
#         'uuid',
#         'manager_dsid',
#         'name',
#         'default_capacity_points',
#         'default_unit',
#         'directs',
#         'created_at',
#         'updated_at'
#     ]

#     extracted_data = []
#     if not teams_json:
#         return pd.DataFrame(extracted_data)

#     for team in teams_json:
#         # Use None for missing values
#         team_info = {key: team.get(key, None) for key in column_list}

#         # Serialize nested 'directs' list to a JSON string for DB compatibility
#         if team_info.get('directs') is not None:
#             team_info['directs'] = json.dumps(team_info['directs'])

#         extracted_data.append(team_info)

#     # Build DataFrame once after collecting all rows
#     teams_df = pd.DataFrame(extracted_data)

#     teams_df = common_functions.normalize_date(
#     teams_df,
#     ['created_at', 'updated_at']
#     )

#     # Clean datetime columns
#     teams_df = common_functions.clean_dates(
#         teams_df,
#         ['created_at', 'updated_at']
#     )

#     # Convert numeric-like columns
#     teams_df['id'] = pd.to_numeric(teams_df.get('id'), errors='coerce')
#     teams_df['default_capacity_points'] = pd.to_numeric(
#         teams_df.get('default_capacity_points'), errors='coerce'
#     )

#     # Replace remaining NaN with None for DB compatibility
#     teams_df = teams_df.replace({np.nan: None})

#     print(teams_df)

#     return teams_df


def parse_teams(teams_json):
    """
    Parses the 'teams' JSON array into two cleaned pandas DataFrames.
    Expects teams_json to be the list under the 'teams' key.
    e.g., parse_teams(response_json.get('teams', []))

    Returns:
        teams_df   (DataFrame): One row per team
        directs_df (DataFrame): One row per direct, with team_id and manager_dsid as foreign keys
    """

    column_list = [
        'id',
        'uuid',
        'manager_dsid',
        'name',
        'default_capacity_points',
        'default_unit',
        'created_at',
        'updated_at'
    ]

    extracted_data    = []
    extracted_directs = []

    if not teams_json:
        return pd.DataFrame(), pd.DataFrame()

    for team in teams_json:
        # Use None for missing values
        team_info = {key: team.get(key, None) for key in column_list}

        team_id      = team.get('id', None)
        manager_dsid = team.get('manager_dsid', None)
        directs      = team.get('directs', [])

        # Process directs into separate list
        if isinstance(directs, list) and directs:
            for direct in directs:
                try:
                    extracted_directs.append({
                        'team_id':      team_id,
                        'manager_dsid': manager_dsid,
                        'dsid':         direct.get('dsid', None),
                        'name':         direct.get('name', None),
                        'source':       direct.get('source', None),
                    })
                except Exception as e:
                    print(f"Skipping direct due to error: {e} | Data: {direct}")
                    continue
        else:
            print(f"No directs found for team_id: {team_id}")

        # Serialize nested 'directs' list to a JSON string for DB compatibility
        if team_info.get('directs') is not None:
            team_info['directs'] = json.dumps(team_info['directs'])

        extracted_data.append(team_info)

    # ---------- Teams DataFrame ----------
    teams_df = pd.DataFrame(extracted_data, columns=column_list)

    teams_df = common_functions.normalize_date(teams_df, ['created_at', 'updated_at'])
    teams_df = common_functions.clean_dates(teams_df, ['created_at', 'updated_at'])

    teams_df['id'] = pd.to_numeric(teams_df['id'], errors='coerce').astype('Int64')
    teams_df['default_capacity_points'] = pd.to_numeric(
        teams_df['default_capacity_points'], errors='coerce'
    )

    teams_df = teams_df.replace({np.nan: None})

    # ---------- Directs DataFrame ----------
    if extracted_directs:
        directs_df = pd.DataFrame(extracted_directs, columns=[
            'team_id',
            'manager_dsid',
            'dsid',
            'name',
            'source'
        ])
        directs_df['team_id'] = pd.to_numeric(directs_df['team_id'], errors='coerce').astype('Int64')
        directs_df = directs_df.replace({np.nan: None})
    else:
        print("No valid directs records extracted.")
        directs_df = pd.DataFrame()

    # print(f"Parsed {len(teams_df)} team(s) and {len(directs_df)} direct(s) successfully.")
    # print("Teams DataFrame:")
    # print(teams_df)
    # print("\nDirects DataFrame:")
    # print(directs_df)

    return teams_df, directs_df
