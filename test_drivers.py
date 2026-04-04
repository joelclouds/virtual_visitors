#!./venv/bin/python3
import os
import logging
import sys
import time
from src.ram_usage_utils import total_rss_bytes
import json

LOG_DIR="logs"
CONFIG_DIR="config"
CONFIG_FILE_PATH=f"{CONFIG_DIR}/config.json"

for DIR in [LOG_DIR, CONFIG_DIR]:
    if not os.path.isdir(DIR):
        os.mkdir(DIR)

if not os.path.isfile(CONFIG_FILE_PATH):
    logging.critical("Rerun \"python3 setup.py\" to recreate the corrupted configuration file @ \"{CONFIG_FILE_PATH}\"")
    sys.exit(1)

# Logging setup
log_format = logging.Formatter(fmt="-"*30 + "%(asctime)s" + "-"*30 + "\n %(levelname)8s <%(filename)30s:%(lineno)d>: %(message)s\n\n")

terminal_log_fptr = logging.StreamHandler(sys.stderr)
test_drivers_log_fptr = logging.FileHandler(filename=f"{LOG_DIR}/test_drivers.log", mode="w")

terminal_log_fptr.setFormatter(log_format)
test_drivers_log_fptr.setFormatter(log_format)

terminal_log_fptr.setLevel(logging.INFO)
test_drivers_log_fptr.setLevel(logging.DEBUG)

#    add log fptrs to the "root" logger
logging.getLogger().setLevel(logging.DEBUG)
logging.getLogger().addHandler(terminal_log_fptr)
logging.getLogger().addHandler(test_drivers_log_fptr)

# Selenium webdriver test runs
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options as Chrome_Options
    from selenium.webdriver.edge.options import Options as Edge_Options
except ModuleNotFoundError:
    logging.critical("Clearly, the venv has been tampered with. Delete the venv & rerun \"python3 setup.py\"")
    sys.exit(1)

ram_usage_samples_bytes = []

for browser_driver in [webdriver.Chrome , webdriver.Edge]:
    try:
        logging.info(f"{browser_driver} test started")
        options = Chrome_Options() if browser_driver == webdriver.Chrome else Edge_Options()
        options.add_argument("--headless")

        driver = browser_driver(options=options)

        ram_usage_samples_bytes.append(total_rss_bytes())

        for url in ["https://www.selenium.dev/", "https://www.google.com/"]:
            ram_usage_samples_bytes.append(total_rss_bytes())
            driver.get(url)
            ram_usage_samples_bytes.append(total_rss_bytes())
            print(f"Visited \"{driver.title}\"")
            time.sleep(3)

        ram_usage_samples_bytes.append(total_rss_bytes())
        driver.quit()
        ram_usage_samples_bytes.append(total_rss_bytes())
    except Exception as e:
        logging.info("snap installed browsers impose debilitatiing restrictions. Try removing any such browsers")
        logging.critical(f"{browser_driver} test failed. Here's why: \n{e}", exc_info=1)

logging.debug(f"Ram usage samples in bytes: {ram_usage_samples_bytes}")
logging.info(f"Peak Ram usage from last test: {max(ram_usage_samples_bytes)},  {max(ram_usage_samples_bytes)/(1024**2):.2f}MB")


# Update configuration file with the peak ram usage recorded
try:
    with open(CONFIG_FILE_PATH, "r") as config_fptr:
        config = json.load(config_fptr)

        config.update({"peak_ram_usage_bytes": max(ram_usage_samples_bytes)})

    with open(CONFIG_FILE_PATH, "w") as config_fptr:
        json.dump(config, config_fptr, sort_keys=False, indent=4)
except Exception as e:
    logging.critical(f"Rerun \"python3 setup.py\" to recreate the corrupted \"config.json\"\n{e}", exc_info=1)
    sys.exit(1)
