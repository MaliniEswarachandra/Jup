from xml.sax import default_parser_list
import pandas as pd
import numpy as np
import math
import utils.common_functions as common_functions


import json
import pandas as pd
import numpy as np

def parse_forecast(campaign_analytics_json):
    column_list = [
        'campaign_id',
        'forecast_amount',
        'forecast_audience',
        'forecast_baseline_rate',
        'forecast_days',
        'forecast_expected_lift',
        'forecast_metric',
        'measurement_intent',
        'created_at',
        'updated_at'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(extracted_data)

    for analytics in campaign_analytics_json:
        analytics_info = {key: analytics.get(key, None) for key in column_list}

        # --- Normalize measurement_intent ---
        mi = analytics_info.get('measurement_intent')

        if isinstance(mi, str):
            try:
                mi = json.loads(mi)
            except json.JSONDecodeError:
                mi = None

        # Ensure it's always a list of dicts
        if isinstance(mi, dict):
            mi = [mi]
        elif isinstance(mi, list):
            mi = [item for item in mi if isinstance(item, dict)]
        else:
            mi = None

        analytics_info['measurement_intent'] = common_functions.to_safe_string(mi)
        # ------------------------------------

        extracted_data.append(analytics_info)

    analytics_df = pd.DataFrame(extracted_data)

    # Clean date columns
    analytics_df = common_functions.clean_dates(
        analytics_df,
        ['created_at', 'updated_at']
    )

    # Convert numeric-like columns to numeric
    numeric_columns = [
        'campaign_id',
        'forecast_amount',
        'forecast_audience',
        'forecast_baseline_rate',
        'forecast_days',
        'forecast_expected_lift',
        'forecast_metric'
    ]

    for col in numeric_columns:
        analytics_df[col] = pd.to_numeric(analytics_df.get(col), errors='coerce')

    # Replace NaN with None
    analytics_df = analytics_df.replace({np.nan: None})

    return analytics_df




def _get_mi_list(analytics):
    """
    Safely extracts and normalizes the measurement_intent list
    from a single campaign_analytics dict.
    """
    mi_list = analytics.get('measurement_intent', []) or []
    if isinstance(mi_list, str):
        try:
            mi_list = json.loads(mi_list)
        except json.JSONDecodeError:
            mi_list = []
    if isinstance(mi_list, dict):
        mi_list = [mi_list]
    return [item for item in mi_list if isinstance(item, dict)]

def parse_campaign_analytics_base(campaign_analytics_json):
    """
    Parses top-level campaign analytics fields into a flat DataFrame.
    One row per campaign_analytics entry.
    dc_redacted is serialized as JSON string.
    """

    column_list = [
        'campaign_id',
        'id',
        'dc_redacted',
        'forecast_amount_deprecated',
        'forecast_audience_deprecated',
        'forecast_baseline_rate_deprecated',
        'forecast_days_deprecated',
        'forecast_expected_lift_deprecated',
        'forecast_metric_deprecated',
        'created_at',
        'updated_at'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        analytics_info = {key: analytics.get(key, None) for key in column_list}

        dc = analytics_info.get('dc_redacted')
        analytics_info['dc_redacted'] = common_functions.to_safe_string(dc) if dc else None

        extracted_data.append(analytics_info)

    analytics_df = pd.DataFrame(extracted_data)

    analytics_df = common_functions.clean_dates(
        analytics_df,
        ['created_at', 'updated_at']
    )

    numeric_columns = [
        'campaign_id',
        'id',
        'forecast_amount_deprecated',
        'forecast_audience_deprecated',
        'forecast_baseline_rate_deprecated',
        'forecast_days_deprecated',
        'forecast_expected_lift_deprecated'
    ]

    for col in numeric_columns:
        analytics_df[col] = pd.to_numeric(analytics_df.get(col), errors='coerce')

    analytics_df = analytics_df.replace({np.nan: None})

    # print("Shape:", analytics_df.shape)
    # print("\nFirst Row:")
    # print(analytics_df.head(1).to_string())
    # print("\nAll Data:")
    # with pd.option_context('display.max_rows', None, 'display.max_columns', None, 'display.max_colwidth', None):
    #     print(analytics_df)

    return analytics_df







def parse_campaign_analytics_measurement_intent(campaign_analytics_json):
    """
    Parses measurement_intent entries into a flat DataFrame.
    One row per measurement_intent item per campaign_analytics entry.
    Top-level results winning fields extracted as scalar columns.
    """

    column_list = [
        'campaign_analytics_id',
        'id',
        'analysis_dri_name',
        'analysis_dri_dsid',
        'analysis_eta',
        'analytics_delivery_date',
        'assignment_daterange',
        'audience_traffic_split',
        'category',
        'description',
        'experiment_end_date_estimate',
        'experiment_hypothesis',
        'experiment_type',
        'is_experiment',
        'last_modified_by',
        'measurement_design',
        'measurement_system',
        'mod_id',
        'reporting_cadence',
        'request_review_status',
        'time_to_reach_stat_sig',
        'results_winning_branch',
        'results_winning_segment',
        'results_winning_variant'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            analysis_dri = mi.get('analysis_dri') or {}
            results = mi.get('results') or {}

            mi_info = {
                'campaign_analytics_id': campaign_analytics_id,
                'id': mi.get('id', None),
                'analysis_dri_name': analysis_dri.get('Name', None),
                'analysis_dri_dsid': analysis_dri.get('-dsid', None),
                'analysis_eta': mi.get('analysis_eta', None),
                'analytics_delivery_date': mi.get('analytics_delivery_date', None),
                'assignment_daterange': mi.get('assignment_daterange', None),
                'audience_traffic_split': mi.get('audience_traffic_split', None),
                'category': mi.get('category', None),
                'description': mi.get('description', None),
                'experiment_end_date_estimate': mi.get('experiment_end_date_estimate', None),
                'experiment_hypothesis': mi.get('experiment_hypothesis', None),
                'experiment_type': mi.get('experiment_type', None),
                'is_experiment': mi.get('is_experiment', None),
                'last_modified_by': mi.get('last_modified_by', None),
                'measurement_design': mi.get('measurement_design', None),
                'measurement_system': mi.get('measurement_system', None),
                'mod_id': mi.get('mod_id', None),
                'reporting_cadence': mi.get('reporting_cadence', None),
                'request_review_status': mi.get('request_review_status', None),
                'time_to_reach_stat_sig': mi.get('time_to_reach_stat_sig', None),
                'results_winning_branch': results.get('winning_branch', None),
                'results_winning_segment': results.get('winning_segment', None),
                'results_winning_variant': results.get('winning_variant', None)
            }
            extracted_data.append(mi_info)

    mi_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    mi_df = common_functions.clean_dates(
        mi_df,
        ['analysis_eta', 'analytics_delivery_date', 'experiment_end_date_estimate']
    )

    numeric_columns = ['campaign_analytics_id', 'mod_id', 'analysis_dri_dsid']
    for col in numeric_columns:
        mi_df[col] = pd.to_numeric(mi_df.get(col), errors='coerce')

    mi_df = mi_df.replace({np.nan: None})
    return mi_df




def parse_campaign_analytics_measurement_intent_branches(campaign_analytics_json):
    """
    Parses measurement_intent.branches[] into a flat DataFrame.
    One row per branch per measurement_intent per campaign_analytics.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'id',
        'name',
        'step_url'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)

            for branch in (mi.get('branches') or []):
                if not isinstance(branch, dict):
                    continue
                extracted_data.append({
                    'campaign_analytics_id': campaign_analytics_id,
                    'measurement_intent_id': measurement_intent_id,
                    'id': branch.get('id', None),
                    'name': branch.get('name', None),
                    'step_url': branch.get('step_url', None)
                })

    branches_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    branches_df['campaign_analytics_id'] = pd.to_numeric(branches_df.get('campaign_analytics_id'), errors='coerce')
    branches_df = branches_df.replace({np.nan: None})
    return branches_df





def parse_campaign_analytics_measurement_intent_kpis(campaign_analytics_json):
    """
    Parses measurement_intent.kpis[] into a flat DataFrame.
    One row per KPI per measurement_intent per campaign_analytics.
    Captures attribution metadata and primary KPI flag.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'id',
        'kpi',
        'attribution_type',
        'attribution_window',
        'primary_kpi'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)

            for kpi in (mi.get('kpis') or []):
                if not isinstance(kpi, dict):
                    continue
                extracted_data.append({
                    'campaign_analytics_id': campaign_analytics_id,
                    'measurement_intent_id': measurement_intent_id,
                    'id': kpi.get('id', None),
                    'kpi': kpi.get('kpi', None),
                    'attribution_type': kpi.get('attribution_type', None),
                    'attribution_window': kpi.get('attribution_window', None),
                    'primary_kpi': kpi.get('primary_kpi', None)
                })

    kpis_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    numeric_columns = ['campaign_analytics_id', 'attribution_window']
    for col in numeric_columns:
        kpis_df[col] = pd.to_numeric(kpis_df.get(col), errors='coerce')

    kpis_df = kpis_df.replace({np.nan: None})
    return kpis_df



def parse_campaign_analytics_measurement_intent_segments(campaign_analytics_json):
    """
    Parses measurement_intent.segments[] into a flat DataFrame.
    One row per segment per measurement_intent per campaign_analytics.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'id',
        'name',
        'notes'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)

            for segment in (mi.get('segments') or []):
                if not isinstance(segment, dict):
                    continue
                extracted_data.append({
                    'campaign_analytics_id': campaign_analytics_id,
                    'measurement_intent_id': measurement_intent_id,
                    'id': segment.get('id', None),
                    'name': segment.get('name', None),
                    'notes': segment.get('notes', None)
                })

    segments_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    segments_df['campaign_analytics_id'] = pd.to_numeric(segments_df.get('campaign_analytics_id'), errors='coerce')
    segments_df = segments_df.replace({np.nan: None})
    return segments_df




def parse_campaign_analytics_measurement_intent_variants(campaign_analytics_json):
    """
    Parses measurement_intent.variants[] into a flat DataFrame.
    One row per variant per measurement_intent per campaign_analytics.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'id',
        'name',
        'notes',
        'state',
        'selected'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)

            for variant in (mi.get('variants') or []):
                if not isinstance(variant, dict):
                    continue
                extracted_data.append({
                    'campaign_analytics_id': campaign_analytics_id,
                    'measurement_intent_id': measurement_intent_id,
                    'id': variant.get('id', None),
                    'name': variant.get('name', None),
                    'notes': variant.get('notes', None),
                    'state': variant.get('state', None),
                    'selected': variant.get('selected', None)
                })

    variants_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    numeric_columns = ['campaign_analytics_id', 'id']
    for col in numeric_columns:
        variants_df[col] = pd.to_numeric(variants_df.get(col), errors='coerce')

    variants_df = variants_df.replace({np.nan: None})
    return variants_df




def parse_campaign_analytics_measurement_intent_supporting_docs(campaign_analytics_json):
    """
    Parses measurement_intent.supporting_documents[] into a flat DataFrame.
    One row per document per measurement_intent per campaign_analytics.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'id',
        'url',
        'name'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)

            for doc in (mi.get('supporting_documents') or []):
                if not isinstance(doc, dict):
                    continue
                extracted_data.append({
                    'campaign_analytics_id': campaign_analytics_id,
                    'measurement_intent_id': measurement_intent_id,
                    'id': doc.get('id', None),
                    'url': doc.get('URL', None),
                    'name': doc.get('Name', None)
                })

    docs_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    numeric_columns = ['campaign_analytics_id', 'id']
    for col in numeric_columns:
        docs_df[col] = pd.to_numeric(docs_df.get(col), errors='coerce')

    docs_df = docs_df.replace({np.nan: None})
    return docs_df



def parse_campaign_analytics_forecast_kpis(campaign_analytics_json):
    """
    Parses measurement_intent.forecast.kpis[] into a flat DataFrame.
    Top-level forecast KPIs -- not tied to a specific branch/segment/variant.
    One row per KPI per forecast per measurement_intent per campaign_analytics.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'id',
        'kpi',
        'days',
        'amount',
        'audience',
        'selected',
        'baseline_rate',
        'amount_lift_rate'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)
            forecast = mi.get('forecast') or {}

            for kpi in (forecast.get('kpis') or []):
                if not isinstance(kpi, dict):
                    continue
                extracted_data.append({
                    'campaign_analytics_id': campaign_analytics_id,
                    'measurement_intent_id': measurement_intent_id,
                    'id': kpi.get('id', None),
                    'kpi': kpi.get('kpi', None),
                    'days': kpi.get('days', None),
                    'amount': kpi.get('amount', None),
                    'audience': kpi.get('audience', None),
                    'selected': kpi.get('selected', None),
                    'baseline_rate': kpi.get('baseline_rate', None),
                    'amount_lift_rate': kpi.get('amount_lift_rate', None)
                })

    forecast_kpis_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    numeric_columns = ['campaign_analytics_id', 'days', 'amount', 'audience', 'baseline_rate', 'amount_lift_rate']
    for col in numeric_columns:
        forecast_kpis_df[col] = pd.to_numeric(forecast_kpis_df.get(col), errors='coerce')

    for col in ['measurement_intent_id', 'id']:
        forecast_kpis_df[col] = forecast_kpis_df[col].fillna('NA')

    forecast_kpis_df = forecast_kpis_df.replace({np.nan: None})
    return forecast_kpis_df



