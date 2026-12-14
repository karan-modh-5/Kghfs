import os
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler
from threading import Thread
import zipfile
import argparse
from collections import defaultdict
from packaging.version import Version
import re
try:
    import requests
except ModuleNotFoundError:
    print("The 'requests' library is not installed. Please install it using the following command:") 
    print("pip install requests") 
    exit(1)
try:
    from tqdm import tqdm
except ModuleNotFoundError:
    print("The 'tqdm' library is not installed. Please install it using the following command:") 
    print("pip install tqdm") 
    exit(1)

version_of_script = "1.1.1" # Version of the script

# Global variables
firmware_dir = "Firmware"
script_directory = os.getcwd()  # Get the current script directory
firmware_folder_path = os.path.join(script_directory, firmware_dir)  # Include firmware folder in the path
local_firmware_version_dict = {}
HTTP_PORT = 80
model_to_regex = {"GHP610":"GHP6xx","GHP610W":"GHP6xx","GHP611":"GHP6xx","GHP611W":"GHP6xx","GHP620":"GHP6xx","GHP620W":"GHP6xx","GHP621":"GHP6xx","GHP621W":"GHP6xx","GHP630":"GHP63x","GHP630W":"GHP63x","GHP631":"GHP63x","GHP631W":"GHP63x","GRP2601":"GRP260x","GRP2601P":"GRP260x","GRP2601W":"GRP260x","GRP2602":"GRP260x","GRP2602G":"GRP260x","GRP2602P":"GRP260x","GRP2602W":"GRP260x","GRP2603":"GRP260x","GRP2603P":"GRP260x","GRP2604":"GRP260x","GRP2604P":"GRP260x","GRP2612":"GRP261x","GRP2612G":"GRP261x","GRP2612P":"GRP261x","GRP2612W":"GRP261x","GRP2613":"GRP261x","GRP2614":"GRP261x","GRP2615":"GRP261x","GRP2616":"GRP261x","GXP1610":"GXP16xx","GXP1615":"GXP16xx","WP810":"WP810_WP822_WP825","WP816":"WP8x6","WP820":"WP820","WP822":"WP810_WP822_WP825","WP825":"WP810_WP822_WP825","WP826":"WP8x6","GWN700X":"GWN700x","GWN7001":"GWN700x","GWN7002":"GWN700x","GWN7003":"GWN700x","GWN7052":"GWN7052","GWN7052F":"GWN7052F","GWN7062":"GWN7062","GWN7602":"GWN7602","GWN7603":"GWN7603","GWN7604":"GWN7604","GWN7605":"GWN7605","GWN7605LR":"GWN7605","GWN7615":"GWN7615","GWN7624":"GWN7624","GWN7625":"GWN7625","GWN7630":"GWN7630","GWN7630LR":"GWN7630","GWN7660":"GWN7660","GWN7660LR":"GWN7660","GWN7660E":"GWN7660E","GWN7660ELR":"GWN7660ELR","GWN7661":"GWN7661","GWN7661E":"GWN7661E","GWN7662":"GWN7662","GWN7664":"GWN7664","GWN7664LR":"GWN7664","GWN7664E":"GWN7664E","GWN7664ELR":"GWN7664E","GWN7665":"GWN7665","GWN7806":"GWN7806","GWN7801":"GWN780x","GWN7801P":"GWN780x","GWN7802":"GWN780x","GWN7802P":"GWN780x","GWN7803":"GWN780x","GWN7803P":"GWN780x","GWN7816":"GWN7816","GWN7811":"GWN781x","GWN7811P":"GWN781x","GWN7812":"GWN781x","GWN7812P":"GWN781x","GWN7813":"GWN781x","GWN7813P":"GWN781x","GWN7830":"GWN7830","GWN7831":"GWN7831","GWN7832":"GWN7832","GWN7710R":"GWN771x","GWN7711":"GWN771x","GWN7711P":"GWN771x","UCM6301":"UCM6301_6302","UCM6302":"UCM6301_6302","UCM6304":"UCM6304_6308","UCM6308":"UCM6304_6308","UCM6300A":"UCM6300A_6302A","UCM6302A":"UCM6300A_6302A","UCM6304A":"UCM6304A","UCM6308A":"UCM6308A","HT841":"HT8x1","HT881":"HT8x1","HT801":"HT801","HT802":"HT802","HT812":"HT812","HT814":"HT814","HT818":"HT818","HT813":"HT813","HT801V2":"HT80xV2","HT802V2":"HT80xV2","HT812V2":"HT81xV2","HT814V2":"HT81xV2","HT818V2":"HT81xV2","GRP2610":"GRP261x","GRP2610P":"GRP261x","GRP2624":"GRP261x","GRP2634":"GRP261x","GRP2636":"GRP261x","GRP2650":"GRP261x","GRP2670":"GRP261x"}

