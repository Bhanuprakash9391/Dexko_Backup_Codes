# import shutil
# import os
# from azure.storage.blob import ContainerClient
# from azure.storage.blob import BlobServiceClient
# import io
# import csv
# import re

# account_name = "sadexkostage"
# connection_string = "DefaultEndpointsProtocol=https;AccountName=sadexkostage;AccountKey=YOUR_STORAGE_ACCOUNT_KEY;EndpointSuffix=core.windows.net"

# data_directory_name="Data"
# processsed_directory_name="ProcessedFiles"
# not_processed_directory_name="NotProcessedFiles"

# def copy_file_to_container_directory(source_container,target_container,folder_type,source_file,target_file):
#     try:
#         blob_service_client = BlobServiceClient.from_connection_string(connection_string)
#         source_container_client = blob_service_client.get_container_client(source_container)
#         target_container_client = blob_service_client.get_container_client(target_container)
#         source_blob = source_container_client.get_blob_client(source_file)
#         target_file_path = folder_type+"/"+target_file
#         #copied_blob = blob_service_client.get_blob_client(target_container_name, target_file_path)
#         target_blob = target_container_client.get_blob_client(target_file_path)
#         blob_data = source_blob.download_blob()
#         target_blob.upload_blob(blob_data.readall(), overwrite=True)
#         return folder_type
#     except Exception as e:
#         print(f"Error moving {target_file}: {str(e)}")
    

# # def copy_file_to_container_directory(source_container,target_container,folder_type,file):
    
# #     #print("file name is:",filename.name,count)
# #     source_container_name = source_container
# #     source_file_path = file
# #     blob_service_client = BlobServiceClient.from_connection_string(connection_string)
# #     source_blob = (f"https://{account_name}.blob.core.windows.net/{source_container_name}/{source_file_path}")

# #     # Target
# #     target_container_name = target_container
# #     target_file_path = folder_type+"/"+file
# #     copied_blob = blob_service_client.get_blob_client(target_container_name, target_file_path)
# #     try:
# #         copied_blob.start_copy_from_url(source_blob)
# #         return folder_type
# #     except Exception as e:
# #         print("not able to upload to blob file: {0} and error is: {1}".format(file,e))

# def upload_excel_to_blob(df_excel,start_time,target_container,target_folder_path,file_name):
#     writer = io.BytesIO()
#     #output = df.to_excel(index_label="idx",engine="openpyxl")
#     blob_service = BlobServiceClient.from_connection_string(connection_string)
#     time_file = start_time.strftime("%m-%d-%Y")
#     blob_client = blob_service.get_blob_client(container=target_container, blob=target_folder_path+"/"+str(time_file)+"/"+file_name) 
#     df_excel.to_excel(writer,index=False)
#     blob_client.upload_blob(writer.getvalue(),overwrite=True)

# def upload_csv_to_blob(df,start_time,target_container,target_folder_path,file_name):
#     output = df.to_csv(index=False,encoding="utf-8",quoting=csv.QUOTE_NONNUMERIC)
#     blob_service = BlobServiceClient.from_connection_string(connection_string)
#     time_file = start_time.strftime("%m-%d-%Y")
#     blob_client = blob_service.get_blob_client(container=target_container, blob=target_folder_path+"/"+str(time_file)+"/"+file_name) 
#     blob_client.upload_blob(output,overwrite=True)

# def upload_file_to_blob(source_file_path,start_time,target_container,target_folder_path,file_name):
#     time_file = start_time.strftime("%m-%d-%Y")
#     blob_service = BlobServiceClient.from_connection_string(connection_string)
#     blob_client = blob_service.get_blob_client(container=target_container, blob=target_folder_path+"/"+str(time_file)+"/"+file_name) 
#     with open(source_file_path, "r", encoding="utf-8") as data:
#        contents = data.read().encode("utf-8")
#        blob_client.upload_blob(contents, overwrite=True)
    
# def copy_images_to_directory(base_folder,folder_type,image_paths):
#     dest_folder=base_folder+'/'+folder_type+'/'
#     os.makedirs(os.path.dirname(dest_folder), exist_ok=True)
#     for image_file in image_paths:
#         shutil.copy(image_file,dest_folder)

# def copy_file_to_directory(base_folder,folder_type,file_path):
#     dest_folder=base_folder+'/'+folder_type+'_Raw/'
#     # if os.path.exists(dest_folder):
#     #     shutil.rmtree(dest_folder, ignore_errors=True)
#     os.makedirs(os.path.dirname(dest_folder), exist_ok=True)
#     shutil.copy(file_path,dest_folder)
#     return dest_folder

# def remove_single_file_from_blob(container_name,file):
#     blob_service = BlobServiceClient.from_connection_string(connection_string)
#     container = ContainerClient.from_connection_string(
#     conn_str="DefaultEndpointsProtocol=https;AccountName=sadexkostage;AccountKey=YOUR_STORAGE_ACCOUNT_KEY;EndpointSuffix=core.windows.net",
#     container_name=container_name) 
#     remove_blob = blob_service.get_blob_client(container_name, file)
#     remove_blob.delete_blob()
    