def parse_campaign_analytics_forecast_branches(campaign_analytics_json):
    """
    Parses measurement_intent.forecast.branches[] into a flat DataFrame.
    One row per forecast branch per measurement_intent per campaign_analytics.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'id',
        'name'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)
            forecast = mi.get('forecast') or {}

            for branch in (forecast.get('branches') or []):
                if not isinstance(branch, dict):
                    continue
                extracted_data.append({
                    'campaign_analytics_id': campaign_analytics_id,
                    'measurement_intent_id': measurement_intent_id,
                    'id': branch.get('id', None),
                    'name': branch.get('name', None)
                })

    fb_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    fb_df['campaign_analytics_id'] = pd.to_numeric(fb_df.get('campaign_analytics_id'), errors='coerce')
    fb_df = fb_df.replace({np.nan: None})
    return fb_df




def parse_campaign_analytics_forecast_branch_kpis(campaign_analytics_json):
    """
    Parses measurement_intent.forecast.branches[].kpis[] into a flat DataFrame.
    One row per KPI per forecast branch per measurement_intent per campaign_analytics.
    branch_id is a FK to FORECAST_BRANCHES.id.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'branch_id',
        'id',
        'kpi',
        'days',
        'amount',
        'audience',
        'selected',
        'baseline_rate',
        'amount_lift_rate'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)
            forecast = mi.get('forecast') or {}

            for branch in (forecast.get('branches') or []):
                if not isinstance(branch, dict):
                    continue
                branch_id = branch.get('id', None)

                for kpi in (branch.get('kpis') or []):
                    if not isinstance(kpi, dict):
                        continue
                    extracted_data.append({
                        'campaign_analytics_id': campaign_analytics_id,
                        'measurement_intent_id': measurement_intent_id,
                        'branch_id': branch_id,
                        'id': kpi.get('id', None),
                        'kpi': kpi.get('kpi', None),
                        'days': kpi.get('days', None),
                        'amount': kpi.get('amount', None),
                        'audience': kpi.get('audience', None),
                        'selected': kpi.get('selected', None),
                        'baseline_rate': kpi.get('baseline_rate', None),
                        'amount_lift_rate': kpi.get('amount_lift_rate', None)
                    })

    fbk_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    numeric_columns = ['campaign_analytics_id', 'days', 'amount', 'audience', 'baseline_rate', 'amount_lift_rate']
    for col in numeric_columns:
        fbk_df[col] = pd.to_numeric(fbk_df.get(col), errors='coerce')

    fbk_df = fbk_df.replace({np.nan: None})
    return fbk_df




