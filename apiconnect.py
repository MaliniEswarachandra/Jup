import logging
import a3, os, httpx
import requests, json
from dotenv import load_dotenv
import pandas as pd
import snowflake_config as sf_config


from utils.logger import get_logger

# New code inserted on Aug 20th 2026.
class JupiterAPIError(Exception):
    def __init__(self, status_code, endpoint_url, message=None):
        self.status_code = status_code
        self.endpoint_url = endpoint_url
        super().__init__(message or f"API request to {endpoint_url} failed with status {status_code}")

logger = get_logger(__name__)

load_dotenv()

A3_APP_PASSWORD = os.getenv("A3_APP_PASSWORD", "")
if not A3_APP_PASSWORD:
    logger.error("A3_APP_PASSWORD is not set in environment variables")
A3_CONTEXT = os.getenv("A3_CONTEXT", "")
if not A3_CONTEXT:
    logger.error("A3_CONTEXT is not set in environment variables")
A3_ENV = os.getenv("A3_ENV", "")
if not A3_ENV:
    logger.error("A3_ENV is not set in environment variables")
A3_HEADER_CLIENT = os.getenv("A3_HEADER_CLIENT", "")
if not A3_HEADER_CLIENT:
    logger.error("A3_HEADER_CLIENT is not set in environment variables")
A3_HEADER_TOKEN = os.getenv("A3_HEADER_TOKEN", "")
if not A3_HEADER_TOKEN:
    logger.error("A3_HEADER_TOKEN is not set in environment variables")
A3_SOURCE_APP_ID = os.getenv("A3_SOURCE_APP_ID", "")
if not A3_SOURCE_APP_ID:
    logger.error("A3_SOURCE_APP_ID is not set in environment variables")
A3_TARGET_APP_ID = os.getenv("A3_TARGET_APP_ID", "")
if not A3_TARGET_APP_ID:
    logger.error("A3_TARGET_APP_ID is not set in environment variables")
API_DEV1_ROOT_URL = os.getenv("API_DEV1_ROOT_URL", "")
if not API_DEV1_ROOT_URL:
    logger.error("API_DEV1_ROOT_URL is not set in environment variables")
API_PROD_ROOT_URL = os.getenv("API_PROD_ROOT_URL", "")
if not API_PROD_ROOT_URL:
    logger.error("API_PROD_ROOT_URL is not set in environment variables")

# Parameters for API Query
class ParameterSchema:
    def __init__(self):
        self.schemas = {
            'campaigns': {
                'lob': None,
                'start_date': None,
                'end_date': None,
                'targeted_date_end': None,
                'state': None,
                'lifecycle': None,
                'page': None,
                'size': None
            },
            'campaign_variants': {'page': None,
                'size': None
            },
            'projects': {'page': None,
                'size': None
            },
            'campaign_dris': {'page': None,
                'size': None
            },
            'project_dris': {'page': None,
                'size': None
            },
            'dri_roles': {'page': None,
                'size': None
            },
            'campaign_analytics':{'page': None,
                'size': None
            },
            'tasks':{'page': None,
                'size': None
            },
            'available_capacities':{'page': None,
                'size': None
            },
            'events':{'page': None,
                'size': None, 'event_type': None
            },
            'intake_histories':{'page': None,
                'size': None, 'event_type': None
            },
            'teams':{'page': None,
                'size': None, 'event_type': None
            },
            'work_allocations':{'page': None,
                'size': None, 'event_type': None
            },
            'categories':{'page': None,
                'size': None, 'event_type': None
            }
        }

    def get_allowed_params(self, endpoint):
        if endpoint not in self.schemas:
            raise ValueError(f"No schema found for endpoint type: {endpoint}") 
        return self.schemas[endpoint].copy()  # return a copy so we can safely modify