# Argument parser setup for command-line inputs
parser = argparse.ArgumentParser(description="Grandstream HTTP Firmware Server")
parser.add_argument("-v", action="store_true", help="Print version info")
parser.add_argument("-U", "--update", action="store_true", help="Check for latest version")
parser.add_argument("-V", "--verbose", action="store_true", help="Enable verbose mode")

# Parse the command-line arguments
args = parser.parse_args()

# Handle version argument
if args.v:
    print("\nkgzcaps version: {}".format(version_of_script))
    sys.exit(0)

# Verbose flag
VERBOSE_MODE = args.verbose

def log_verbose(message):
    """Print verbose messages if verbose mode is enabled."""
    if VERBOSE_MODE:
        print(f"[VERBOSE] {message}")

def remove_duplicates(input_list):
    seen = set()
    result = []
    for item in input_list:
        if item not in seen:
            result.append(item)
            seen.add(item)
    return result

def get_latest_firmware_version_dict():
    grandstream_firmware_url = 'https://www.grandstream.com/support/firmware'
    grandstream_firmware_url_for_ucm = 'https://www.grandstream.com/support/firmware/ucm6300-official-firmware'
    try:
        response = requests.get(grandstream_firmware_url)
        ucm_link_response = requests.get(grandstream_firmware_url_for_ucm)
    except:
        print("Can't reach to online firmware server.")
        exit(1)

    data = response.text + ucm_link_response.text

    i = 0
    while True:
        if i == 0:
            data_1 = data.split("\"")
            data_2 = [h for h in data_1 if h.startswith("https://firmware.grandstream.com/Release_")]
            data_3 = [h for h in data_2 if not h.startswith("https://firmware.grandstream.com/Release_Note")]
            data_4 = remove_duplicates(data_3)
            
            info_dict = defaultdict(list)
            for url in data_4:
                filename = url.split("Release_")[1]
                model = filename.split("_1")[0]
                filename = url
                filename = filename.split("_")[-1]
                version = filename.split(".")[0] + '.' + filename.split(".")[1] + '.' + filename.split(".")[2] + '.' + filename.split(".")[3] 
                info_dict[model].append([version])
            i = 1
            break
    return info_dict, data_4

def get_local_firmware_version_dict():
    info_dict = defaultdict(list)
    pattern = r"Release_([\w\d]+)_([\d]+\.[\d]+\.[\d]+\.[\d]+)"  # Regex for "Release_MODEL_VERSION"
    
    local_folders_path = []
    for local_folder in os.listdir(firmware_folder_path):  # Loop through items in the directory
        local_folders_path.append(os.path.join(firmware_folder_path, local_folder))  

    for local_folder_path in local_folders_path:
        
        if os.path.isdir(local_folder_path):  # Ensure it's a folder, not a file
            match = re.search(pattern, local_folder_path)
            if match:
                log_verbose("Match: " + str(match.group(0)))
                model = match.group(1)  # Extract model
                version = match.group(2)  # Extract version
                info_dict[model].append([version])

    return info_dict

