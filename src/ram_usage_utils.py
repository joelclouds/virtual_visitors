import re
import os

MEM_INFO_PATH="/proc/meminfo"
_PAGE_SIZE = os.sysconf("SC_PAGE_SIZE")
FALLBACK_RAM_USAGE_VALUE_BYTES=150 * (1024**2)  # bytes

def extract_meminfo_kb():
    """
    Extracts a list of entries from Linux's "/proc/meminfo" with the first entry returned @ [0]
    """
    entries = []

    try:
        with open(MEM_INFO_PATH, "r") as mem_info:
            entries = re.findall(r"(\d+)", mem_info.read())
    except:
        logging.error(f"Could not access \"{MEM_INFO_PATH}\"", exc_info=1)
    finally:
        return list(map(int, entries))

def rss_pages(pid):
    """
    Return the extracted memory consumption of a specified process AS PAGES
    """
    with open(f"/proc/{pid}/statm") as f:
        return int(f.read().split()[1])

def total_rss_bytes(pid=None):
    """
    Return total RSS (bytes) for pid + its direct children.
    Stdlib-only, Linux-only.
    """
    if pid is None:
        pid = os.getpid() # current process

    total_pages = 0

    # self
    total_pages += rss_pages(pid)

    # children
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        try:
            with open(f"/proc/{entry}/stat") as f:
                ppid = int(f.read().split()[3])
            if ppid == pid:
                total_pages += rss_pages(entry)
        except (FileNotFoundError, PermissionError):
            logging.warning("Failed to access \"/proc/\" the default value of {FALLBACK_RAM_USAGE_VALUE_BYTES} kB will be used; Heres the full error if youneed it:\n {e}")
            return FALLBACK_RAM_USAGE_VALUE_BYTES

    return total_pages * _PAGE_SIZE
