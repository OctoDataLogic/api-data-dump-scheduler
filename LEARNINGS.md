# E(T)L Pipeline Learnings

## December 30th, 2026
### Last 2 Nights' Learning ☕️
Where do I even begin on this one. I'm so tired! 

#### The importance of reviewing logic statments
Here's the code snippet and then I'll explain what I mean

```python
# configs.py
mode = getenv("MODE")
if mode != 'dev' or mode != 'prod':
    raise ValueError(f'MODE is value: {mode}. The mode is missing or an incorrect value') 
```
Notice how the logical operator "or" is between the 2 conditions checking for an invaild value for mode. After reviewing this, I realized that this doesn't do what I want at all. If mode is not dev or mode is not prod then raise the error doesn't make sense. It would evaluate to true in all the cases that I can think of. However, if I change this to "and", I know that if the value isn't dev and if it isn't prod, then throw the error. It's wise to test these cases to ensure what you wrote is what you intended the result to be.

#### Dictionary value access vs. Object value access
We'll get the easy one out of the way. An objects values are accesses with a dot. Example: location.name

On the other hand, Dictionary values can be accessed 2 ways and in some situations, one method is better than the other. First of all, why do I care? Well, if you want to use a .toml file for your configuration. Knowing how to access the values is important. Using brackets sometimes will throw a KeyError if the key must be there. Example, settings['location']. If settings doesn't have a location key, it will throw the KeyError. The other way is to try to access the key's value through the .get() method. If the key doesn't exist, this method will return None. You could then check if None was returned and handle that case however you'd like. It gives you more control.

Also, its a bit like C#. .get() is like ?, it gives me None instead of crashing.

One other thing, you can chain .get() together to get nested values, but you can do it this way to ensure you don't have a crash

```python
config.get('additional_parameters', {}).get('units')
```

This checks for the key additional_parameters, if it exists, it then checks for units and returns the unit's value. The second argument in the first .get() is the value that is returned if additional_parameters is not valid key. It'll exist as None gracefully if units is also not in there.

I want to be able to choose when something crashes and what the exeception says, so it can be handled properly compared to being at the mercy of a built in Exception. Its a better user experience. 

## December 28th, 2026
### Tonight's Learning ☕️
#### Ruff - You helped me with the fail fast principal
Installed the Ruff extension in VS Code to format my code easier. I wanted to adhere to PEP 8 as much as possible. There was a suggestion regarding not knowing if the SQL Connection String in .env is NONE or not. I learned that the fail fast principal applies here. It would be better to check in main these environment varibles and throw a ValueException if they are blank or null. This way the program will error out before it starts. Imagine making pancakes and not having flour. It would be better to know up front that you don't have it, so you don't start making them and become disappointed. If you know you don't have flour, you can plan to go shopping, not waste your time and make something else worthwhile.

## December 27th, 2026
### Last Night's Learning ☕️
The reason for why my Pipeline was taking so long was discovered. I didn't set anything up for the types of authentication that I'll be using with Azure. In the SQL Connection String I was Authentication=ActiveDirectoryDefault, so I was seeing it go through a lot of connection types that don't apply to this project. The following shaved a second off the pipeline excution with 3 cities. 

```python
#currently working on away to clean this up, but it does exclude the connection #types that I don't need to use during dev and prod. That is if its true that I'll be using ManagedIdentityCredential.
def az_cred_type(mode) -> DefaultAzureCredential | None:
    credential = None
    if (mode == 'dev'):
        credential = DefaultAzureCredential (
            exclude_environment_credential=True,
            exclude_workload_identity_credential=True,
            exclude_shared_token_cache_credential=True,
            exclude_visual_studio_code_credential=True,
            exclude_azure_powershell_credential=True,
            # exclude_azure_developer_cli_credential=True,
            exclude_broker_credential=True,
            exclude_managed_identity_credential=True
        )
    elif mode == 'prod':
        credential = DefaultAzureCredential (
                    exclude_environment_credential=True,
                    exclude_workload_identity_credential=True,
                    exclude_shared_token_cache_credential=True,
                    exclude_visual_studio_code_credential=True,
                    exclude_azure_powershell_credential=True,
                    exclude_azure_developer_cli_credential=True,
                    exclude_broker_credential=True,
                    # exclude_managed_identity_credential=True
                )
    return credential
```

Will be working on making this shorter when I refactor. I know there's another way I can manage this that is additive not subscractive. My tired brain got in the way on this one. I had a typo when I was debugging for the .env that I have. "MODE" was missing completely and then my getenv() call was spelled "mode". Hoping the sleep helps today. main() holds when the .env gets read, so needed to create the above function so I could pass the credential through each function to sql_temp_insert().

## December 25th, 2026
### Tonight's Learning ☕️

#### Overview
Merry Christmas! I've been slacking on writing these learnings, but tonight is a good one. I've decided to scale out the amount of cities that I want to pull data from to 20. Right now I've been testing with 3. I started off doing them synchronously with a loop, but have moved to async using the concurrent.futures module's class ThreadPoolExecutor. Futures are a like promises in javascript. Its like clame ticket for work that hasn't completed yet. 

