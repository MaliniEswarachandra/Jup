from xml.sax import default_parser_list
import pandas as pd
import math
import utils.common_functions as common_functions
import parsers.dris_parser as dris_parser


def parse_scores(score_dict,col_name):
    ''' Input: score_dict : nested column, col_name : name nested column
        Output: single summed value from nested column'''
    if not isinstance(score_dict, list):
                score_dict = []
    total_col = sum(common_functions.clean_value(item.get(col_name)) for item in score_dict)
    return total_col

''' Helper function to format list into string or default '''
def format_list(items, default='N/A'):
    return ', '.join(map(str, items)) if items else default

def parse_campaigns(campaigns): #changed data -> campaigns
    column_list = ['created_at','targeted_date_start','targeted_date_end','id','mod_id','obfuscated_id','name','lob','state','lifecycle','request_category','request_type', 'storefronts_count', 'estimated_audience', 'lifecycle_subtype', 'classification', 'indicator', 'analysis_required', 'computed_tags', 'submitted_at', 'status', 'campaign_type']
    quantity_cols = ['dependencies','campaign_types']
    variant_cols = ['channels']
    nested_cols = ['strategy_dri','build_dri','uat_dri','audience_dri','audience_uat_dri','forecast_dri','analytics_dri', 'project_manager_dri']
    description_cols = ['description']
    disclosure_cols = ['disclosure']
    extracted_data = []
    for campaign in campaigns:
        # get easy columns; non-nested
        campaign_info = {key: campaign.get(key, 'N/A') for key in column_list}
        # print(campaign_info)
        # unnest quantity columns
        for col in quantity_cols:
            campaign_types = campaign.get(col, {})
            if not campaign_types: # if null
                computed_campaign_types = 'N/A'
            else: # if not null
                # unnest campaign types that don't have Null as Quantity type
                wrk_campaign_types = [campaign_type for campaign_type, details in campaign_types.items() if details.get('Quantity') is not None]
                # concat and rename with computed cleaned
                computed_campaign_types = format_list(wrk_campaign_types)
            campaign_info['computed_'+col] = computed_campaign_types
        # unnest variant columns
        for col in variant_cols:
            campaign_types = campaign.get(col, {})
            if not campaign_types:
                computed_campaign_types = 'N/A'
            else:
                # print(campaign_types)
                # unnest channel types that don't have Null as Variants or Removals type
                wrk_campaign_types = [campaign_type for campaign_type, details in campaign_types.items() if details.get('Variants') is not None or details.get('Removals') is not None]
                # concat and rename for Computed
                computed_campaign_types = format_list(wrk_campaign_types)
            campaign_info['computed_'+col] = computed_campaign_types
        for col in nested_cols:
            nested_field = campaign.get(col,{})
            if not nested_field:
                nested_value = 'N/A'
            else:
                nested_value = nested_field.get('Name','N/A')
            campaign_info[col] = nested_value
        # unnest description columns
        for col in description_cols:
             description=campaign.get(col, {})
             campaign_info[col+'_what'] = description.get('what','N/A') if description is not None else "N/A"
             campaign_info[col+'_when'] = description.get('when','N/A') if description is not None else "N/A"
             campaign_info[col+'_who'] = description.get('who','N/A') if description is not None else "N/A"
             campaign_info[col+'_why'] = description.get('why','N/A') if description is not None else "N/A"    
        for col in disclosure_cols:
            disclosure = campaign.get(col, {})
            campaign_info[col] = disclosure.get('name','N/A') if disclosure is not None else "N/A"
        # compute a comma-separated list of iso2 values for localization_storefronts
        storefronts = campaign.get('localization_storefronts', []) or []
        campaign_info['storefronts_count'] = len(storefronts)
        iso_vals = [s.get('iso2') for s in storefronts if s and s.get('iso2')]
        campaign_info['computed_localization_storefronts'] = ', '.join(iso_vals) if iso_vals else 'N/A'
        # sum nested monthly scores
        all_scores = campaign.get('scores', [])
        campaign_info['Audience Actual'] = parse_scores(all_scores,'Audience Actual')
        campaign_info['Build Actual'] = parse_scores(all_scores,'Build Actual')
        campaign_info['UAT Actual'] = parse_scores(all_scores,'UAT Actual')
        campaign_info['Audience UAT Actual'] = parse_scores(all_scores,'Audience UAT Actual')
        campaign_info['Audience Estimated'] = parse_scores(all_scores,'Audience Estimated')
        campaign_info['Build Estimated'] = parse_scores(all_scores,'Build Estimated')
        campaign_info['UAT Estimated'] = parse_scores(all_scores,'UAT Estimated')
        campaign_info['Audience UAT Estimated'] = parse_scores(all_scores,'Audience UAT Estimated')
        # append campaign
        extracted_data.append(campaign_info)
    return pd.DataFrame(extracted_data)