def parse_campaign_analytics_forecast_segments(campaign_analytics_json):
    """
    Parses measurement_intent.forecast.segments[] into a flat DataFrame.
    One row per forecast segment per measurement_intent per campaign_analytics.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'id',
        'name'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)
            forecast = mi.get('forecast') or {}

            for segment in (forecast.get('segments') or []):
                if not isinstance(segment, dict):
                    continue
                extracted_data.append({
                    'campaign_analytics_id': campaign_analytics_id,
                    'measurement_intent_id': measurement_intent_id,
                    'id': segment.get('id', None),
                    'name': segment.get('name', None)
                })

    fs_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    fs_df['campaign_analytics_id'] = pd.to_numeric(fs_df.get('campaign_analytics_id'), errors='coerce')
    fs_df = fs_df.replace({np.nan: None})
    return fs_df




def parse_campaign_analytics_forecast_segment_kpis(campaign_analytics_json):
    """
    Parses measurement_intent.forecast.segments[].kpis[] into a flat DataFrame.
    One row per KPI per forecast segment per measurement_intent per campaign_analytics.
    segment_id is a FK to FORECAST_SEGMENTS.id.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'segment_id',
        'id',
        'kpi',
        'days',
        'amount',
        'audience',
        'selected',
        'baseline_rate',
        'amount_lift_rate'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)
            forecast = mi.get('forecast') or {}

            for segment in (forecast.get('segments') or []):
                if not isinstance(segment, dict):
                    continue
                segment_id = segment.get('id', None)

                for kpi in (segment.get('kpis') or []):
                    if not isinstance(kpi, dict):
                        continue
                    extracted_data.append({
                        'campaign_analytics_id': campaign_analytics_id,
                        'measurement_intent_id': measurement_intent_id,
                        'segment_id': segment_id,
                        'id': kpi.get('id', None),
                        'kpi': kpi.get('kpi', None),
                        'days': kpi.get('days', None),
                        'amount': kpi.get('amount', None),
                        'audience': kpi.get('audience', None),
                        'selected': kpi.get('selected', None),
                        'baseline_rate': kpi.get('baseline_rate', None),
                        'amount_lift_rate': kpi.get('amount_lift_rate', None)
                    })

    fsk_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    numeric_columns = ['campaign_analytics_id', 'days', 'amount', 'audience', 'baseline_rate', 'amount_lift_rate']
    for col in numeric_columns:
        fsk_df[col] = pd.to_numeric(fsk_df.get(col), errors='coerce')

    fsk_df = fsk_df.replace({np.nan: None})
    return fsk_df




