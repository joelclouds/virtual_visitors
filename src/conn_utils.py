import socket
import logging
import json
import urllib
import gzip
import zlib as deflate
import zipfile

PROXY_FILE_PATH = "config/.proxies.json"
SECRETS_FILE_PATH = "config/.secrets.json"

def is_online():
    try:
        #"Ping" Google
        socket.create_connection(("8.8.8.8", 53), timeout=2)
        return True
    except:
        try:
            # "Ping" Cloudflare
            socket.create_connection(("1.1.1.1", 53), timeout=2)
            return True
        except:
            try:
                # "Ping" Quad9
                socket.create_connection(("9.9.9.9", 53), timeout=2)
                return True
            except:
                return False

class Proxy:
    def __init__(self, provider="", proxy_address="", port="", username="", password=""):
        self.provider = provider
        self.proxy_address = proxy_address
        self.port = int(port)
        self.username = username
        self.password = password
        self.is_valid = False

    def __repr__(self):
        auth = f"{self.username}:{self.password}@" if self.needs_auth() else ""

        return f"http://{auth}{self.proxy_address}:{self.port}"

    def info(self):
        """
        Returns a more structured version of info about self than repr
        """
        return {
            "provider"      : self.provider,
            "proxy_address" : self.proxy_address,
            "port"          : self.port,
            "username"      : self.username,
            "password"      : self.password,
            "valid"         : self.is_valid,
            "needs_auth"    : self.needs_auth()
        }

    def valid(self):
        """
        Returns the validity of the proxy for internet access AFTER testing.
        """
        try:
            # Set up proxy with authentication
            proxy = urllib.request.ProxyHandler({'http': self.__repr__(), 'https': self.__repr__()})
            auth = urllib.request.HTTPBasicAuthHandler()
            opener = urllib.request.build_opener(proxy, auth, urllib.request.HTTPHandler)
            urllib.request.install_opener(opener)

            # Make a request through the proxy
            with urllib.request.urlopen('https://google.com', timeout=15) as conn:
                assert conn.status == 200
            self.is_valid = True
        except:
            logging.debug("Proxy \"{self}\" validation failed, Here is why:", exc_info=1)
            self.is_valid = False
        finally:
            return self.is_valid

    def needs_auth(self):
        """
        Returns True if the proxy has the characteristics of an authenticated proxy; else False
        """
        return len(self.username+self.password) > 0

    def generate_extension(self):
        """
        Generates a proxy extension for loading upon selenium webdriver creation;
        returns the "path/to/extension.zip" for said extension
        """
        manifest_json = """{
  "name": "Proxy Setter",
  "version": "1.0.0",
  "manifest_version": 3,

  "permissions": [
    "proxy",
    "storage",
    "webRequest",
    "webRequestAuthProvider"
  ],

  "host_permissions": [
    "<all_urls>"
  ],

  "background": {
    "service_worker": "background.js"
  }
}

"""

        background_js = """const config = {
    mode: "fixed_servers",
    rules: {
        singleProxy: {
            scheme: "http",
            host: "%s",
            port: %s
        },
        bypassList: ["localhost"]
    }
};

chrome.proxy.settings.set(
    { value: config, scope: "regular" },
    () => {}
);

chrome.webRequest.onAuthRequired.addListener(
    (details) => ({
        authCredentials: {
            username: "%s",
            password: "%s"
        }
    }),
    { urls: ["<all_urls>"] },
    ["blocking"]
);

""" % (self.proxy_address, self.port, self.username, self.password)

        extension_file_path = f".proxy_{self.proxy_address}_extension.zip"

        with zipfile.ZipFile(extension_file_path, 'w') as extension_fptr:
            extension_fptr.writestr("manifest.json", manifest_json)
            extension_fptr.writestr("background.js", background_js)

        return extension_file_path

