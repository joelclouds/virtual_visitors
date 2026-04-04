from src.conn_utils import is_online
import os
import logging, sys
import venv
import subprocess
import json

if not is_online():
    print("\n"*5 + "\tInternet connection REQUIRED ... Script will exit now" + "\n"*5)
    sys.exit(1)

LOG_DIR="logs"
CONFIG_DIR="config"
CONFIG_FILE_PATH=f"{CONFIG_DIR}/config.json"
SECRETS_FILE_PATH=f"{CONFIG_DIR}/.secrets.json"
MINUTE=60
DAY= 24 * (60 * MINUTE)

for DIR in [LOG_DIR, CONFIG_DIR]:
    if not os.path.isdir(DIR):
        os.mkdir(DIR)

log_format = logging.Formatter(fmt="-"*30 + "%(asctime)s" + "-"*30 + "\n %(levelname)8s <%(filename)30s:%(lineno)d>: %(message)s\n\n")

terminal_log_fptr = logging.StreamHandler(sys.stderr)
setup_log_fptr = logging.FileHandler(filename=f"{LOG_DIR}/setup.log", mode="w")

terminal_log_fptr.setFormatter(log_format)
setup_log_fptr.setFormatter(log_format)

terminal_log_fptr.setLevel(logging.INFO)
setup_log_fptr.setLevel(logging.DEBUG)

#add log fptrs to the "root" logger
logging.getLogger().setLevel(logging.DEBUG)
logging.getLogger().addHandler(terminal_log_fptr)
logging.getLogger().addHandler(setup_log_fptr)

OS = os.uname().sysname
VENV="venv"

logging.info(f"Detected OS: {OS}")

if OS == "Linux":
    PYTHON=f"{VENV}/bin/python"
elif OS == "Windows":
    logging.critical(f"Warning, this version of the tool does not yet fully support {OS} OS. Contact joelclouds@gmail.com")
    PYTHON=f"{VENV}\Scripts\python"
else:
    logging.critical(f"Sorry, this version of the tool does not yet support {OS} OS. Contact joelclouds@gmail.com")
    exit(1)

if not os.path.isdir(VENV):
    logging.info(f"Creating virtual environment \"{VENV}\"")
    venv.create("venv", with_pip=True)
else:
    logging.debug(f"Skipped creation of virtual environment since a folder named \"{VENV}\" already exists.")

logging.info("Installing dependencies...")
subprocess.check_call([PYTHON, "-m", "pip", "install", "-r", "requirements.txt"])
logging.debug("Installed all dependencies from requirements.txt")

logging.info(f"(Re)creating default configuration file @ \"{CONFIG_FILE_PATH}\"")
config = {
    "min_visit_duration_secs": 20,
    "max_visit_duration_secs": 180,
    "max_active_visitors": 2,

    "ram_//": "ram_budget_fraction: The tool will NEVER exceed {TOTAL_PC_RAM * ram_budget_fraction} GB. Regardless of how much RAM may be available",
    "ram_budget_fraction": 0.3,

    "//": "DON'T CHANGE THESE VALUES WITHOUT VERY CAREFUL CONSIDERATION",

    "//": "scheduler_interval_secs: The time between each scheduling window",
    "scheduler_interval_secs": 10 * MINUTE,

    "//": "scheduler_lifetime_secs: The time after which the scheduler will terminate itself",
    "scheduler_lifetime_secs": DAY,

    "//": "headless_en: If true browser GUI is disabled",
    "headless_en": True,

    "//": "proxy_en: If true IP rotation is enabled",
    "proxy_en": True
}

with open(CONFIG_FILE_PATH, "w") as config_fptr:
    json.dump(config, config_fptr, sort_keys=False, indent=4)

logging.info(f"Created default configuration file @ \"{CONFIG_FILE_PATH}\"")

logging.info(f"(Re)creating default (unfilled) secrets file @ \"{SECRETS_FILE_PATH}\"")

secrets = {
    "//": "Please login to your account @ https://dashboard.webshare.io/userapi/keys and get your API key from there",
    "webshare_proxy_api_key": "PLACEHOLDER_API_KEY",
    "//": "Please login to your account @ https://geonix.com/personal/api/ and get your API key from there",
    "geonix_proxy_api_key": "PLACEHOLDER_API_KEY"
}

with open(SECRETS_FILE_PATH, "w") as secrets_fptr:
    json.dump(secrets, secrets_fptr, sort_keys=False, indent=4)

logging.info(f"Created default (unfilled) secrets file @ \"{SECRETS_FILE_PATH}\"")

logging.info("Testing Selenium webdrivers... A fast internet connection is needed")
subprocess.check_call(["./test_drivers.py"])

logging.info("Setup Completed")

