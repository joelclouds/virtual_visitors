import sys
from src.schedule_utils import setup_logging, bg_task_handler, Monitor
from src.conn_utils import Proxy_manager
import threading
import random
import logging
import time

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options as Chrome_Options
    from selenium.webdriver.edge.options import Options as Edge_Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions
    from selenium.webdriver.support.wait import WebDriverWait
    from selenium.webdriver import ActionChains
except ModuleNotFoundError:
    logging.critical("Clearly, the venv has been tampered with. Delete the venv & rerun \"python3 setup.py\"")
    sys.exit(1)

class Visitor(object):
    next_visit_id = 1   # The order-of-arrival based id value assigned to the next Visitor to go active
    scheduled_count = 0 # How many Visitor(s) scheduled
    active_count = 0    # How many Visitors are still in active session
    click_count = 0     # Total combined num of clicks from all Visitors

    def __init__(self, **kwargs):
        self.webpage_url         = kwargs.get("webpage_url", None)
        self.delay               = float( kwargs.get("visit_delay_secs", 0) )
        self.lifetime            = float( kwargs.get("visit_duration_secs", 0) )
        self.headless_en         = kwargs.get("headless_en", True)
        self.proxy_en            = kwargs.get("proxy_en", False)
        self.proxy_ext_file_path = kwargs.get("proxy_ext_file_path", None)
        self.visit_id            = None
        self.ad_clicks           = 0

        bg_task_handler(self.delay, self.visit, ())
        Visitor.scheduled_count += 1

    def visit(self):
        self.visit_id = Visitor.next_visit_id

        with threading.Lock(): # Lock thread to avoid lost counter updates
            Visitor.active_count += 1
            Visitor.next_visit_id += 1

        self.drive_browser(
            browser_driver = random.choice([webdriver.Chrome, webdriver.Edge]),
        )

        with threading.Lock():
            Visitor.active_count -= 1

    def drive_browser(self, browser_driver):
        options = Chrome_Options() if browser_driver == webdriver.Chrome else Edge_Options()
        if self.headless_en:
            options.add_argument("--headless")
        if self.proxy_en:
            options.add_extension(self.proxy_ext_file_path)

        try:
            driver = browser_driver(options=options)
            wait   = WebDriverWait(driver, timeout=2)

            driver.get(self.webpage_url)

            paragraphs = driver.find_elements(By.TAG_NAME, "p")
            delays = self.generate_delays(len(paragraphs))

            for index, delay in enumerate(delays):
                ActionChains(driver).move_to_element(paragraphs[index]).perform()

                # make body element random click UnlIkeLy
                if random.betavariate(1, 2) > 0.5:
                    ActionChains(driver).click( driver.find_element(By.TAG_NAME, "body") ).perform()
                    self.ad_clicks += 1

                    with threading.Lock():
                        Visitor.click_count += 1

                self.lifetime -= delay

                time.sleep(delay)

            if self.lifetime > 0.0:
                time.sleep(self.lifetime)

            logging.info(f"\nVisitor no. : {self.visit_id} \nVisited {driver.title} \nads clicked: {self.ad_clicks}")

            driver.quit()
        except Exception as e:
            logging.error(f"Failed to drive the browser to the target url; here is the full error:\n {e}")

    def generate_delays(self, num_delays):
        # we'll divide the lifetime into this many randomly sized parts
        rand_ratios = []
        fraction = 0.0   # 0 % of self.lifetime has been allocated to any division @ this point

        for index in range(num_delays):
            untouched = 1.0 - fraction

            if (index < num_delays-1):
                # each picks skew is heavily dependent on untouched
                next_div = float(random.betavariate(index+1, num_delays-index)) * untouched
                rand_ratios.append(next_div)
                fraction += rand_ratios[index]
            else:
                rand_ratios.append(untouched)

        rand_delays = list(map(lambda x: x * self.lifetime, rand_ratios))

        logging.debug(f"\nVisitor no. : {self.visit_id} \nLifetime_secs : {self.lifetime} \nLifetime_splits : {num_delays} \nratios : {rand_ratios} \ndelays : {rand_delays} \nSum ratios: {sum(rand_ratios)} \nSum delays: {sum(rand_delays)}")

        return rand_delays

    def monitor(self, **kwargs):
        """
        Monitors class variables and logs any changes a customize-able number of times. This is not thread-safe.
        """
        buffer_name  = kwargs.get("buffer_name", None)
        max_restarts = kwargs.get("max_restarts", -1)
        log_level    = kwargs.get("log_level", None)

        if not buffer_name:
            logging.error("A valid buffer name must be provided")

        Monitor(
            buffer_name  = buffer_name,
#            alert       =
            max_restarts = max_restarts,
            log_level    = log_level
        )
