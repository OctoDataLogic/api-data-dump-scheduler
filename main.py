import sys
import requests
from os import getenv
from dotenv import load_dotenv
from mssql_python import connect

APPID = '0fa198b44bc5b2ae2c0ae4a42d052579'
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


def get_current_temp() -> tuple[int, float]:
    payload = {'lat': LAT, 'lon': LON, 'appid': APPID}
    r = requests.get(CURRENT_WEATHER_URL, params=payload)
    data = r.json()
    timestamp = data.get('data')[0]['dt']
    temp = data.get('data')[0]['temp']
    return timestamp, temp

def main() -> int:
    timestamp, temp = get_current_temp()
    
    load_dotenv()
    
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
    
    return 0

if __name__ == '__main__':
    sys.exit(main())