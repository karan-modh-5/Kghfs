import requests
import os
import sys

model_to_model_regex = {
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
"GWN7832":"GWN7832"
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
    return info_dict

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

def main():
    update_model = input("Enter model that you want to update: ")
    firmware_dir = "Firmware"
    script_directory = os.getcwd()  # Get the current script directory
    folder_path = os.path.join(script_directory, firmware_dir)  # Include kgzcaps in the path
    # Create the directory if it doesn't exist
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)
        print(f"Folder '{folder_path}' created successfully.")
    else:
        print(f"Folder '{firmware_dir}' already exists.")

    files = os.listdir(folder_path)
    local_firmware_version_dict = get_local_firmware_version_dict(files)
    # print(local_firmware_version_dict)
    # print(update_model)
    regex_model = model_to_model_regex[update_model]

    local_available_firmware_version = local_firmware_version_dict[regex_model]
    print("local available firmware version for model", update_model, ":", local_available_firmware_version)

    latest_firmware_version_dict = get_latest_firmware_version_dict()
    latest_available_firmware_version = latest_firmware_version_dict[regex_model]
    print("latest firmware version for model", update_model, ":", latest_available_firmware_version)

    higher_version = compare_versions(latest_available_firmware_version, local_available_firmware_version)
    print(higher_version)
    # if int(latest_available_firmware_version) > int(local_available_firmware_version):
        # print(latest_available_firmware_version)
    local_available_firmware_version = higher_version
    if latest_available_firmware_version == local_available_firmware_version:
        print(local_available_firmware_version)

    # for h in model_to_model_regex:
        # print(h)
    # print(latest_firmware_version_dict)
    # for key, value in latest_firmware_version_dict.items():
        # print(f"{key}: {value}")

if __name__ == "__main__":
    main()
