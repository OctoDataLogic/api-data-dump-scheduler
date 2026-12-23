import sys
from os import getenv
import logging
import requests
import sched
import time
from dotenv import load_dotenv
from mssql_python import OperationalError, connect, InternalError

CURRENT_WEATHER_URL = 'https://api.openweathermap.org/data/4.0/onecall/current'
LAT = '44.2428'
LON = '-88.35928'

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
logger = logging.getLogger(__name__)
logging.basicConfig(filename='./log/api-data-dump-scheduler.log', 
                        level=logging.DEBUG, 
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        datefmt="%Y-%m-%d %H:%M:%S",)

def get_current_temp() -> tuple[int, float] | tuple[None, None]:
    payload = {'lat': LAT, 'lon': LON, 'appid': getenv('APPID')}
    try:
        logger.debug(f'Making get request to {CURRENT_WEATHER_URL}')
        r = requests.get(CURRENT_WEATHER_URL, params=payload, timeout=5)
        r.raise_for_status()
        data = r.json()
        timestamp = data.get('data')[0]['dt']
        temp = data.get('data')[0]['temp']
        return timestamp, temp
    except (requests.RequestException, LookupError, TypeError) as error:
        logger.exception(error)
        return None, None 

def sql_temp_insert(timestamp, temp):
    conn = None
    cursor = None
    try:
       with connect(getenv("SQL_CONNECTION_STRING")) as conn:
            with conn.cursor() as cursor:
                cursor.execute(SQL_INSERT, [temp, timestamp])
                conn.commit()
                cursor.execute(SQL_QUERY)
                records = cursor.fetchall()
                for r in records:
                    print(f'{r.id} {r.temperature} {r.observed_at}')
    except (OperationalError, InternalError) as error:
        logger.exception(error)
    

def etl_run():
    timestamp, temp = get_current_temp()
    if timestamp is None or temp is None:
        logger.error('No data returned from weather api')
    else:
        sql_temp_insert(timestamp, temp)
        

def main() -> int:
    logger.info('Starting application and loading environment')
    load_dotenv()
    logger.debug('Instantiating Scheduler...')
    s = sched.scheduler(time.time, time.sleep)
    while True:
        logger.info('Schedule Delay for 10 Seconds.')
        s.enter(10, 1, etl_run) #10 seconds
        s.run()
        
    return 0

if __name__ == '__main__':
    sys.exit(main())