import utils
from datetime import datetime
import re
from azure.storage.blob import ContainerClient
LOG_FILE_INFO="/home/azureuser/DexKoAI_IE/Log/12-31-2024.log"
start_time = datetime.now()
log_folder="Log"
log_file_info_name="12-31-2024.log"
bronze_container = ContainerClient.from_connection_string(
    conn_str="DefaultEndpointsProtocol=https;AccountName=sadexkodev;AccountKey=YOUR_STORAGE_ACCOUNT_KEY;EndpointSuffix=core.windows.net",
    container_name="bronze")
silver_container = ContainerClient.from_connection_string(
    conn_str="DefaultEndpointsProtocol=https;AccountName=sadexkodev;AccountKey=YOUR_STORAGE_ACCOUNT_KEY;EndpointSuffix=core.windows.net",
    container_name="silver")
# silver_blob_list = silver_container.list_blobs("Data/Data/")
# all_files=list(silver_blob_list)
# print("lenghth of files in silver for data: ",len(all_files))

silver_blob_list = silver_container.list_blobs("FinalData")
all_files=list(silver_blob_list)
print("lenghth of files in silver for final data: ",len(all_files))
# count=0
# for file in all_files:
#     print(file.name)
#     count+=1
#     if count==3:
#         break
#utils.remove_single_file_from_blob("silver","FinalData/Data")
silver_blob_list = silver_container.list_blobs("FinalData")
all_files=list(silver_blob_list)
print("lenghth of files in silver for final data after remove: ",len(all_files))
#utils.upload_file_to_blob(LOG_FILE_INFO,start_time,"gold",log_folder,log_file_info_name)
for file in all_files:
    if file.name=="FinalData":
        continue
    else:
        input_file=re.sub('FinalData/',"",file.name)
    processed_folder=utils.copy_file_to_container_directory("silver","bronze","Data/",file.name,input_file)
bronze_blob_list = bronze_container.list_blobs("Data")
all_files=list(bronze_blob_list)
#utils.remove_files_from_blob("silver",all_files)
print("lenghth of files in bronze: ",len(all_files))

bronze_blob_list = bronze_container.list_blobs("Archive/01-04-2025/ProcessedFiles")
all_files=list(bronze_blob_list)
#utils.remove_files_from_blob("silver",all_files)
print("lenghth of files in bronze processed: ",len(all_files))

bronze_blob_list = bronze_container.list_blobs("Archive/01-04-2025/NotProcessedFiles")
all_files=list(bronze_blob_list)
#utils.remove_files_from_blob("silver",all_files)
print("lenghth of files in bronze not processed: ",len(all_files))
# for file in all_files:
#     filename=file.name
#     other_folder=utils.copy_file_to_container_directory("bronze","silver","Data",filename)
