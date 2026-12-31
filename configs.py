import tomllib
from dataclasses import dataclass, field
from os import getenv

from dotenv import load_dotenv


@dataclass(frozen=True)
class Location:
    name: str
    lat: float
    lon: float

@dataclass(frozen=True)
class Configs:
    sql_connection_string: str = field(repr=False)
    appid: str = field(repr=False)
    mode: str
    current_weather_url: str
    units: str
    locations: list[Location]

def load_toml_config() -> dict:
    config = None
    with open("config.toml", "rb") as f:
        config = tomllib.load(f)
    return config

def load_all_configs() -> Configs:
    config = load_toml_config()
    load_dotenv()

    sql_connection_string = getenv('SQL_CONNECTION_STRING')
    if sql_connection_string == None or sql_connection_string == '':
        raise ValueError('The SQL_CONNECTION_STRING is missing')

    appid = getenv("APPID")
    if appid == None or appid == '':
        raise ValueError('The APPID is missing')
    
    mode = getenv("MODE")
    if mode != 'dev' and mode != 'prod':
        raise ValueError(f'MODE is value: {mode}. The mode is missing or an incorrect value')

    current_weather_url = config.get('end_points', {}).get('current_weather_url')
    if current_weather_url == None or current_weather_url == '':
        raise ValueError(f'current_weather_url is value: {current_weather_url}. The current_weather_url is missing or an incorrect value')

    units = config.get('additional_parameters', {}).get('units')
    if units == None or units == '':
        raise ValueError('The units are missing')

    #lang is skipped for now
    
    locations = config.get('location', {})
    checked_locations = []
    for location in locations:
        name = location.get('name')
        lat = location.get('coor',{}).get('lat')
        lon = location.get('coor',{}).get('lon')
        
        if name == None or name == '':
            raise ValueError(f'Received value for a location name of {name}. A name for each location is required')
        if lat == None or lat == '':
            raise ValueError(f'lat for {name} is missing.')
        if lon == None or lon == '':
            raise ValueError(f'lon for {name} is missing.')
        
        lat = float(location.get('coor',{}).get('lat'))
        lon = float(location.get('coor',{}).get('lon'))
        checked_locations.append(Location(name=name, lat=lat, lon=lon))

    configs = Configs(sql_connection_string=sql_connection_string,
             appid=appid,
             mode=mode,
             current_weather_url=current_weather_url,
             units=units,locations=checked_locations)
    
    return configs