I found a couple of good places to learn about how this works 
- https://towardsdev.com/whats-the-best-way-to-handle-concurrency-in-python-threadpoolexecutor-or-asyncio-85da1be58557
- https://docs.python.org/3/library/concurrent.futures.html#concurrent.futures.ThreadPoolExecutor

#### Multithreading explaination

In my code, I call it a job. Each city that I want to get and store the current weather is a job. First we'll talk about how I went from synchronous to asyncronous. 

```python
    #This is the code that I was using to have each cities data be looped through, weather api called and then inserted into SQL.
    for location in locations:
        logger.debug(location['name'], location['coor']['lat'], location['coor']['lon'])
        timestamp, temp = get_current_temp(location['coor']['lat'], location['coor']['lon'], current_weather_url, logger)
        if timestamp is None or temp is None:
            logger.error('No data returned from weather api')
        else:
            logger.debug('Insert Starting...')
            sql_temp_insert(timestamp, temp, logger)
```

The above was in my function called etl_run(). I've been using my function to execute the pipeline. Now that I wanted to change to async. The above had to be turned into its own function. This way each thread does the full ETL for each city from start to finish. If this was split up into API calls and SQL inserts, operations could be executed in the wrong order.

```python
# Now this will be fed to the ThreadPoolManager
def process_location(location, current_weather_url, logger):
    logger.debug(location['name'], location['coor']['lat'], location['coor']['lon'])
    timestamp, temp = get_current_temp(location['coor']['lat'], location['coor']['lon'], current_weather_url, logger)
    logger.debug('Insert Starting...')
    sql_temp_insert(timestamp, temp, logger) 
```

The following is how the etl_run() changed. It now completely manages the multithreading execution. Esentially, you create a context manager with the ThreadPoolExecuter and use the submit method to tell it what function, and parameters need to be added. I've used a list comprehension to pass all the locations. Currently, there's 3 locations, so 3 jobs where created. Then, a try catch block was created to show if the job was successful or not. There's some other places that I need to add the raise statement so the exception bubbles up to the except block here. Currently, I have one in get_current_temp() and I tested by updating the .toml file to have a bad coordinate. You have to loop through the items of the future(jobs) because we have many jobs, so this will apply to every location.

```python
def etl_run(locations, current_weather_url, logger):
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        jobs = {executor.submit(process_location,
                                    location, 
                                    current_weather_url, logger): 
                                    location for location in locations}
        for job, city in jobs.items():
            try:
                job.result()
                logger.info(f'{city['name']} written')
            except Exception as error:
                logger.error(f'{city["name"]}: {error}')
        
    print("Pipeline completed")
```
Absolutely, lovely learning experience. Now this is so much faster. Here's the numbers from what I measured when I was doing one city at a time. I don't understand why it took 2.3 seconds for all of them to be done. The start up time before having threads seems to be less. I thought it would only take .7 seconds to do them all. The more calls I do though, there will be more of and advantage, depending on how many workers I can have running at one time. Will need to investigate.

#### Timing for 3 cities

**Measured before threads, per city based on time stamps from log**

| Step | Time |
|---|---|
| API call | about 200 ms |
| Connection and insert | about 500 ms |
| **Total per city** | **about 700 ms** |

**My prediction**

| One at a time | With threads |
|---|---|
| 2,100 ms | 700 ms |

**Threaded run, connection and insert only**

| Measurement | Time |
|---|---|
| All 3 started | within 7 ms of each other |
| All 3 ended | within 6 ms of each other |
| Each one took | about 2.3 seconds |
| All 3 together took | about 2.3 seconds |
| One at a time (estimate, 3 x 2.3) | about 6.9 seconds |

いつもありがとうございます！

## December 17th, 2026

### Overview
ETL pipelines have become interesting to me because of an friend of mine explaining the need for data analytics, AI and machine learning in their organization. Before having a meeting with them later this week I wanted to see what the process was to take data from an API and insert it on to a SQL server hosted on Azure. Currently all this is doing is getting the current weather from OpenWeatherMap.org using their One Call API, capturing the timestamp and temperature, and inserting it into a sql table on Azure. Claude is helping me with this project; However, they've been instructed to give me source information first and ask me questions. I want to find the anwsers all myself so I truly learn what is happening.

### Current Plans
I've been reading how your can use an Azure Function to schedule database inserts using Python. It appears that I have written most of the code for it, but I need to adjust it to do so. As a stand alone application, I plan on adding a configuration file and multithreading.

### Tonight's Learning ☕️

#### Logging
- the logging library comes from the python standard library
- You have the ability to name the logger and its very important to do so because you have a way to find out where the log came from more easily. There's also Azure logs that are written to the log, so this is a way to tell them apart.
    
    ```python
    #The name changes depending on if you are running code in the main script or an imported one
    logger = logging.getLogger(__name__)
    ```

- https://docs.python.org/3/library/logging.html
- Logging levels are very similar to how they work in C#
- The basic configuration allows you to set the where the log will be written, log level, format of the message,format of the data etc. 
 
    ```python
    logging.basicConfig(filename='./log/myapp.log', 
                        level=logging.DEBUG, 
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        datefmt="%Y-%m-%d %H:%M:%S",)
    #Example of a log
    logger.info('Starting application and loading environment')
    #2026-12-17 21:34:08 INFO __main__: Starting application and loading environment
    ```

Good night,
Tyler