def parse_campaign_analytics_forecast_variants(campaign_analytics_json):
    """
    Parses measurement_intent.forecast.variants[] into a flat DataFrame.
    One row per forecast variant per measurement_intent per campaign_analytics.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'id',
        'name'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)
            forecast = mi.get('forecast') or {}

            for variant in (forecast.get('variants') or []):
                if not isinstance(variant, dict):
                    continue
                extracted_data.append({
                    'campaign_analytics_id': campaign_analytics_id,
                    'measurement_intent_id': measurement_intent_id,
                    'id': variant.get('id', None),
                    'name': variant.get('name', None)
                })

    fv_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    fv_df['campaign_analytics_id'] = pd.to_numeric(fv_df.get('campaign_analytics_id'), errors='coerce')
    fv_df = fv_df.replace({np.nan: None})
    return fv_df




def parse_campaign_analytics_forecast_variant_kpis(campaign_analytics_json):
    """
    Parses measurement_intent.forecast.variants[].kpis[] into a flat DataFrame.
    One row per KPI per forecast variant per measurement_intent per campaign_analytics.
    variant_id is a FK to FORECAST_VARIANTS.id.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'variant_id',
        'id',
        'kpi',
        'days',
        'amount',
        'audience',
        'selected',
        'baseline_rate',
        'amount_lift_rate'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)
            forecast = mi.get('forecast') or {}

            for variant in (forecast.get('variants') or []):
                if not isinstance(variant, dict):
                    continue
                variant_id = variant.get('id', None)

                for kpi in (variant.get('kpis') or []):
                    if not isinstance(kpi, dict):
                        continue
                    extracted_data.append({
                        'campaign_analytics_id': campaign_analytics_id,
                        'measurement_intent_id': measurement_intent_id,
                        'variant_id': variant_id,
                        'id': kpi.get('id', None),
                        'kpi': kpi.get('kpi', None),
                        'days': kpi.get('days', None),
                        'amount': kpi.get('amount', None),
                        'audience': kpi.get('audience', None),
                        'selected': kpi.get('selected', None),
                        'baseline_rate': kpi.get('baseline_rate', None),
                        'amount_lift_rate': kpi.get('amount_lift_rate', None)
                    })

    fvk_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    numeric_columns = ['campaign_analytics_id', 'days', 'amount', 'audience', 'baseline_rate', 'amount_lift_rate']
    for col in numeric_columns:
        fvk_df[col] = pd.to_numeric(fvk_df.get(col), errors='coerce')

    fvk_df = fvk_df.replace({np.nan: None})
    return fvk_df