class ConfigFileHandler(SimpleHTTPRequestHandler):
    """Serve firmware files dynamically based on device requests."""

    def do_GET(self):
        try:
            # Extract requested filename from the URL path
            requested_file = self.path.strip("/").rstrip("/")
            log_verbose(f"Requested path: {self.path}")
            log_verbose(f"Normalized path: {requested_file}")

            if requested_file.endswith(".bin"):
                # Read headers to get the User-Agent
                user_agent = self.headers.get("User-Agent", "")
                log_verbose(f"User-Agent: {user_agent}")

                # Extract model name from User-Agent
                model_name = self.extract_model_from_user_agent(user_agent)
                log_verbose(f"Extracted Model: {model_name}")

                if not model_name:
                    log_verbose("Model not found in User-Agent. Returning 400 Bad Request.")
                    self.send_error(400, "Model name not found in User-Agent")
                    return

                user_agent_model_regex_file_name = model_to_regex[model_name.upper()]
                # local_firmware_version_dict = get_local_firmware_version_dict()
                # log_verbose(local_firmware_version_dict)
                try: 
                    local_latest_available_firmware_version_for_regex_model = local_firmware_version_dict[user_agent_model_regex_file_name]
                    local_latest_available_firmware_version_for_regex_model = max(local_latest_available_firmware_version_for_regex_model, key=lambda x: Version(x[0]))
                    local_latest_available_firmware_version_for_regex_model = local_latest_available_firmware_version_for_regex_model[0]
                    log_verbose("Local_latest_available_firmware_version_for_regex_model: " + str(local_latest_available_firmware_version_for_regex_model))
                except:
                    print(f"[ERROR] A firmware file specific to the {model_name} model is currently not available locally. Kindly run the script in update mode to retrieve the most recent version: kghfs.py -U")
                    return
                firmware_root = os.path.join(script_directory, firmware_dir, "Release_"+user_agent_model_regex_file_name+"_"+local_latest_available_firmware_version_for_regex_model)
                log_verbose("Firmware_root: " + str(firmware_root))
                firmware_file_path = os.path.join(firmware_root, requested_file)
                log_verbose("Firmware_file_path: " + str(firmware_file_path))

                if os.path.exists(firmware_file_path):
                    self.send_response(200)
                    self.send_header("Content-Type", "application/octet-stream")
                    self.send_header("Content-Length", str(os.path.getsize(firmware_file_path)))
                    self.end_headers()
                    show_loading_desc = model_name + " | " + local_latest_available_firmware_version_for_regex_model + " | " + requested_file + " >> " + self.address_string()

                    # Serve file with progress feedback
                    total_size = os.path.getsize(firmware_file_path)
                    chunk_size = 2048000  # Increase chunk size to 8 KB
                    with open(firmware_file_path, 'rb') as file, tqdm(
                        desc=show_loading_desc,
                        total=total_size,
                        unit='B',
                        unit_scale=True,
                        unit_divisor=1024,
                    ) as bar:
                        while chunk := file.read(chunk_size):
                            self.wfile.write(chunk)
                            bar.update(len(chunk))

                        with open(firmware_file_path, "rb") as file:
                            self.wfile.write(file.read())

                    log_verbose(f"Served: {firmware_file_path}")
                    return

            print(self.address_string(), " >> ", requested_file, "File not found, returning 404.")
            self.send_error(404, "File Not Found")
            return
        except ConnectionResetError:
            # Handle the connection reset error gracefully
            print("Connection reset by peer")

    def extract_model_from_user_agent(self, user_agent):
        """Extract the model name from the User-Agent string."""
        if "Grandstream Model HW" in user_agent:
            parts = user_agent.split(" ")
            for i, part in enumerate(parts):
                if part == "HW" and i + 1 < len(parts):
                    return parts[i + 1]  # The model name follows "HW"
            return None  # Return None if model name not found
        print(user_agent)
        if "Model HW" in user_agent:
            parts = user_agent.split(" ")
            for i, part in enumerate(parts):
                if part == "HW" and i + 1 < len(parts):
                    return parts[i + 1]  # The model name follows "HW"
        return None  # Return None if model name not found

    def log_message(self, format, *args):
        """Redirect HTTP server log messages to console output."""
        log_verbose(f"HTTP Request: {self.address_string()} - {format % args}")

def http_server():
    # Create an HTTP server
    httpd = HTTPServer(("0.0.0.0", HTTP_PORT), ConfigFileHandler)

    print(f"HTTP Server listening on port {HTTP_PORT}")
    httpd.serve_forever()

