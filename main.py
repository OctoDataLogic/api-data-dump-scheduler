import sys
from os import getenv
import logging
import requests
import sched
import time
from dotenv import load_dotenv
from mssql_python import connect

CURRENT_WEATHER_URL = 'https://api.openweathermap.org/data/4.0/onecall/current'
LAT = '44.2428'
LON = '-88.35928'

SQL_QUERY = """
SELECT *
FROM dbo.TemperatureOverTime
"""

SQL_INSERT = """
INSERT INTO dbo.TemperatureOvertime (TimeStamp, Temperature)
OUTPUT INSERTED.Temperature
Values(?,?)
"""

logger = logging.getLogger(__name__)

def get_current_temp() -> tuple[int, float]:
    payload = {'lat': LAT, 'lon': LON, 'appid': getenv('APPID')}
    try:
        r = requests.get(CURRENT_WEATHER_URL, params=payload, timeout=5)
        r.raise_for_status()
        data = r.json()
        timestamp = data.get('data')[0]['dt']
        temp = data.get('data')[0]['temp']
    except requests.HTTPError as error:
        #print(r)
        print(error)
    
    
    return timestamp, temp

def sql_temp_insert(timestamp, temp):
    conn = connect(getenv("SQL_CONNECTION_STRING"))
    cursor = conn.cursor()
    cursor.execute(SQL_INSERT, [timestamp, temp])
    conn.commit()
    cursor.execute(SQL_QUERY)
    records = cursor.fetchall()
    for r in records:
        print(f'{r.Id} {r.TimeStamp} {r.Temperature}')
    cursor.close()
    conn.close()

def etl_run():
    timestamp, temp = get_current_temp()
    sql_temp_insert(timestamp, temp)

def main() -> int:
    logging.basicConfig(filename='./log/myapp.log', 
                        level=logging.DEBUG, 
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        datefmt="%Y-%m-%d %H:%M:%S",)
    
    logging.info('Starting application and loading envirionment')
    load_dotenv()
    logging.debug('Instantiating Scheduler...')
    s = sched.scheduler(time.time, time.sleep)
    while True:
        logging.info('Schedule Delay for 10 Seconds.')
        s.enter(10, 1, etl_run) #10 seconds
        s.run()
        
    return 0

if __name__ == '__main__':
    sys.exit(main())