class Proxy_manager():
    proxies = []
    supported_providers = ['webshare', 'geonix']

    def __init__(self):
        try:
            self.read_from_disk()
            assert len(type(self).proxies) > 0
        except:
            self.fetch()

    def fetch(self):
        """
        Fetches proxies from xtrnal APIs; API's supported: Webshare's API, Geonix (Unofficial API),
        """
        with open(SECRETS_FILE_PATH, "r") as secrets_fptr:
            secrets = json.load(secrets_fptr)

        WEBSHARE_PROXY_API_KEY = secrets.get("webshare_proxy_api_key", None)

        if WEBSHARE_PROXY_API_KEY == None or WEBSHARE_PROXY_API_KEY == "PLACEHOLDER_API_KEY":
            logging.critical(f"Invalid API Key \"{WEBSHARE_PROXY_API_KEY}\" was read from \"{SECRETS_FILE_PATH}\"")
            logging.critical("Please login to your account @ https://dashboard.webshare.io/userapi/keys and get your API key from there")
            return 1

        request =   urllib.request.Request(
                        url     = "https://proxy.webshare.io/api/v2/proxy/config",
                        headers = {"Authorization": WEBSHARE_PROXY_API_KEY},
                        data    = None
                    )

        with urllib.request.urlopen(request, timeout=3) as response:
            if response.headers.get("Content-Encoding") == "gzip":
                webpage = gzip.decompress(response.read()).decode("utf-8")
            elif response.headers.get("Content-Encoding") == "deflate":
                webpage = deflate.decompress(response.read()).decode("utf-8")
            else: # uncompressed bytes
                webpage = response.read().decode("utf-8")

            if response.status != 200:
                logging.critical("Failed to scrape a fresh list of proxies")
                return 1

        webshare_response = json.loads(webpage)
        webshare_download_token = webshare_response.get("proxy_list_download_token", None)

        request =   urllib.request.Request(
                        url     = f"https://proxy.webshare.io/api/v2/proxy/list/download/{webshare_download_token}/-/any/username/direct/-/",
                        headers = {"Authorization": WEBSHARE_PROXY_API_KEY},
                        data    = None
                    )

        with urllib.request.urlopen(request, timeout=3) as response:
            if response.headers.get("Content-Encoding") == "gzip":
                webpage = gzip.decompress(response.read()).decode("utf-8")
            elif response.headers.get("Content-Encoding") == "deflate":
                webpage = deflate.decompress(response.read()).decode("utf-8")
            else: # uncompressed bytes
                webpage = response.read().decode("utf-8")

            if response.status != 200:
                logging.critical("Failed to scrape a fresh list of proxies")
                return 1

        webshare_proxy_list = webpage.split("\r\n")

        # rm blank entry caused by trailing blank line
        webshare_proxy_list = [x for x in webshare_proxy_list if x != ""]

        webshare_proxy_objects =    list(
                                        map(
                                            lambda x: Proxy("webshare", *x.split(":")),
                                            webshare_proxy_list
                                        )
                                    )

        webshare_proxy_objects = self.validate_bulk(webshare_proxy_objects)

        type(self).proxies.extend(webshare_proxy_objects)
        self.write_to_disk()

    def validate_bulk(self, proxy_objects:list):
        """
        Given a list of Proxy objects, validate them with log updates;
        Return the valid Proxy Objects.
        """
        info = {
            'count': 0,
            'valid_proxy_count': 0,
            'proxies': proxy_objects,
            'valid_proxies': [],
            'counter_lock': Lock()
        }

        def validate_worker(proxy, args:dict):
            if proxy.valid():
                with args['counter_lock']:
                    args['valid_proxy_count'] += 1

                args['valid_proxies'].append(proxy)

            with args['counter_lock']:
                args['count'] += 1

            sys.stdout.write(f"\rValidated {args['count']}/{len(args['proxies'])} '{proxy.provider}' proxies; {args['valid_proxy_count']} valid.")

        threads = [Thread(target=validate_worker, args=(proxy, info), daemon=True) for proxy in proxy_objects]

        [thread.start() for thread in threads]
        [thread.join() for thread in threads]
        sys.stdout.write("\r")

        return info['valid_proxies']

    def write_to_disk(self):
        with open(PROXY_FILE_PATH, "w") as proxies_fptr:
            proxies_info_list = list(
                                    map(
                                        lambda x: x.info(),
                                        type(self).proxies
                                    )
                                )
            json.dump({"proxies" : proxies_info_list}, proxies_fptr, sort_keys=False, indent=4)

    def read_from_disk(self):
        with open(PROXY_FILE_PATH, "r") as proxies_fptr:
            proxies_info_list = json.load(proxies_fptr).get("proxies", [])

        if not len(proxies_info_list) > 0:
            logging.warning(f"No \"proxies\" were retrieved from disk, check that the \"{PROXY_FILE_PATH}\" has a key called \"proxies\"")

        type(self).proxies = list(
                                    map(
                                        lambda proxy_info:
                                        Proxy(
                                            provider      = proxy_info.get("provider", ""),
                                            proxy_address = proxy_info.get("proxy_address", ""),
                                            port          = proxy_info.get("port", ""),
                                            username      = proxy_info.get("username", ""),
                                            password      = proxy_info.get("password", "")
                                        ),
                                        proxies_info_list
                                    )
                                )

    def next(self):
        self.read_from_disk()
        type(self).proxies = [*type(self).proxies[1:], type(self).proxies[0]]
        self.write_to_disk()

        return type(self).proxies[-1]