def parse_campaign_analytics_results_kpis(campaign_analytics_json):
    """
    Parses measurement_intent.results.kpis[] into a flat DataFrame.
    Top-level results KPIs -- not tied to a branch/segment/variant.
    One row per KPI per results per measurement_intent per campaign_analytics.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'id',
        'kpi',
        'amount',
        'amount_lift_rate',
        'analysis_timeframe',
        'audience',
        'holdout_kpi',
        'selected',
        'stat_sig',
        'target_kpi'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)
            results = mi.get('results') or {}

            for kpi in (results.get('kpis') or []):
                if not isinstance(kpi, dict):
                    continue
                extracted_data.append({
                    'campaign_analytics_id': campaign_analytics_id,
                    'measurement_intent_id': measurement_intent_id,
                    'id': kpi.get('id', None),
                    'kpi': kpi.get('kpi', None),
                    'amount': kpi.get('amount', None),
                    'amount_lift_rate': kpi.get('amount_lift_rate', None),
                    'analysis_timeframe': kpi.get('analysis_timeframe', None),
                    'audience': kpi.get('audience', None),
                    'holdout_kpi': kpi.get('holdout_kpi', None),
                    'selected': kpi.get('selected', None),
                    'stat_sig': kpi.get('stat_sig', None),
                    'target_kpi': kpi.get('target_kpi', None)
                })

    rk_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    numeric_columns = ['campaign_analytics_id', 'amount', 'amount_lift_rate', 'audience', 'holdout_kpi', 'target_kpi']
    for col in numeric_columns:
        rk_df[col] = pd.to_numeric(rk_df.get(col), errors='coerce')

    rk_df = rk_df.replace({np.nan: None})
    return rk_df




def parse_campaign_analytics_results_branches(campaign_analytics_json):
    """
    Parses measurement_intent.results.branches[] into a flat DataFrame.
    One row per results branch per measurement_intent per campaign_analytics.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'id',
        'name',
        'compare_to',
        'holdout_audience',
        'target_audience',
        'winning_branch'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)
            results = mi.get('results') or {}

            for branch in (results.get('branches') or []):
                if not isinstance(branch, dict):
                    continue
                extracted_data.append({
                    'campaign_analytics_id': campaign_analytics_id,
                    'measurement_intent_id': measurement_intent_id,
                    'id': branch.get('id', None),
                    'name': branch.get('name', None),
                    'compare_to': branch.get('compare_to', None),
                    'holdout_audience': branch.get('holdout_audience', None),
                    'target_audience': branch.get('target_audience', None),
                    'winning_branch': branch.get('winning_branch', None)
                })

    rb_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    numeric_columns = ['campaign_analytics_id', 'holdout_audience', 'target_audience']
    for col in numeric_columns:
        rb_df[col] = pd.to_numeric(rb_df.get(col), errors='coerce')

    rb_df = rb_df.replace({np.nan: None})
    return rb_df




