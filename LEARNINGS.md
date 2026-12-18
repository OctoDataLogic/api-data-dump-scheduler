# E(T)L Pipeline Learnings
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
