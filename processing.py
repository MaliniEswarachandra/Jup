
from xml.sax import default_parser_list
import connectors.apiconnect as apiconnect
import pandas as pd
import math
import time
import json
from utils.logger import get_logger

logger = get_logger(__name__)

def clean_value(col_val):
    ''' Input: value
        Output: value as integer or return 0'''
    try:
        new_val = int(col_val)
    except (ValueError, TypeError):
        new_val = 0
    return new_val

def parse_scores(score_dict,col_name):
    ''' Input: score_dict : nested column, col_name : name nested column
        Output: single summed value from nested column'''
    if not isinstance(score_dict, list):
                score_dict = []
    total_col = sum(clean_value(item.get(col_name)) for item in score_dict)
    return total_col


def clean_campaigns(campaigns): #changed data -> campaigns
    # campaigns = data.get('campaigns', []) # get only campaigns list # commenting out  for fetch_all
    # print(campaigns[0].keys())
    column_list = ['created_at','targeted_date_start','targeted_date_end','id','mod_id','obfuscated_id','name','lob','state','lifecycle','request_category','request_type']
    quantity_cols = ['dependencies','campaign_types']
    variant_cols = ['channels']
    nested_cols = ['strategy_dri','build_dri','uat_dri','audience_dri','audience_uat_dri','forecast_dri','project_manager_dri']
    extracted_data = []
    for campaign in campaigns:
        # get easy columns; non-nested
        campaign_info = {key: campaign.get(key, 'N/A') for key in column_list}
        # unnest quantity columns
        for col in quantity_cols:
            campaign_types = campaign.get(col, {})
            if not campaign_types: # if null
                computed_campaign_types = 'N/A'
            else: # if not null
                # unnest campaign types that don't have Null as Quantity type
                wrk_campaign_types = [campaign_type for campaign_type, details in campaign_types.items() if details.get('Quantity') is not None]
                # concat and rename with computed cleaned
                computed_campaign_types = ', '.join(wrk_campaign_types) if wrk_campaign_types else 'N/A'
            campaign_info['computed_'+col] = computed_campaign_types
        # unnest variant columns
        for col in variant_cols:
            campaign_types = campaign.get(col, {})
            if not campaign_types:
                computed_campaign_types = 'N/A'
            else:
                # print(campaign_types)
                # unnest campaign types that don't have Null as Variants or Removals type
                wrk_campaign_types = [campaign_type for campaign_type, details in campaign_types.items() if details.get('Variants') is not None or details.get('Removals') is not None]
                # concat and rename for Computed
                computed_campaign_types = ', '.join(wrk_campaign_types) if wrk_campaign_types else 'N/A'
            campaign_info['computed_'+col] = computed_campaign_types
        for col in nested_cols:
            nested_field = campaign.get(col,{})
            if not nested_field:
                nested_value = 'N/A'
            else:
                nested_value = nested_field.get('Name','N/A')
            campaign_info[col] = nested_value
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

def clean_variants(data):
    variants = data.get('campaign_variants',[])
    column_list = ['id','targeted_launch_datetime','campaign_id','build_estimated_capacity','build_actual_capacity','uat_estimated_capacity','uat_actual_capacity','build_status','uat_status']
    nested_cols = ['build_dri','uat_dri']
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
    else:
        return extracted_data
    return pd.DataFrame(extracted_data)

def build_variants(campaign_id):
    campaign_url = apiconnect.JupiterURLBuild().build_url('campaign')
    variant_url = f"{campaign_url}{campaign_id}/variants"
    return variant_url

def campaign_variants(campaign_list):
    var_list = []
    
    for each in campaign_list:
        var_url = build_variants(each) # get URL
        var_data = apiconnect.JupiterAPIConnect().api_request(url = var_url) # get json response
        
        if not var_data:
            print(f"No data returned for {var_url}, skipping to next campaign.")
            continue    

        var_output = clean_variants(var_data)
        if var_output:
            var_list.append(var_output)
        time.sleep(2) # to avoid hitting rate limits (seconds)

    if var_list:
        var_df = pd.DataFrame([item for sublist in var_list for item in sublist])
        var_df.rename(columns={'build_estimated_capacity': 'Build Estimated', 'build_actual_capacity': 'Build Actual','uat_estimated_capacity': 'UAT Estimated', 'uat_actual_capacity': 'UAT Actual'},inplace = True)
    else:
        var_df = pd.DataFrame()
    return var_df
        # call api for campaign_id
        # get variant details
        # append to dataframe

def clean_dates(df, columns):
    for column in columns:
        df[column] = pd.to_datetime(df[column]).dt.strftime('%Y-%m-%d')
    return df


def clean_all_variants(variants): #not for a subset, for everything
    '''Input: Json of Multiple Variants
       Output: Cleaned Variants as Dataframe'''
    column_list = ['campaign_id','targeted_launch_datetime','build_estimated_capacity','build_actual_capacity','uat_estimated_capacity','uat_actual_capacity','build_status','uat_status']
    nested_cols = ['build_dri','uat_dri']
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
        var_df.rename(columns={'build_estimated_capacity': 'Build Estimated', 'build_actual_capacity': 'Build Actual','uat_estimated_capacity': 'UAT Estimated', 'uat_actual_capacity': 'UAT Actual'},inplace = True)
        var_df = clean_dates(var_df, ['targeted_launch_datetime'])
    else:
        return pd.DataFrame(extracted_data)
    return var_df