# def remove_files_from_blob(container_name,input_folder):
#     blob_service = BlobServiceClient.from_connection_string(connection_string)
#     container = ContainerClient.from_connection_string(
#     conn_str="DefaultEndpointsProtocol=https;AccountName=sadexkostage;AccountKey=YOUR_STORAGE_ACCOUNT_KEY;EndpointSuffix=core.windows.net",
#     container_name=container_name)
#     blob_list = list(container.list_blobs(input_folder))
#     if len(blob_list)>0:
#         for filename in blob_list:
#             print("file name is: in blob: ",filename.name)
#             if '/' not in filename.name:
#                 continue 
#             remove_blob = blob_service.get_blob_client(container_name, filename.name)
#             remove_blob.delete_blob()
#         remove_blob = blob_service.get_blob_client(container_name, blob_list[0].name)
#         remove_blob.delete_blob()

# def remove_files_from_directory(base_folder):
#     #dest_folder=base_folder+'/'+folder_type+'_Raw/'
#     if os.path.exists(base_folder):
#         shutil.rmtree(base_folder, ignore_errors=True)








import shutil
import os
from azure.storage.blob import ContainerClient
from azure.storage.blob import BlobServiceClient
import io
import csv
import re
from datetime import datetime


account_name = "sadexkodev"
connection_string = "DefaultEndpointsProtocol=https;AccountName=sadexkodev;AccountKey=YOUR_STORAGE_ACCOUNT_KEY;EndpointSuffix=core.windows.net"

data_directory_name="Data"
processsed_directory_name="ProcessedFiles"
not_processed_directory_name="NotProcessedFiles"

# def copy_file_to_container_directory(source_container, target_container, folder_type, source_file, target_file):
#     try:
#         blob_service_client = BlobServiceClient.from_connection_string(connection_string)
#         source_container_client = blob_service_client.get_container_client(source_container)
#         target_container_client = blob_service_client.get_container_client(target_container)
#         source_blob = source_container_client.get_blob_client(source_file)
#         target_file_path = f"{folder_type}/{target_file}"
#         target_blob = target_container_client.get_blob_client(target_file_path)
#         blob_data = source_blob.download_blob()
#         target_blob.upload_blob(blob_data.readall(), overwrite=True)
#         return folder_type
#     except Exception as e:
#         print(f"Error moving {target_file}: {str(e)}")

# # def copy_file_to_container_directory(source_container, target_container, folder_path, source_file, target_file):
# #     """
# #     Copy file to specified container directory while maintaining folder structure
# #     """
# #     try:
# #         blob_service_client = BlobServiceClient.from_connection_string(connection_string)
# #         source_container_client = blob_service_client.get_container_client(source_container)
# #         target_container_client = blob_service_client.get_container_client(target_container)
        
# #         source_blob = source_container_client.get_blob_client(source_file)
# #         target_file_path = f"{folder_path}/{target_file}"
# #         target_blob = target_container_client.get_blob_client(target_file_path)
        
# #         blob_data = source_blob.download_blob()
# #         target_blob.upload_blob(blob_data.readall(), overwrite=True)
        
# #         return folder_path
# #     except Exception as e:
# #         print(f"Error moving {target_file}: {str(e)}")
# #         return None
    

# def upload_excel_to_blob(df_excel, start_time, target_container, target_folder_path, file_name):
#     writer = io.BytesIO()
#     blob_service = BlobServiceClient.from_connection_string(connection_string)
#     date_folder = start_time.strftime("%m-%d-%Y")
#     time_folder = start_time.strftime("%H-%M-%S")
#     timestamp_folder = f"{date_folder}/{time_folder}"
#     blob_client = blob_service.get_blob_client(
#         container=target_container, 
#         blob=f"{target_folder_path}/{timestamp_folder}/{file_name}"
#     ) 
#     df_excel.to_excel(writer, index=False)
#     blob_client.upload_blob(writer.getvalue(), overwrite=True)

# def upload_csv_to_blob(df, start_time, target_container, target_folder_path, file_name):
#     output = df.to_csv(index=False, encoding="utf-8", quoting=csv.QUOTE_NONNUMERIC)
#     blob_service = BlobServiceClient.from_connection_string(connection_string)
#     date_folder = start_time.strftime("%m-%d-%Y")
#     time_folder = start_time.strftime("%H-%M-%S")
#     timestamp_folder = f"{date_folder}/{time_folder}"
#     blob_client = blob_service.get_blob_client(
#         container=target_container, 
#         blob=f"{target_folder_path}/{timestamp_folder}/{file_name}"
#     )
#     blob_client.upload_blob(output, overwrite=True)

# def upload_file_to_blob(source_file_path, start_time, target_container, target_folder_path, file_name):
#     date_folder = start_time.strftime("%m-%d-%Y")
#     time_folder = start_time.strftime("%H-%M-%S")
#     timestamp_folder = f"{date_folder}/{time_folder}"
#     blob_service = BlobServiceClient.from_connection_string(connection_string)
#     blob_client = blob_service.get_blob_client(
#         container=target_container, 
#         blob=f"{target_folder_path}/{timestamp_folder}/{file_name}"
#     )
#     with open(source_file_path, "r", encoding="utf-8") as data:
#         contents = data.read().encode("utf-8")
#         blob_client.upload_blob(contents, overwrite=True)
    