def parse_campaign_linked_documents(campaigns):
    linked_documents_data = []
    for campaign in campaigns:
        campaign_id = campaign.get('id')
        linked_documents = campaign.get('linked_documents', []) or []
        for doc in linked_documents:
            doc_info = {
                'campaign_id': campaign_id,
                'obfuscated_id': campaign.get('obfuscated_id', 'N/A'),
                'document_name': doc.get('Name', 'N/A'),
                'document_url': doc.get('URL', 'N/A')
            }
            linked_documents_data.append(doc_info)
    return pd.DataFrame(linked_documents_data)



def parse_campaign_journey_links(campaigns):
    journey_links = []
    for campaign in campaigns:
        campaign_id = campaign.get('id')
        linked_documents = campaign.get('journey_links', []) or []
        for doc in linked_documents:
            doc_info = {
                'campaign_id': campaign_id,
                'obfuscated_id': campaign.get('obfuscated_id', 'N/A'),
                'link_name': doc.get('Name', 'N/A'),
                'link_url': doc.get('URL', 'N/A')
            }
            journey_links.append(doc_info)
    return pd.DataFrame(journey_links)



def flatten_scores_old(json_data):
    rows = []
    score_cols = ['Audience Actual', 'Build Actual', 'UAT Actual',
        'Audience UAT Actual', 'Audience Estimated', 'Build Estimated',
        'UAT Estimated', 'Audience UAT Estimated']
    for campaign in json_data:
        # get easy columns; non-nested
        campaign_id = campaign.get('id')
        all_scores = campaign.get('scores')
        # print(all_scores)
        if all_scores:
            for score in all_scores:
                # print(score.get('Month'))
                if score:
                    rows.append({
                        'id': campaign_id,
                        'Month': score.get('Month'),
                        'Year': score.get('Year'),
                        'Audience Actual': score.get('Audience Actual',0),
                        'Build Actual': score.get('Build Actual',0),
                        'UAT Actual': score.get('UAT Actual',0),
                        'Audience UAT Actual': score.get('Audience UAT Actual',0),
                        'Audience Estimated': score.get('Audience Estimated',0),
                        'Build Estimated': score.get('Build Estimated',0),
                        'UAT Estimated': score.get('UAT Estimated',0),
                        'Audience UAT Estimated': score.get('Audience UAT Estimated',0)
                    })
    scores_df = pd.DataFrame(rows)
    scores_df['score_month'] = pd.to_datetime(scores_df['Month'].astype(str) + "-01-" + scores_df['Year'].astype(str),format="%m-%d-%Y")
    scores_df[score_cols] = scores_df[score_cols].apply(pd.to_numeric, errors = 'coerce')
    var_score_cols = ['Audience Actual','Audience Estimated','Audience UAT Actual','Audience UAT Estimated','Build Actual','Build Estimated','UAT Actual','UAT Estimated']
    for each in var_score_cols:
        scores_df[each] = scores_df[each].fillna(0)
    scores_df['Total Actual'] = scores_df[['Audience Actual','Build Actual','UAT Actual','Audience UAT Actual']].sum(axis=1)
    scores_df['Total Estimated'] = scores_df[['Audience Estimated','Build Estimated','UAT Estimated','Audience UAT Estimated']].sum(axis=1)
    return scores_df


import pandas as pd
import logging

logger = logging.getLogger(__name__)

