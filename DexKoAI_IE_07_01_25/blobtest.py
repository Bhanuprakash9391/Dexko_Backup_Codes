from azure.storage.blob import ContainerClient
from azure.storage.blob import BlobServiceClient
from azure.core.exceptions import HttpResponseError
from datetime import datetime

account_name = "sadexkodev"
connection_string = "DefaultEndpointsProtocol=https;AccountName=sadexkodev;AccountKey=YOUR_STORAGE_ACCOUNT_KEY;EndpointSuffix=core.windows.net"

container = ContainerClient.from_connection_string(
    conn_str=connection_string,
    container_name="bronze")
blob_list = container.list_blobs()
file_list=[]
for filename in blob_list:
    file_list.append(filename.name)
    print(filename.name)
print("final count is:",len(list(set(file_list))))
#exit()
#service = BlobServiceClient.from_connection_string(
#    conn_str="DefaultEndpointsProtocol=https;AccountName=sadexkodev;AccountKey=YOUR_STORAGE_ACCOUNT_KEY;EndpointSuffix=core.windows.net")

data_directory_name="Data"
processsed_directory_name="ProcessedFiles"
not_processed_directory_name="NotProcessedFiles"
count=0
not_found=0
# for filename in blob_list:
#     # Source
#     count+=1
    
#     #print("file name is:",filename.name,count)
#     source_container_name = "bronze"
#     source_file_path = filename.name
#     blob_service_client = BlobServiceClient.from_connection_string(connection_string)
#     source_blob = (f"https://{account_name}.blob.core.windows.net/{source_container_name}/{source_file_path}")

#     # Target
#     target_container_name = "bronze"
#     target_file_path = data_directory_name+"/"+filename.name
#     copied_blob = blob_service_client.get_blob_client(target_container_name, target_file_path)
#     try:
#         print("file name is:",filename.name,count)
#         copied_blob.start_copy_from_url(source_blob)
#     except:
#         not_found+=1
#         print("not able to find blob",filename.name)
#         continue
# If you would like to delete the source file
#remove_blob = blob_service_client.get_blob_client(source_container_name, source_file_path)
#remove_blob.delete_blob()
import pandas as pd
import io
blob_service = BlobServiceClient.from_connection_string(connection_string)
df=pd.DataFrame({"sampe":["tet","bet","set"]})
writer = io.BytesIO()
#output = df.to_excel(index_label="idx",engine="openpyxl")
df.to_excel(writer,index_label="idx")

# blob_service = BlobServiceClient.from_connection_string(
#    f"DefaultEndpointsProtocol=https;AccountName={ACCOUNT_NAME};AccountKey=YOUR_STORAGE_ACCOUNT_KEY;EndpointSuffix=core.windows.net"
# )
start_time = datetime.now()
time_file=start_time.strftime("%m-%d-%Y")
#container_client = blob_service.get_container_client(DEST_CONTAINER)
blob_client = blob_service.get_blob_client(container="silver", 
blob="Results/"+str(time_file)+".xlsx") 

#blob_client.upload_blob(output,overwrite=True)
blob_client.upload_blob(writer.getvalue(),overwrite=True)

#12 6 30 12 * /home/azureuser/DexKoAI_IE/schedule.sh

# for filename in blob_list:
#     print("file name is",filename.name)
#     copy_blob = container.get_blob_client(blob="data/"+filename.name)
#     #print("\nDownloading blob to \n\t" + download_file_path)
#     #with open(file=filename, mode="rb") as data:
#     copy_blob.upload_blob(filename.name)
#     break