# Build URL for API Call
class JupiterURLBuild():
    from utils.logger import get_logger

    logger = get_logger(__name__)
    def __init__(self):
        self.endpoint_urls = {
            'campaigns' : f"{API_PROD_ROOT_URL}v1/campaigns/"
            ,'projects' : f"{API_PROD_ROOT_URL}v1/projects/"
            ,'events': f"{API_PROD_ROOT_URL}v1/events/"
            ,'change_requests': f"{API_PROD_ROOT_URL}v1/campaign-change-requests/"
            ,'campaign_variants' : f"{API_PROD_ROOT_URL}v1/campaign-variants/"
            ,'campaign_analytics' : f"{API_PROD_ROOT_URL}v1/campaign-analytics/"
            ,'campaign_dris': f"{API_PROD_ROOT_URL}v1/campaign-dris/"
            ,'project_dris': f"{API_PROD_ROOT_URL}v1/project-dris/"
            ,'tasks': f"{API_PROD_ROOT_URL}v1/tasks/"
            ,'available_capacities': f"{API_PROD_ROOT_URL}v1/available-capacity/"
            ,'dri_roles': f"{API_PROD_ROOT_URL}v1/dri-roles/"
            ,'intake_histories': f"{API_PROD_ROOT_URL}v1/intake-history/"
            ,'teams': f"{API_PROD_ROOT_URL}v1/teams/"
            ,'work_allocations': f"{API_PROD_ROOT_URL}v1/work-allocations/"
            ,'categories': f"{API_PROD_ROOT_URL}v1/common-categories/"
        }
        self.param_schema = ParameterSchema()
    
    def build_url(self, endpoint, **params):
        if endpoint not in self.endpoint_urls:
            self.logger.error(f"Invalid endpoint type: {endpoint}")
            raise ValueError(f"Invalid endpoint type: {endpoint}")

        allowed_params = self.param_schema.get_allowed_params(endpoint)

        for key in params:
            if key not in allowed_params:
                self.logger.error(f"Parameter '{key} not allowed")
                raise ValueError(f"Parameter '{key} not allowed")
            allowed_params[key] = params[key]
        
        if 'start_date' in allowed_params and 'end_date' in allowed_params:
            start_date = allowed_params['start_date']
            end_date = allowed_params['end_date']
            if start_date != end_date:
                allowed_params['targeted_date_end'] = f"{start_date}-{end_date}"
                del allowed_params['start_date']
                del allowed_params['end_date']

        # dict for anything not None (default)
        clean_params = {k: v for k, v in allowed_params.items() if v is not None}
        base_url = self.endpoint_urls[endpoint]
        if not clean_params:
            return base_url

        query_string = '&'.join([f"{key}={value}" for key,value in clean_params.items()])
        full_url = f"{base_url}?{query_string}"
        return full_url, clean_params

class JupiterAPIConnect:
    def __init__(self):
        self.access_token = self._fetch_token()
        self.headers = self._get_headers()

    def _fetch_token(self):
        client = a3.Client(A3_SOURCE_APP_ID, A3_APP_PASSWORD, A3_ENV)
        access_token = client.generate_token(A3_TARGET_APP_ID, A3_CONTEXT, None, False, 1000000)
        if access_token:
            return access_token
        else:
            return None

    def _get_headers(self):
        return {
            A3_HEADER_CLIENT: A3_SOURCE_APP_ID,
            A3_HEADER_TOKEN: self.access_token,
            "Content-Type": "application/json",
            "Accept": "application/json"
            }

    # commented Aug 20th 2026
    # def api_request(self, url):
    #     # response = httpx.Client().get(url, headers=self.headers)
    #     print(f"\n\n --- Fetching URL: {url} ------")
    #     logger.info(f"Fetching URL: {url}")
    #     response = requests.get(url, headers=self.headers)
    #     if response.status_code == 200:
    #         return response.json()
    #     else:
    #         print(f"Error fetching page: {response.status_code}")
    #         logger.error(f"Error fetching page: {response.status_code}")
    #         return None


    def api_request(self, url):
        # response = httpx.Client().get(url, headers=self.headers)
        print(f"\n\n --- Fetching URL: {url} ------")
        logger.info(f"Fetching URL: {url}")
        response = requests.get(url, headers=self.headers)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Error fetching page: {response.status_code}")
            logger.error(f"Error fetching page: {response.status_code}")
            raise JupiterAPIError(response.status_code, url, response.text[:500])   # <-- only new line added
            return None