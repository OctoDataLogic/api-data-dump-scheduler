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



def get_current_weather() -> dict:
    payload = {'lat': LAT, 'lon': LON, 'appid': APPID}
    r = requests.get(CURRENT_WEATHER_URL, params=payload)
    return r.json()

def main() -> int:
    response = get_current_weather()

    load_dotenv()
    conn = connect(getenv("SQL_CONNECTION_STRING"))
    cursor = conn.cursor()
    cursor.execute(SQL_QUERY)
    records = cursor.fetchall()
    for r in records:
        print(f'{r.Id} {r.TimeStamp} {r.Temperature}')
    return 0

if __name__ == '__main__':
    sys.exit(main())