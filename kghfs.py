import requests
import os
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler
from threading import Thread
import zipfile
from tqdm import tqdm

HTTPS_PORT = 80

model_to_regex = {
"GHP610":"GHP6xx",
"GHP610W":"GHP6xx",
"GHP611":"GHP6xx",
"GHP611W":"GHP6xx",
"GHP620":"GHP6xx",
"GHP620W":"GHP6xx",
"GHP621":"GHP6xx",
"GHP621W":"GHP6xx",
"GHP630":"GHP63x",
"GHP630W":"GHP63x",
"GHP631":"GHP63x",
"GHP631W":"GHP63x",
"GRP2601":"GRP260x",
"GRP2601P":"GRP260x",
"GRP2601W":"GRP260x",
"GRP2602":"GRP260x",
"GRP2602G":"GRP260x",
"GRP2602P":"GRP260x",
"GRP2602W":"GRP260x",
"GRP2603":"GRP260x",
"GRP2603P":"GRP260x",
"GRP2604":"GRP260x",
"GRP2604P":"GRP260x",
"GRP2612":"GRP261x",
"GRP2612G":"GRP261x",
"GRP2612P":"GRP261x",
"GRP2612W":"GRP261x",
"GRP2613":"GRP261x",
"GRP2614":"GRP261x",
"GRP2615":"GRP261x",
"GRP2616":"GRP261x",
"GXP1610":"GXP16xx",
"GXP1615":"GXP16xx",
"WP810":"WP810_WP822_WP825",
"WP816":"WP8x6",
"WP820":"WP820",
"WP822":"WP810_WP822_WP825",
"WP825":"WP810_WP822_WP825",
"WP826":"WP8x6",
"GWN7001":"GWN700x",
"GWN7002":"GWN700x",
"GWN7003":"GWN700x",
"GWN7052":"GWN7052",
"GWN7052F":"GWN7052F",
"GWN7062":"GWN7062",
"GWN7602":"GWN7602",
"GWN7603":"GWN7603",
"GWN7604":"GWN7604",
"GWN7605":"GWN7605",
"GWN7605LR":"GWN7605",
"GWN7615":"GWN7615",
"GWN7624":"GWN7624",
"GWN7625":"GWN7625",
"GWN7630":"GWN7630",
"GWN7630LR":"GWN7630",
"GWN7660":"GWN7660",
"GWN7660LR":"GWN7660",
"GWN7660E":"GWN7660E",
"GWN7660ELR":"GWN7660ELR",
"GWN7661":"GWN7661",
"GWN7661E":"GWN7661E",
"GWN7662":"GWN7662",
"GWN7664":"GWN7664",
"GWN7664LR":"GWN7664",
"GWN7664E":"GWN7664E",
"GWN7664ELR":"GWN7664E",
"GWN7665":"GWN7665",
"GWN7806":"GWN7806",
"GWN7801":"GWN780x",
"GWN7801P":"GWN780x",
"GWN7802":"GWN780x",
"GWN7802P":"GWN780x",
"GWN7803":"GWN780x",
"GWN7803P":"GWN780x",
"GWN7816":"GWN7816",
"GWN7811":"GWN781x",
"GWN7811P":"GWN781x",
"GWN7812":"GWN781x",
"GWN7812P":"GWN781x",
"GWN7813":"GWN781x",
"GWN7813P":"GWN781x",
"GWN7830":"GWN7830",
"GWN7831":"GWN7831",
"GWN7832":"GWN7832",
"GWN7711":"GWN771x",
"GWN7711P":"GWN771x"
}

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
    response = requests.get(grandstream_firmware_url)

    data = response.text

    i = 0
    while True:
        if i == 0:
            data_1 = data.split("\"")
            data_2 = [h for h in data_1 if h.startswith("https://firmware.grandstream.com/Release_")]
            data_3 = [h for h in data_2 if not h.startswith("https://firmware.grandstream.com/Release_Note")]
            data_4 = remove_duplicates(data_3)
            
            info_dict = {}

            for url in data_4:
                filename = url.split("Release_")[1]
                model = filename.split("_1")[0]
                # parts = filename.split('_')
                # model = parts[1]
                # version = filename.split(".zip")[0].split("_")[-1]
                filename = url
                filename = filename.split("_")[-1]
                version = filename.split(".")[0] + '.' + filename.split(".")[1] + '.' + filename.split(".")[2] + '.' + filename.split(".")[3] 
                # print(version)
                info_dict[model] = version
            i = 1
            break
    return info_dict, data_4

def get_local_firmware_version_dict(data):
    i = 0
    while True:
        if i == 0:
            info_dict = {}
            for url in data:
                filename = url.split("Release_")[1]
                model = filename.split("_1")[0]
                # parts = filename.split('_')
                # model = parts[1]
                # version = filename.split(".zip")[0].split("_")[-1]
                filename = url
                filename = filename.split("_")[-1]
                version = filename.split(".")[0] + '.' + filename.split(".")[1] + '.' + filename.split(".")[2] + '.' + filename.split(".")[3] 
                # print(version)
                info_dict[model] = version
            i = 1
            break
    return info_dict

