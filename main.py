import concurrent.futures
import logging
import sched
import sys
import time

import requests
from azure.identity import (
    AzureCliCredential,
    ChainedTokenCredential,
    ManagedIdentityCredential,
)
from mssql_python import InternalError, OperationalError, connect

from configs import load_all_configs

SQL_QUERY = """
SELECT *
FROM dbo.weather_observations
"""
# Testing origin change
SQL_INSERT = """
INSERT INTO dbo.weather_observations (temperature, observed_at)
OUTPUT INSERTED.temperature
Values(?,?)
"""

# TODO: create log folder if one doesn't exist

def az_cred_type(mode) -> ChainedTokenCredential | None:
    credential = None
    if mode == "dev":
        credential = ChainedTokenCredential(AzureCliCredential())
    elif mode == "prod":
        credential = ChainedTokenCredential(ManagedIdentityCredential())
    else:
        raise ValueError(
            f"{mode} is invalid. Therefore, no Azure credential type was selected. Check the MODE variable in .env"
        )

    return credential


def load_logger() -> logging.Logger:
    logger = logging.getLogger(__name__)
    logging.basicConfig(
        filename="./log/api-data-dump-scheduler.log",
        level=logging.DEBUG,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    return logger

def get_current_temp(
    lat, lon, measurement_units, weather_api_key,current_weather_url, logger
) -> tuple[int, float]:
    logger.debug("Start API Call")
    params = {
        "lat": lat,
        "lon": lon,
        "units": measurement_units,
        "appid": weather_api_key
    }
    try:
        logger.debug(f"Making get request to {current_weather_url}")
        r = requests.get(current_weather_url, params=params, timeout=5)
        r.raise_for_status()
        data = r.json()
        timestamp = data.get("data")[0]["dt"]
        temp = data.get("data")[0]["temp"]
        logger.debug("End API Call")
        return timestamp, temp
    except (requests.RequestException, LookupError, TypeError):
        logger.exception("Weather API GET failed")
        raise


def sql_temp_insert(timestamp, temp, sql_connection_string, credentials, logger):
    logger.debug("Start Insert")
    conn = None
    cursor = None
    try:
        with connect(
            connection_str=sql_connection_string, token_provider=credentials
        ) as conn:  
            with conn.cursor() as cursor:
                cursor.execute(SQL_INSERT, [temp, timestamp])
                conn.commit()
                logger.debug("End Insert")
                cursor.execute(SQL_QUERY)
                records = cursor.fetchall()
                for r in records:
                    print(f"{r.id} {r.temperature} {r.observed_at}")
    except (OperationalError, InternalError):
        logger.exception('Insert Failed')
        raise


def process_location(
    location, settings, credentials,  logger
):
    logger.debug(f'{location.name}found latitude of {location.lat} and longitude of {location.lon}')
    timestamp, temp = get_current_temp(
        location.lat,
        location.lon,
        settings.units,
        settings.appid,
        settings.current_weather_url,
        logger,
    )
    logger.debug("Insert Starting...")
    sql_temp_insert(timestamp, temp, settings.sql_connection_string, credentials, logger)


def etl_run(settings, credentials,  logger):
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        jobs = {
            executor.submit(
                process_location,
                location,
                settings,
                credentials,
                logger
            ): location
            for location in settings.locations
        }
        for job, location in jobs.items():
            try:
                job.result()
                logger.info(f"{location.name} written")
            except Exception: 
                logger.exception(f"{location.name} not written")

    print("Pipeline completed")


def main() -> int:
    logger = load_logger()
    try:
        logger.info("Starting application and loading environment")
        settings = load_all_configs()
        credentials = az_cred_type(settings.mode)
        logger.debug("Instantiating Scheduler...")
        s = sched.scheduler(time.time, time.sleep)
        logger.info("Schedule Delay for 10 Seconds.")
        logger.debug(settings.locations)
        s.enter(
            10,
            1,
            etl_run,
            argument=(
                settings,
                credentials,
                logger,
            ),
        )  # 10 seconds
        s.run()
        return 0
    except Exception:
        logger.exception("Pipeline Stopped!")
        return 1


if __name__ == "__main__":
    sys.exit(main())