def copy_images_to_directory(base_folder,folder_type,image_paths):
    dest_folder=base_folder+'/'+folder_type+'/'
    os.makedirs(os.path.dirname(dest_folder), exist_ok=True)
    for image_file in image_paths:
        shutil.copy(image_file,dest_folder)

def copy_file_to_directory(base_folder,folder_type,file_path):
    dest_folder=base_folder+'/'+folder_type+'_Raw/'
    # if os.path.exists(dest_folder):
    #     shutil.rmtree(dest_folder, ignore_errors=True)
    os.makedirs(os.path.dirname(dest_folder), exist_ok=True)
    shutil.copy(file_path,dest_folder)
    return dest_folder

def remove_single_file_from_blob(container_name,file):
    blob_service = BlobServiceClient.from_connection_string(connection_string)
    container = ContainerClient.from_connection_string(
    conn_str="DefaultEndpointsProtocol=https;AccountName=sadexkodev;AccountKey=YOUR_STORAGE_ACCOUNT_KEY;EndpointSuffix=core.windows.net",
    container_name=container_name) 
    remove_blob = blob_service.get_blob_client(container_name, file)
    remove_blob.delete_blob()
    

def remove_files_from_blob(container_name,input_folder):
    blob_service = BlobServiceClient.from_connection_string(connection_string)
    container = ContainerClient.from_connection_string(
    conn_str="DefaultEndpointsProtocol=https;AccountName=sadexkodev;AccountKey=YOUR_STORAGE_ACCOUNT_KEY;EndpointSuffix=core.windows.net",
    container_name=container_name)
    blob_list = list(container.list_blobs(input_folder))
    if len(blob_list)>0:
        for filename in blob_list:
            print("file name is: in blob: ",filename.name)
            if '/' not in filename.name:
                continue 
            remove_blob = blob_service.get_blob_client(container_name, filename.name)
            remove_blob.delete_blob()
        remove_blob = blob_service.get_blob_client(container_name, blob_list[0].name)
        remove_blob.delete_blob()

def remove_files_from_directory(base_folder):
    #dest_folder=base_folder+'/'+folder_type+'_Raw/'
    if os.path.exists(base_folder):
        shutil.rmtree(base_folder, ignore_errors=True)
        



def upload_excel_to_blob(df_excel, start_time, target_container, target_folder_path, file_name):
    writer = io.BytesIO()
    blob_service = BlobServiceClient.from_connection_string(connection_string)
    date_folder = start_time.strftime("%m-%d-%Y")
    time_folder = start_time.strftime("%H-%M-%S")
    timestamp_folder = f"{date_folder}/{time_folder}"
    blob_client = blob_service.get_blob_client(
        container=target_container, 
        blob=f"{target_folder_path}/{timestamp_folder}/{file_name}"
    ) 
    df_excel.to_excel(writer, index=False)
    blob_client.upload_blob(writer.getvalue(), overwrite=True)

def upload_csv_to_blob(df, start_time, target_container, target_folder_path, file_name):
    output = df.to_csv(index=False, encoding="utf-8", quoting=csv.QUOTE_NONNUMERIC)
    blob_service = BlobServiceClient.from_connection_string(connection_string)
    date_folder = start_time.strftime("%m-%d-%Y")
    time_folder = start_time.strftime("%H-%M-%S")
    timestamp_folder = f"{date_folder}/{time_folder}"
    blob_client = blob_service.get_blob_client(
        container=target_container, 
        blob=f"{target_folder_path}/{timestamp_folder}/{file_name}"
    )
    blob_client.upload_blob(output, overwrite=True)

def upload_file_to_blob(source_file_path, start_time, target_container, target_folder_path, file_name):
    date_folder = start_time.strftime("%m-%d-%Y")
    time_folder = start_time.strftime("%H-%M-%S")
    timestamp_folder = f"{date_folder}/{time_folder}"
    blob_service = BlobServiceClient.from_connection_string(connection_string)
    blob_client = blob_service.get_blob_client(
        container=target_container, 
        blob=f"{target_folder_path}/{timestamp_folder}/{file_name}"
    )
    with open(source_file_path, "r", encoding="utf-8") as data:
        contents = data.read().encode("utf-8")
        blob_client.upload_blob(contents, overwrite=True)

def copy_file_to_container_directory(source_container, target_container, folder_type, source_file, target_file):
    try:
        blob_service_client = BlobServiceClient.from_connection_string(connection_string)
        source_container_client = blob_service_client.get_container_client(source_container)
        target_container_client = blob_service_client.get_container_client(target_container)
        source_blob = source_container_client.get_blob_client(source_file)
        target_file_path = f"{folder_type}/{target_file}"
        target_blob = target_container_client.get_blob_client(target_file_path)
        blob_data = source_blob.download_blob()
        target_blob.upload_blob(blob_data.readall(), overwrite=True)
        return folder_type
    except Exception as e:
        print(f"Error moving {target_file}: {str(e)}")