def parse_campaign_analytics_results_branch_kpis(campaign_analytics_json):
    """
    Parses measurement_intent.results.branches[].kpis[] into a flat DataFrame.
    One row per KPI per results branch per measurement_intent per campaign_analytics.
    branch_id is a FK to RESULTS_BRANCHES.id.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'branch_id',
        'id',
        'kpi',
        'amount',
        'amount_lift_rate',
        'analysis_timeframe',
        'audience',
        'holdout_kpi',
        'selected',
        'stat_sig',
        'target_kpi'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)
            results = mi.get('results') or {}

            for branch in (results.get('branches') or []):
                if not isinstance(branch, dict):
                    continue
                branch_id = branch.get('id', None)

                for kpi in (branch.get('kpis') or []):
                    if not isinstance(kpi, dict):
                        continue
                    extracted_data.append({
                        'campaign_analytics_id': campaign_analytics_id,
                        'measurement_intent_id': measurement_intent_id,
                        'branch_id': branch_id,
                        'id': kpi.get('id', None),
                        'kpi': kpi.get('kpi', None),
                        'amount': kpi.get('amount', None),
                        'amount_lift_rate': kpi.get('amount_lift_rate', None),
                        'analysis_timeframe': kpi.get('analysis_timeframe', None),
                        'audience': kpi.get('audience', None),
                        'holdout_kpi': kpi.get('holdout_kpi', None),
                        'selected': kpi.get('selected', None),
                        'stat_sig': kpi.get('stat_sig', None),
                        'target_kpi': kpi.get('target_kpi', None)
                    })

    rbk_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    numeric_columns = ['campaign_analytics_id', 'amount', 'amount_lift_rate', 'audience', 'holdout_kpi', 'target_kpi']
    for col in numeric_columns:
        rbk_df[col] = pd.to_numeric(rbk_df.get(col), errors='coerce')

    rbk_df = rbk_df.replace({np.nan: None})
    return rbk_df



def parse_campaign_analytics_results_segments(campaign_analytics_json):
    """
    Parses measurement_intent.results.segments[] into a flat DataFrame.
    One row per results segment per measurement_intent per campaign_analytics.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'id',
        'name',
        'compare_to',
        'holdout_audience',
        'target_audience',
        'winning_segment'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)
            results = mi.get('results') or {}

            for segment in (results.get('segments') or []):
                if not isinstance(segment, dict):
                    continue
                extracted_data.append({
                    'campaign_analytics_id': campaign_analytics_id,
                    'measurement_intent_id': measurement_intent_id,
                    'id': segment.get('id', None),
                    'name': segment.get('name', None),
                    'compare_to': segment.get('compare_to', None),
                    'holdout_audience': segment.get('holdout_audience', None),
                    'target_audience': segment.get('target_audience', None),
                    'winning_segment': segment.get('winning_segment', None)
                })

    rs_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    numeric_columns = ['campaign_analytics_id', 'holdout_audience', 'target_audience']
    for col in numeric_columns:
        rs_df[col] = pd.to_numeric(rs_df.get(col), errors='coerce')

    rs_df = rs_df.replace({np.nan: None})
    return rs_df




