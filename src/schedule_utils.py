import os, logging
import sys
import time
import threading

bg_threads = []

def setup_logging():
    """
    Sets up 3 logging streams stderr, a detailed debug logfile, and a general logfile with less clutter.
    """

    LOG_DIR="logs"

    if not os.path.isdir(LOG_DIR):
        os.mkdir(LOG_DIR)

    log_format = logging.Formatter(fmt="-"*30 + "%(asctime)s" + "-"*30 + "\n %(levelname)8s <%(filename)30s:%(lineno)d>: %(message)s\n\n")

    terminal_log_fptr = logging.StreamHandler(sys.stderr)
    debug_log_fptr = logging.FileHandler(filename=f"{LOG_DIR}/debug.log", mode="w")
    general_log_fptr = logging.FileHandler(filename=f"{LOG_DIR}/general.log", mode="w")

    terminal_log_fptr.setFormatter(log_format)
    debug_log_fptr.setFormatter(log_format)
    general_log_fptr.setFormatter(log_format)

    terminal_log_fptr.setLevel(logging.INFO)
    debug_log_fptr.setLevel(logging.DEBUG)
    general_log_fptr.setLevel(logging.INFO)

#    add log fptrs to the "root" logger
    logging.getLogger().setLevel(logging.DEBUG)
    logging.getLogger().addHandler(terminal_log_fptr)
    logging.getLogger().addHandler(debug_log_fptr)
    logging.getLogger().addHandler(general_log_fptr)

def task_after (secs_delay, func_ptr, func_args):
    """
    Handles a task as a background process after the specified delay.
    """
    time.sleep(secs_delay)
    logging.debug(f"Func {func_ptr.__name__}; will execute now; @ {time.ctime()}")
    try:
        func_ptr(*func_args)
    except:
        logging.error(f"Error in {func_ptr.__name__}: \n", exc_info=1)

def bg_task_handler (secs_delay, func_ptr, func_args):
    """
    Concurrently handle a task as a background process after the specified delay
    """
    logging.debug(f"Func {func_ptr.__name__}; will execute in {secs_delay} secs; @ {time.ctime(time.time() + secs_delay)}")
    thread = threading.Thread(group=None, target=task_after, args=(secs_delay, func_ptr, func_args))
    thread.daemon = False # each bot MUST be allowed to cleanup after itself else we'll waste RAM
    thread.start()
    bg_threads.append(thread)

def cleanup():
    """
    Terminates the main thread  AND itself (the cleanup thread - if its in a separate thread too) after all OTHER threads are idle
    """
    for t in bg_threads:
        if t is not threading.current_thread():
            t.join()
    os._exit(0)  # ps kill


class Monitor:
    """
    Monitors variables and logs any changes a customize-able number of times. This is not thread-safe.
    """
    def __init__(self, **kwargs):
        self.buffer_name   = kwargs.get("buffer_name", "")
        self.val_1         = globals()[self.buffer_name]
        self.val_2         = None
        self.alert         = kwargs.get("alert", f"{self.buffer_name} has changed ... '{self.val_1} : {type(self.val_1)}' -> '{self.val_2} : {type(self.val_2)}'")
        self.max_restarts  = kwargs.get("max_restarts", -1)
        self.log_level     = kwargs.get("log_level", None)

        self.restart_count = self.max_restarts
        self.temp_val      = self.val_1

        logging.debug(f"Watching {self.buffer_name} "+"indefinitely"*self.restart_count.__eq__(-1))
        bg_task_handler(secs_delay=0, func_ptr=self.monitor, args=())

    def monitor(self):
        if self.restart_count > 0:
            self.restart_count -= 1

        while self.val_1 == self.temp_val:
            self.val_1 = globals()[self.buffer_name]

        self.val_2    = self.val_1
        self.temp_val = self.val_1

        if (self.log_level == logging.DEBUG): # == 10
            logging.debug(f"{self.alert}")
        elif (self.log_level == logging.INFO): # == 20
            logging.info(f"{self.alert}")
        elif (self.log_level == logging.WARNING): # == 30
            logging.warning(f"{self.alert}")
        elif (self.log_level == logging.ERROR): # == 40
            logging.error(f"{self.alert}")
        elif (self.log_level == logging.CRITICAL): # == 50
            logging.critical(f"{self.alert}")
        else:
            print(f"{self.alert}")

        if abs(self.restart_count) > 0: # abs used. now -1 works infinitely :)
            self.monitor()