def compare_versions(version1, version2):
    # Split the version strings into their individual components
    v1_components = list(map(int, version1.split(".")))
    v2_components = list(map(int, version2.split(".")))
    
    # Compare each component one by one
    for v1, v2 in zip(v1_components, v2_components):
        if v1 > v2:
            return version1
        elif v2 > v1:
            return version2
    
    # If all components are equal, return either version (they are the same)
    return version1

class ConfigFileHandler(SimpleHTTPRequestHandler):
    """Serve firmware files dynamically based on device requests."""

    def do_GET(self):
        # Extract requested filename from the URL path
        requested_file = self.path.strip("/").rstrip("/")
        print(f"Requested path: {self.path}")
        print(f"Normalized path: {requested_file}")

        # Read headers to get the User-Agent
        user_agent = self.headers.get("User-Agent", "")
        print(f"User-Agent: {user_agent}")

        # Extract model name from User-Agent
        model_name = self.extract_model_from_user_agent(user_agent)
        print(f"Extracted Model: {model_name}")

        if not model_name:
            print("Model not found in User-Agent. Returning 400 Bad Request.")
            self.send_error(400, "Model name not found in User-Agent")
            return

        # Firmware directory
        firmware_dir = "Firmware"
        script_directory = os.getcwd()  # Get the current script directory
        firmware_root = os.path.join(script_directory, firmware_dir, "Release_"+regex_model+"_"+local_available_firmware_version)
        print(firmware_root)
        firmware_file_path = os.path.join(firmware_root, requested_file)

        if os.path.exists(firmware_file_path):
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(os.path.getsize(firmware_file_path)))
            self.end_headers()

            with open(firmware_file_path, "rb") as file:
                self.wfile.write(file.read())

            print(f"Served: {firmware_file_path}")
            return

        print("File not found, returning 404.")
        self.send_error(404, "File Not Found")
        return

    def extract_model_from_user_agent(self, user_agent):
        """Extract the model name from the User-Agent string."""
        if "Grandstream Model HW" in user_agent:
            parts = user_agent.split(" ")
            for i, part in enumerate(parts):
                if part == "HW" and i + 1 < len(parts):
                    return parts[i + 1]  # The model name follows "HW"
        return None  # Return None if model name not found

    def log_message(self, format, *args):
        """Redirect HTTP server log messages to console output."""
        print(f"HTTP Request: {self.address_string()} - {format % args}")

def https_server(firmware_folder_path):
    # Create an HTTP server
    httpd = HTTPServer(("0.0.0.0", HTTPS_PORT), ConfigFileHandler)

    print(f"HTTPs Server listening on port {HTTPS_PORT}")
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
        for data in response.iter_content(chunk_size=1024):
            file.write(data)
            bar.update(len(data))
    
    # Extract the ZIP file to the current directory
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(firmware_folder_path)
    
    # Clean up by removing the downloaded ZIP file
    os.remove(zip_path)
    
    print(f'Firmware file extracted to the Firmware directory.')

def main():
    update_model = input("Enter model that you want to update: ")
    firmware_dir = "Firmware"
    script_directory = os.getcwd()  # Get the current script directory
    firmware_folder_path = os.path.join(script_directory, firmware_dir)  # Include kgzcaps in the path
    # Create the directory if it doesn't exist
    if not os.path.exists(firmware_folder_path):
        os.makedirs(firmware_folder_path)
        print(f"Folder '{firmware_folder_path}' created successfully.")
    else:
        print(f"Folder '{firmware_dir}' already exists.")

    global regex_model 
    regex_model = model_to_regex[update_model]
    
    global local_available_firmware_version
    while True:
        files = os.listdir(firmware_folder_path)
        local_firmware_version_dict = get_local_firmware_version_dict(files)
        # print(local_firmware_version_dict)
        # print(update_model)
        try:
            local_available_firmware_version = local_firmware_version_dict[regex_model]
        except KeyError:
            print(f"Firmware for model '{regex_model}' not found locally. downloading online version.")
            local_available_firmware_version = None

        latest_firmware_version_dict,latest_available_firmware_version_link_list = get_latest_firmware_version_dict()
        latest_available_firmware_version = latest_firmware_version_dict[regex_model]
        print("latest firmware version for model", update_model, ":", latest_available_firmware_version)

        # higher_version = compare_versions(latest_available_firmware_version, local_available_firmware_version)
        # print(higher_version)
        # if higher_version == latest_available_firmware_version:
            
        # local_available_firmware_version = higher_version
        if latest_available_firmware_version == local_available_firmware_version:
            print("Local version is latest version available now.")
            break
        else:
            for url in latest_available_firmware_version_link_list:
                if regex_model in url:
                    selected_model_latest_available_firmware_version_link = url
            print(selected_model_latest_available_firmware_version_link)
            download_and_extract_zip(selected_model_latest_available_firmware_version_link,firmware_folder_path)


    # Run Servers
    Thread(target=https_server,args=(firmware_folder_path,),  daemon=True).start()
    # for h in model_to_regex:
        # print(h)
    # print(latest_firmware_version_dict)
    # for key, value in latest_firmware_version_dict.items():
        # print(f"{key}: {value}")
    try:
        while True:
            pass
    except KeyboardInterrupt:
        print("\nkgzcaps Stop Running.")


if __name__ == "__main__":
    main()