def parse_campaign_analytics_results_segment_kpis(campaign_analytics_json):
    """
    Parses measurement_intent.results.segments[].kpis[] into a flat DataFrame.
    One row per KPI per results segment per measurement_intent per campaign_analytics.
    segment_id is a FK to RESULTS_SEGMENTS.id.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'segment_id',
        'id',
        'kpi',
        'amount',
        'amount_lift_rate',
        'analysis_timeframe',
        'audience',
        'holdout_kpi',
        'selected',
        'stat_sig',
        'target_kpi'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)
            results = mi.get('results') or {}

            for segment in (results.get('segments') or []):
                if not isinstance(segment, dict):
                    continue
                segment_id = segment.get('id', None)

                for kpi in (segment.get('kpis') or []):
                    if not isinstance(kpi, dict):
                        continue
                    extracted_data.append({
                        'campaign_analytics_id': campaign_analytics_id,
                        'measurement_intent_id': measurement_intent_id,
                        'segment_id': segment_id,
                        'id': kpi.get('id', None),
                        'kpi': kpi.get('kpi', None),
                        'amount': kpi.get('amount', None),
                        'amount_lift_rate': kpi.get('amount_lift_rate', None),
                        'analysis_timeframe': kpi.get('analysis_timeframe', None),
                        'audience': kpi.get('audience', None),
                        'holdout_kpi': kpi.get('holdout_kpi', None),
                        'selected': kpi.get('selected', None),
                        'stat_sig': kpi.get('stat_sig', None),
                        'target_kpi': kpi.get('target_kpi', None)
                    })

    rsk_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    numeric_columns = ['campaign_analytics_id', 'amount', 'amount_lift_rate', 'audience', 'holdout_kpi', 'target_kpi']
    for col in numeric_columns:
        rsk_df[col] = pd.to_numeric(rsk_df.get(col), errors='coerce')

    rsk_df = rsk_df.replace({np.nan: None})
    return rsk_df




def parse_campaign_analytics_results_variants(campaign_analytics_json):
    """
    Parses measurement_intent.results.variants[] into a flat DataFrame.
    One row per results variant per measurement_intent per campaign_analytics.
    Note: results.variants[].id is numeric in the source schema (unlike other ids).
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'id',
        'name',
        'compare_to',
        'holdout_audience',
        'target_audience',
        'variant_type',
        'winning_variant'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)
            results = mi.get('results') or {}

            for variant in (results.get('variants') or []):
                if not isinstance(variant, dict):
                    continue
                extracted_data.append({
                    'campaign_analytics_id': campaign_analytics_id,
                    'measurement_intent_id': measurement_intent_id,
                    'id': variant.get('id', None),
                    'name': variant.get('name', None),
                    'compare_to': variant.get('compare_to', None),
                    'holdout_audience': variant.get('holdout_audience', None),
                    'target_audience': variant.get('target_audience', None),
                    'variant_type': variant.get('variant_type', None),
                    'winning_variant': variant.get('winning_variant', None)
                })

    rv_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    numeric_columns = ['campaign_analytics_id', 'id', 'holdout_audience', 'target_audience']
    for col in numeric_columns:
        rv_df[col] = pd.to_numeric(rv_df.get(col), errors='coerce')

    rv_df = rv_df.replace({np.nan: None})

    rv_df['compare_to'] = rv_df['compare_to'].apply(
    lambda x: str(int(x)) if isinstance(x, float) and not pd.isna(x) 
                else (str(x) if x is not None else None)
)
    # print(rv_df)
    return rv_df



