import sys
from os import getenv
import logging
import requests
import sched
import time
import tomllib
from dotenv import load_dotenv
from mssql_python import OperationalError, connect, InternalError
# from azure.identity import DefaultAzureCredential
from azure.identity import ChainedTokenCredential, AzureCliCredential, ManagedIdentityCredential
import concurrent.futures

SQL_QUERY = """
SELECT *
FROM dbo.weather_observations
"""
#Testing origin change
SQL_INSERT = """
INSERT INTO dbo.weather_observations (temperature, observed_at)
OUTPUT INSERTED.temperature
Values(?,?)
"""
#TODO: create log folder if one doesn't exist

# def az_cred_type(mode) -> DefaultAzureCredential | None:
#     credential = None
#     if (mode == 'dev'):
#         credential = DefaultAzureCredential (
#             exclude_environment_credential=True,
#             exclude_workload_identity_credential=True,
#             exclude_shared_token_cache_credential=True,
#             exclude_visual_studio_code_credential=True,
#             exclude_azure_powershell_credential=True,
#             # exclude_azure_developer_cli_credential=True,
#             exclude_broker_credential=True,
#             exclude_managed_identity_credential=True
#         )
#     elif mode == 'prod':
#         credential = DefaultAzureCredential (
#                     exclude_environment_credential=True,
#                     exclude_workload_identity_credential=True,
#                     exclude_shared_token_cache_credential=True,
#                     exclude_visual_studio_code_credential=True,
#                     exclude_azure_powershell_credential=True,
#                     exclude_azure_developer_cli_credential=True,
#                     exclude_broker_credential=True,
#                     # exclude_managed_identity_credential=True
#                 )
#     return credential

def az_cred_type(mode, logger) -> ChainedTokenCredential | None:
    credential = None
    if (mode == 'dev'):
        credential = ChainedTokenCredential (
            AzureCliCredential()
        )
    elif mode == 'prod':
        credential = ChainedTokenCredential (
            ManagedIdentityCredential()
        )
    else:
        raise ValueError(f'{mode} is invalid. Therefore, no Azure credential type was selected. Check the MODE variable in .env')

    return credential

def load_logger() -> logging.Logger:
    logger = logging.getLogger(__name__)
    logging.basicConfig(filename='./log/api-data-dump-scheduler.log', 
                        level=logging.DEBUG, 
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
                        # datefmt="%Y-%m-%d %H:%M:%S.%f",)
    return logger

def load_config() -> dict:
    config = None
    with open("config.toml", "rb") as f:
        config = tomllib.load(f)
    return config

def get_current_temp(lat, lon, current_weather_url, logger) -> tuple[int, float]:
    logger.debug('Start API Call')
    payload = {'lat': lat, 'lon': lon, 'appid': getenv('APPID')}
    try:
        logger.debug(f'Making get request to {current_weather_url}')
        r = requests.get(current_weather_url, params=payload, timeout=5)
        r.raise_for_status()
        data = r.json()
        timestamp = data.get('data')[0]['dt']
        temp = data.get('data')[0]['temp']
        logger.debug('End API Call')
        return timestamp, temp
    except (requests.RequestException, LookupError, TypeError) as error:
        logger.exception(error)
        raise

def sql_temp_insert(timestamp, temp, credentials, logger):
    logger.debug('Start Insert')
    conn = None
    cursor = None
    try:
       with connect(getenv("SQL_CONNECTION_STRING"), token_provider=credentials) as conn: # type: ignore
            with conn.cursor() as cursor:
                cursor.execute(SQL_INSERT, [temp, timestamp])
                conn.commit()
                logger.debug('End Insert')
                cursor.execute(SQL_QUERY)
                records = cursor.fetchall()
                for r in records:
                    print(f'{r.id} {r.temperature} {r.observed_at}')
    except (OperationalError, InternalError) as error:
        logger.exception(error)
        raise

def process_location(location, current_weather_url, credentials, logger):
    logger.debug(location['name'], location['coor']['lat'], location['coor']['lon'])
    timestamp, temp = get_current_temp(location['coor']['lat'], location['coor']['lon'], current_weather_url, logger)
    logger.debug('Insert Starting...')
    sql_temp_insert(timestamp, temp, credentials, logger)    

def etl_run(locations, current_weather_url, credentials, logger):
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        jobs = {executor.submit(process_location,
                                    location, 
                                    current_weather_url,
                                    credentials,
                                    logger): 
                                    location for location in locations}
        for job, city in jobs.items():
            try:
                job.result()
                logger.info(f'{city['name']} written')
            except Exception as error:
                logger.error(f'{city["name"]}: {error}')
        
    print("Pipeline completed")

def main() -> int:
    logger = load_logger()
    config = load_config()
    load_dotenv()
    credentials = az_cred_type(getenv('MODE'), logger)
    logger.info('Starting application and loading environment')
    
    logger.debug('Instantiating Scheduler...')
    s = sched.scheduler(time.time, time.sleep)
    print(config['location'])
    logger.info('Schedule Delay for 10 Seconds.')
    s.enter(10, 1, etl_run, argument=(config['location'], config['end_points']['current_weather_url'], credentials, logger)) #10 seconds
    s.run()

    return 0

if __name__ == '__main__':
    sys.exit(main())