# Function to download and extract a ZIP file from a given URL
def download_and_extract_zip(url,firmware_folder_path):
    # Get the name of the ZIP file from the URL
    zip_file_name = url.split('/')[-1]
    
    # Download the ZIP file with a progress bar
    response = requests.get(url, stream=True)
    total_size = int(response.headers.get('content-length', 0))
    zip_path = zip_file_name
    
    with open(zip_path, 'wb') as file, tqdm(
        desc=zip_file_name,
        total=total_size,
        unit='B',
        unit_scale=True,
        unit_divisor=1024,
    ) as bar:
        for data in response.iter_content(chunk_size=204800):
            file.write(data)
            bar.update(len(data))
    
    # Extract the ZIP file to the current directory
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(firmware_folder_path)
    
    # Clean up by removing the downloaded ZIP file
    os.remove(zip_path)
    
    global local_firmware_version_dict
    local_firmware_version_dict = get_local_firmware_version_dict()
    log_verbose("Firmware Builds Available After Download and Extract: ")
    [log_verbose(f"{k}: {v}") for k, v in local_firmware_version_dict.items()]

    print(f'Firmware file extracted to the Firmware directory.')

def check_and_download_latest_version():
    update_model = input("Enter model that you want to update: ")
    try:
        regex_model = model_to_regex[update_model.upper()]
    except KeyError:
        print("Entered Model is invalid or not supported yet.")
        sys.exit()
    # global local_firmware_version_dict
    while True:
        try:
            # local_firmware_version_dict = get_local_firmware_version_dict()
            # log_verbose("Local_firmware_version_dict: " + str(local_firmware_version_dict))
            local_available_firmware_version = local_firmware_version_dict[regex_model]
            local_available_firmware_version = max(local_available_firmware_version, key=lambda x: Version(x[0]))
        except:
            print(f"Firmware for model '{update_model}' not found locally. downloading online version.")
            local_available_firmware_version = ['0.0.0.0']

        latest_firmware_version_dict,latest_available_firmware_version_link_list = get_latest_firmware_version_dict()
        latest_available_firmware_version = latest_firmware_version_dict[regex_model]
        latest_available_firmware_version = max(latest_available_firmware_version, key=lambda x: Version(x[0]))
        latest_available_firmware_version = latest_available_firmware_version[0]
        print("Latest firmware version for model", update_model, ":", latest_available_firmware_version)
        log_verbose("Latest_available_firmware_version: " + str(latest_available_firmware_version))
        log_verbose("Local_available_firmware_version: " + str(local_available_firmware_version[0]))
        if latest_available_firmware_version == local_available_firmware_version[0]:
            print("Local version is latest version available now.")
            break
        else:
            for url in latest_available_firmware_version_link_list:
                if regex_model in url:
                    if latest_available_firmware_version in url:
                        selected_model_latest_firmware_version_link = url
            log_verbose(selected_model_latest_firmware_version_link)
            download_and_extract_zip(selected_model_latest_firmware_version_link,firmware_folder_path)

def main():
    # Create the directory if it doesn't exist
    if not os.path.exists(firmware_folder_path):
        os.makedirs(firmware_folder_path)
        print(f"Folder '{firmware_folder_path}' created successfully.")
    else:
        print(f"Using existing '{firmware_dir}' folder for firmware builds.")

    # for model, version in local_firmware_version_dict.items():
        # log_verbose("local_firmwares", model, version)

    global local_firmware_version_dict
    local_firmware_version_dict = get_local_firmware_version_dict()
    # log_verbose("Local Firmware Directory: " + str(local_firmware_version_dict))
    log_verbose("Firmware Builds Available: ")
    [log_verbose(f"{k}: {v}") for k, v in local_firmware_version_dict.items()]

    if args.update:
        check_and_download_latest_version()

    # Run Servers
    Thread(target=http_server, daemon=True).start()
    try:
        while True:
            pass
    except KeyboardInterrupt:
        print("\nkghfs Stop Running.")

try:
    if __name__ == "__main__":
        main()
except:
   print("\nkghfs Stop Running.")

finally:
    print("\n[kghfs_v{}]:".format(version_of_script))