def parse_campaign_analytics_results_variant_kpis(campaign_analytics_json):
    """
    Parses measurement_intent.results.variants[].kpis[] into a flat DataFrame.
    One row per KPI per results variant per measurement_intent per campaign_analytics.
    variant_id is a FK to RESULTS_VARIANTS.id.
    """

    column_list = [
        'campaign_analytics_id',
        'measurement_intent_id',
        'variant_id',
        'id',
        'kpi',
        'amount',
        'amount_lift_rate',
        'analysis_timeframe',
        'audience',
        'holdout_kpi',
        'selected',
        'stat_sig',
        'target_kpi'
    ]

    extracted_data = []

    if not campaign_analytics_json:
        return pd.DataFrame(columns=column_list)

    for analytics in campaign_analytics_json:
        campaign_analytics_id = analytics.get('id', None)

        for mi in _get_mi_list(analytics):
            measurement_intent_id = mi.get('id', None)
            results = mi.get('results') or {}

            for variant in (results.get('variants') or []):
                if not isinstance(variant, dict):
                    continue
                variant_id = variant.get('id', None)

                for kpi in (variant.get('kpis') or []):
                    if not isinstance(kpi, dict):
                        continue
                    extracted_data.append({
                        'campaign_analytics_id': campaign_analytics_id,
                        'measurement_intent_id': measurement_intent_id,
                        'variant_id': variant_id,
                        'id': kpi.get('id', None),
                        'kpi': kpi.get('kpi', None),
                        'amount': kpi.get('amount', None),
                        'amount_lift_rate': kpi.get('amount_lift_rate', None),
                        'analysis_timeframe': kpi.get('analysis_timeframe', None),
                        'audience': kpi.get('audience', None),
                        'holdout_kpi': kpi.get('holdout_kpi', None),
                        'selected': kpi.get('selected', None),
                        'stat_sig': kpi.get('stat_sig', None),
                        'target_kpi': kpi.get('target_kpi', None)
                    })

    rvk_df = pd.DataFrame(extracted_data) if extracted_data else pd.DataFrame(columns=column_list)

    numeric_columns = ['campaign_analytics_id', 'variant_id', 'amount', 'amount_lift_rate',
                       'audience', 'holdout_kpi', 'target_kpi']
    for col in numeric_columns:
        rvk_df[col] = pd.to_numeric(rvk_df.get(col), errors='coerce')

    rvk_df = rvk_df.replace({np.nan: None})
    return rvk_df
