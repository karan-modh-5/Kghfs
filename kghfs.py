import requests

def remove_duplicates(input_list):
    seen = set()
    result = []
    for item in input_list:
        if item not in seen:
            result.append(item)
            seen.add(item)
    return result

def get_latest_firmware_version_list():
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

latest_firmware_version_list = get_latest_firmware_version_list()
# print(latest_firmware_version_list)
for key, value in latest_firmware_version_list.items():
    print(f"{key}: {value}")