def flatten_scores(json_data):
    rows = []

    score_cols = [
        'Audience Actual', 'Build Actual', 'UAT Actual',
        'Audience UAT Actual', 'Audience Estimated', 'Build Estimated',
        'UAT Estimated', 'Audience UAT Estimated'
    ]

    # -------- FLATTEN JSON --------
    for campaign in json_data or []:
        campaign_id = campaign.get('id')

        scores = campaign.get('scores') or []
        if not scores:
            logger.warning("Campaign %s has no scores", campaign_id)

        for score in scores:
            if not isinstance(score, dict):
                logger.warning("Invalid score object in campaign %s: %s", campaign_id, score)
                continue

            rows.append({
                'id': campaign_id,
                'Month': score.get('Month'),
                'Year': score.get('Year'),
                **{col: score.get(col, 0) for col in score_cols}
            })

    scores_df = pd.DataFrame(rows)

    # -------- HARD EXIT IF NO DATA --------
    if scores_df.empty:
        logger.warning("No score data found at all")
        return scores_df

    # -------- SAFE MONTH / YEAR HANDLING --------
    current_year = pd.Timestamp.now().year

    scores_df['Month'] = (
        scores_df.get('Month', 1)
        .replace('', pd.NA)
        .fillna(1)
        .astype(int)
    )

    # Clamp invalid months
    invalid_months = ~scores_df['Month'].between(1, 12)
    if invalid_months.any():
        logger.warning(
            "Invalid month values found; defaulting to January: %s",
            scores_df.loc[invalid_months, 'Month'].unique()
        )
        scores_df.loc[invalid_months, 'Month'] = 1

    scores_df['Year'] = (
        scores_df.get('Year', current_year)
        .replace('', pd.NA)
        .fillna(current_year)
        .astype(int)
    )

    # -------- DATE COLUMN --------
    scores_df['score_month'] = pd.to_datetime(
        dict(
            year=scores_df['Year'],
            month=scores_df['Month'],
            day=1
        ),
        errors='coerce'
    )

    # -------- NUMERIC CLEANUP --------
    scores_df[score_cols] = (
        scores_df[score_cols]
        .apply(pd.to_numeric, errors='coerce')
        .fillna(0)
    )

    # -------- TOTALS --------
    scores_df['Total Actual'] = scores_df[
        ['Audience Actual', 'Build Actual', 'UAT Actual', 'Audience UAT Actual']
    ].sum(axis=1)

    scores_df['Total Estimated'] = scores_df[
        ['Audience Estimated', 'Build Estimated', 'UAT Estimated', 'Audience UAT Estimated']
    ].sum(axis=1)

    return scores_df




def combine_campaign_and_campaign_dri_dataframes(campaigns_df: pd.DataFrame, campaign_dri_df: pd.DataFrame) -> pd.DataFrame:
    """
    Combines campaigns_df and campaign_dri_df into a single dataframe.

    - Drops DRI columns from campaigns_df
    - Joins campaigns_df on ID with campaign_dri_df on Campaign_id
    - Retains all DRI columns from campaign_dri_df

    Args:
        campaigns_df (pd.DataFrame): Main campaigns dataframe
        campaign_dri_df (pd.DataFrame): Campaign DRI dataframe with updated DRI fields

    Returns:
        pd.DataFrame: Combined dataframe
    """

    #print(campaigns_df)
    #print(campaign_dri_df)

    # DRI columns to drop from campaigns_df
    dri_columns_to_drop = [
        "strategy_dri",
        "build_dri",
        "uat_dri",
        "audience_dri",
        "audience_uat_dri",
        "forecast_dri",
        "analytics_dri"
    ]

    # Case-insensitive drop: match actual column names against lowercase list
    existing_dri_cols = [
        col for col in campaigns_df.columns
        if col.lower() in dri_columns_to_drop
    ]
    campaigns_df_cleaned = campaigns_df.drop(columns=existing_dri_cols)

    # Find the actual column names for the join keys (case-insensitive)
    left_key = next((col for col in campaigns_df_cleaned.columns if col.lower() == "id"), None)
    right_key = next((col for col in campaign_dri_df.columns if col.lower() == "campaign_id"), None)

    if not left_key:
        raise ValueError("Could not find 'id' column in campaigns_df")
    if not right_key:
        raise ValueError("Could not find 'campaign_id' column in campaign_dri_df")

    # Merge using the resolved column names
    combined_df = campaigns_df_cleaned.merge(
        campaign_dri_df,
        left_on=left_key,
        right_on=right_key,
        how="left"
    )

    #print(combined_df)

    # Drop the redundant campaign_id column after the join
    combined_df = combined_df.drop(columns=[right_key])
    combined_df = combined_df.where(pd.notna(combined_df), other=None)
    return combined_df