def determine_size_input(endpoint, page_input, size_input):
    api_url,params = apiconnect.JupiterURLBuild().build_url(endpoint
                        ,page = page_input
                        ,size = size_input
                        )
    print(f"Determining size input for endpoint: {endpoint} with URL: {api_url}")
    data = apiconnect.JupiterAPIConnect().api_request(url = api_url)
    if "pagination" in data:
        page_size = data["pagination"].get("page_size")
        total_records = data["pagination"].get("total_records")
        return total_records
    else:
        logger.error(f"Pagination info not found in API response for endpoint {endpoint}.")
        return 0

    

def fetch_all_pages(endpoint, page_input, size_input):

    api_url,params = apiconnect.JupiterURLBuild().build_url(endpoint
                        ,page = page_input
                        ,size = size_input
                        )
    
    print(f"Endpoint API URL: {endpoint}")
   
    ''' If wanting to get all data'''
    size = params.get('size',10)
    all_data = []

    if size <= 100: # 100 Max Page Size
        params['page'] = 1
        data = apiconnect.JupiterAPIConnect().api_request(url = api_url)
        
        if data: 
            # cleaned_data = clean_data(data)
            all_data.extend(data.get(endpoint))
            
        return all_data

    else:
        continue_ind = True
        page_nr = 1
        records = 500
        total_pages = math.ceil(size / records)
        while continue_ind:
            try:
                params['page'] = page_nr
                params['size'] = records
                new_api_url, wrk_params = apiconnect.JupiterURLBuild().build_url(endpoint, **params)
               
                print(f"{new_api_url}")
                data = apiconnect.JupiterAPIConnect().api_request(url = new_api_url)

                # print(json.dumps(data, indent=2))  

                if not data:
                    print(f"\n-- No data returned for {new_api_url}, Retry pagination loop.")
                    continue
                
                pagination = data.get('pagination', {})
                max_pages = pagination.get('total_pages', 0)
                # print(f"total pages:{total_pages}")
                current_page = pagination.get('page', 1)
                total_records = pagination.get('total_records', 0)
                if data.get(endpoint):
                    all_data.extend(data.get(endpoint))

                if total_pages > max_pages:
                    total_pages = max_pages
                if current_page == total_pages:
                    continue_ind = False
                if records >= total_records:
                    break
                if current_page >= total_pages:
                    break
                page_nr += 1
                time.sleep(2) # to avoid hitting rate limits (seconds)
            except Exception as e:
                print(f"Api fetch error occurred: {e}")
                break

    print("Data Fetch size: ", len(all_data))
    return all_data

def flatten_scores(json_data):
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
    scores_df['Total Actual'] = scores_df[['Audience Actual','Build Actual','UAT Actual','Audience UAT Actual']].sum(axis=1)
    return scores_df

def clean_forecast(variants):
    column_list = ['campaign_id','id','created_at','updated_at','forecast_amount','forecast_audience','forecast_baseline_rate','forecast_days'
    ,'forecast_expected_lift','forecast_metric']
    nested_cols = []
    extracted_data = []
    for variant in variants:
        variant_info = {key: variant.get(key) for key in column_list}
        for col in nested_cols:
            nested_field = variant.get(col,{})
            if not nested_field:
                nested_value = None
            else:
                nested_value = nested_field.get('Name')
            variant_info[col] = nested_value
        extracted_data.append(variant_info)
    return pd.DataFrame(extracted_data)

def fetch_all_events(endpoint, page_input, size_input, event_type):
    api_url,params = apiconnect.JupiterURLBuild().build_url(endpoint
                        ,page = page_input
                        ,size = size_input
                        ,event_type = event_type
                        )
    ''' If wanting to get all data'''
    size = params.get('size',10)
    all_data = []
    event_columns = ['created_at','entity_id','event_type']

    if size <= 100: # 100 Max Page Size
        params['page'] = 1
        data = apiconnect.JupiterAPIConnect().api_request(url = api_url)
       
        # cleaned_data = clean_data(data)
        all_data.extend(data.get(endpoint, []))
        return all_data

    else:
        continue_ind = True
        page_nr = 1
        records = 100
        total_pages = math.ceil(size / records)
        print(f"{total_pages}")
        while continue_ind:
            params['page'] = page_nr
            params['size'] = records
            new_api_url, wrk_params = apiconnect.JupiterURLBuild().build_url(endpoint, **params)
            # print(f"{new_api_url}")
            data = apiconnect.JupiterAPIConnect().api_request(url = new_api_url)
             
            if not data:
                print(f"\n-- No data returned for {new_api_url}, Retry pagination loop.")
                continue

            pagination = data.get('pagination', {})
            max_pages = pagination.get('total_pages', 0)
            # print(f"total pages:{total_pages}")
            current_page = pagination.get('page', 1)
            total_records = pagination.get('total_records', 0)
            variants = data.get(endpoint)
            if variants:
                for variant in variants:
                    # print(f"{variant}")
                    variant_info = {key: variant.get(key, 'N/A') for key in event_columns}
                    if 'forecast_dri' in variant_info.values():
                        all_data.append(variant_info)
                    else:
                        continue

            if total_pages > max_pages:
                total_pages = max_pages
            if current_page == total_pages:
                continue_ind = False
            if records >= total_records:
                break
            if current_page >= total_pages:
                break
            page_nr += 1
            time.sleep(2) # to avoid hitting rate limits (seconds)
    # print(len(all_data))
    return pd.DataFrame(all_data)
