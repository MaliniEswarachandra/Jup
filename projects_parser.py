import json
from xml.sax import default_parser_list
import pandas as pd
import numpy as np
import math
import utils.common_functions as common_functions



def parse_projects(projects_json):  
    
    # -----------------------------
    # Column definitions
    # -----------------------------
    project_column_list = [
        'id',
        'mod_id',
        'public_id',
        'name',
        'obfuscated_id',
        'request_type',
        'state',
        'status',
        'status_now',
        'status_next',
        'disclosure',
        'last_modified_by',
        'created_at',
        'updated_at',
        'deleted_at',
        'submitted_at',
        'targeted_date_start',
        'targeted_date_end',
        'lob',
        'tags',
        'project_type'
    ]

    dri_column_list = [
        'project_id',
        'dri_role',
        'name',
        'dsid'
    ]

    document_column_list = [
        'project_id',
        'document_name',
        'document_url'
    ]

    project_data = []
    dri_data = []
    document_data = []

    if not projects_json:
        return (
            pd.DataFrame(project_data),
            pd.DataFrame(dri_data),
            pd.DataFrame(document_data)
        )

    # -----------------------------
    # Extraction Loop
    # -----------------------------
    for project in projects_json:

        # ---- Projects ----
        project_info = {key: project.get(key, None) for key in project_column_list}

        # Ensure ARRAY compatibility for Snowflake
        project_info['lob'] = project.get('lob') or []
        project_info['tags'] = project.get('tags') or []

        project_data.append(project_info)

        project_id = project.get('id')

        project_info['lob'] = common_functions.list_to_string(project.get('lob'))
        project_info['tags'] = common_functions.list_to_string(project.get('tags'))

        # ---- DRIs ----
        dri_fields = {
            "product_dri": "product",
            "project_manager_dri": "project_manager",
            "requestor_dri": "requestor"
        }

        for dri_key, dri_role in dri_fields.items():
            dri_obj = project.get(dri_key)
            if dri_obj:
                dri_info = {
                    'project_id': project_id,
                    'dri_role': dri_role,
                    'name': dri_obj.get('Name'),
                    'dsid': dri_obj.get('-dsid')
                }
                dri_data.append(dri_info)

        # ---- Linked Documents ----
        for doc in project.get('linked_documents') or []:  
            document_info = {
                'project_id': project_id,
                'document_name': doc.get('Name'),
                'document_url': doc.get('URL')
            }
            document_data.append(document_info)

    # -----------------------------
    # Build DataFrames
    # -----------------------------
    projects_df = pd.DataFrame(project_data)
    dris_df = pd.DataFrame(dri_data)
    documents_df = pd.DataFrame(document_data)

    # -----------------------------
    # Clean Date Columns
    # -----------------------------
    projects_df = common_functions.clean_dates(
        projects_df,
        ['created_at', 'updated_at', 'deleted_at',
         'submitted_at', 'targeted_date_start', 'targeted_date_end']
    )

    # -----------------------------
    # Numeric Coercion
    # -----------------------------
    projects_df['id'] = pd.to_numeric(projects_df.get('id'), errors='coerce')
    projects_df['mod_id'] = pd.to_numeric(projects_df.get('mod_id'), errors='coerce')
    projects_df['public_id'] = pd.to_numeric(projects_df.get('public_id'), errors='coerce')
    projects_df['estimated_audience'] = pd.to_numeric(projects_df.get('estimated_audience'), errors='coerce')

    dris_df['project_id'] = pd.to_numeric(dris_df.get('project_id'), errors='coerce')
    dris_df['dsid'] = pd.to_numeric(dris_df.get('dsid'), errors='coerce')

    documents_df['project_id'] = pd.to_numeric(documents_df.get('project_id'), errors='coerce')

    # -----------------------------
    # Replace NaN with None
    # -----------------------------
    projects_df = projects_df.replace({np.nan: None})
    dris_df = dris_df.replace({np.nan: None})
    documents_df = documents_df.replace({np.nan: None})


    projects_df['disclosure'] = projects_df['disclosure'].apply(
    lambda x: json.dumps(x) if isinstance(x, dict) else None if x is None else x
)


    return projects_df, dris_df, documents_df
