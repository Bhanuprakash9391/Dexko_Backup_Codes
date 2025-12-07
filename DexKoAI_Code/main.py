import os
import csv
import shutil
import re
import utils
import dataverse_util as du
from datetime import datetime, timedelta
import time
import pandas as pd
import documentclassification as dc
#import informationextraction as ie
import doc_intelligence_entity_extraction as di
from azure.storage.blob import ContainerClient
from azure.core.exceptions import HttpResponseError
import postprocessing as pp
import utils
import log_file
import branch_lookup as bl
import vendorlookup as vl

import warnings
warnings.filterwarnings('ignore')


if __name__ == "__main__":
    stats_info=pd.DataFrame()
    start_time = datetime.now()
    stats_info["Start Time"]=[start_time]
    date_folder = start_time.strftime("%m-%d-%Y")
    time_folder = start_time.strftime("%H-%M-%S")
    timestamp_folder = f"{date_folder}/{time_folder}"
    stats_info["Start Time"]=[start_time]
    current_work_dir=os.getcwd()
    error_folder="Exceptions"
    results_folder="Results"
    analysis_folder="Intermediate_Analysis"
    log_folder="Activity_Log_Files"
    stats_folder="Stats"

    # Create base directories
    error_path=f"{current_work_dir}/{error_folder}/{timestamp_folder}/"
    result_path=f"{current_work_dir}/{results_folder}/{timestamp_folder}/"
    log_path=f"{current_work_dir}/{log_folder}/{timestamp_folder}/"
    stats_path=f"{current_work_dir}/{stats_folder}/{timestamp_folder}/"

    # Create all required directories
    os.makedirs(error_path, exist_ok=True)
    os.makedirs(result_path, exist_ok=True)
    os.makedirs(log_path, exist_ok=True)
    os.makedirs(stats_path, exist_ok=True)

    # Update log file paths
    parent_log_path=log_path
    log_file_name_pattern=parent_log_path
    log_file_info_name=f"{time_folder}.log"
    log_file_err_name=f"{time_folder}.err"
    
    print("log file path is", log_file_name_pattern)
    LOG_FORMAT = '%(asctime)s %(levelname)s %(message)s'
    LOG_NAME = 'Class-Info-Logger'
    LOG_FILE_INFO = f"{log_file_name_pattern}{log_file_info_name}"
    LOG_FILE_ERROR = f"{log_file_name_pattern}{log_file_err_name}"

    azure_endpoint = "https://fr-dexko-dev.cognitiveservices.azure.com/"
    azure_key = "YOUR_AZURE_FORM_RECOGNIZER_KEY"
    azure_openai_endpoint = "https://oai-dexko-dev.openai.azure.com/openai/deployments/gpt-4o/chat/completions?api-version=2024-08-01-preview"
    azure_openai_api_key = "YOUR_AZURE_OPENAI_KEY"
    json_connection_details = current_work_dir+'/'+"dataverse_env.json"
    table_name_invoice="dexko_accountspayableinvoiceheaders"
    table_name_line_items="dexko_accountspayableinvoicelineitemses"
    output_json_invoice=current_work_dir+'/'+"invoice_data_return_dv.json"
    output_json_line_items=current_work_dir+'/'+"line_items_data_return_dv.json"
    output_json_stmts=current_work_dir+'/'+"stmts_data_return_dv.json"
    invoice_error_file_path="dataverse_invoice_error.csv"
    line_item_error_file_path="dataverse_line_items_error.csv"
    stmts_error_file_path="dataverse_stmts_error.csv"
    #key = os.environ["DOCUMENTINTELLIGENCE_API_KEY"]
    deployment_name = "gpt-4o"
    result_path=current_work_dir+'/'+results_folder+'/'
    log_path=current_work_dir+'/'+log_folder+'/'
    stats_path=current_work_dir+'/'+stats_folder+'/'
    err_path=current_work_dir+'/'+error_folder+'/'
    class_file = "DocumentClassification_Output.xlsx"
    DI_entity_extraction_file = 'Invoice_AI_DI_Information_Extraction.csv'
    DI_stmt_entity_extraction_file = 'Statement_Information_Output.csv'
    llm_parts_other_info_extraction_file = 'LLM_Part_Info.csv'
    final_output_after_post_process_file = 'Invoice_PostProcess_Information_Extraction.csv'
    error_file_file = 'Exception_File.csv'
    branch_output = 'Branchlookup_Output_with_Invoice_Information.xlsx'
    vendor_output = 'Invoice_Information_Branch_VendorLookup_Output.xlsx'
    branch_chunk_size = 100
    branch_lookup_batch_size = 200
    vendor_chunk_size = 100
    vendor_lookup_batch_size = 500
    
    # inv_error = 'error_file_inv.csv'
    # class_error = 'error_file_class.csv'
    # stmt_error = 'error_file_stmt.csv'
    # inv_error = 'error_file_inv.csv'
    # class_error = 'error_file_class.csv'
    # stmt_error = 'error_file_stmt.csv'
    stats_file_file = 'Stats_File.csv'
    class_output_path = result_path+class_file
    DI_entity_extraction = result_path+DI_entity_extraction_file
    DI_stmt_entity_extraction = result_path+DI_stmt_entity_extraction_file
    llm_parts_other_info_extraction = result_path+llm_parts_other_info_extraction_file
    final_output_after_post_process = result_path+final_output_after_post_process_file
    error_file = err_path+error_file_file
    stats_file = stats_path+stats_file_file
    os.makedirs(os.path.dirname(err_path), exist_ok=True)
    os.makedirs(os.path.dirname(result_path), exist_ok=True)
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    os.makedirs(os.path.dirname(stats_path), exist_ok=True)
    parent_log_path=log_path
    log_file_name_pattern=parent_log_path+timestamp_folder
    log_file_info_name=timestamp_folder.replace("/", "_")+'.log'
    log_file_err_name=timestamp_folder.replace("/", "_")+'.err'
    print("log file path is",log_file_name_pattern)
    LOG_FORMAT = '%(asctime)s %(levelname)s %(message)s'
    LOG_NAME = 'Class-Info-Logger'
    LOG_FILE_INFO = log_file_name_pattern+'.log'
    LOG_FILE_ERROR = log_file_name_pattern+'.err'
    logger=log_file.get_logger(LOG_FORMAT, LOG_NAME, LOG_FILE_INFO, LOG_FILE_ERROR)
    logger.info("Document Classification and Information Extraction process is initiated.")
    #container = ContainerClient.from_connection_string(conn_str="DefaultEndpointsProtocol=https;AccountName=sadexko;AccountKey=YOUR_STORAGE_ACCOUNT_KEY;EndpointSuffix=core.windows.net", container_name="bronze")
    bronze_container = ContainerClient.from_connection_string(
    conn_str="DefaultEndpointsProtocol=https;AccountName=sadexkodev;AccountKey=YOUR_STORAGE_ACCOUNT_KEY;EndpointSuffix=core.windows.net",
    container_name="bronze")
    
    bronze_blob_list = bronze_container.list_blobs("Data")
    
    silver_container = ContainerClient.from_connection_string(
    conn_str="DefaultEndpointsProtocol=https;AccountName=sadexkodev;AccountKey=YOUR_STORAGE_ACCOUNT_KEY;EndpointSuffix=core.windows.net",
    container_name="silver")
    
    gold_container = ContainerClient.from_connection_string(
    conn_str="DefaultEndpointsProtocol=https;AccountName=sadexkodev;AccountKey=YOUR_STORAGE_ACCOUNT_KEY;EndpointSuffix=core.windows.net",
    container_name="gold")
    
    #print("blob length is",list(blob_list))
    # Download the blob to a local file
    # Add 'DOWNLOAD' before the .txt extension so you can see both files in the data directory
    ###Code to pull files from Blob Storage start here
    #folder_path = "/home/azureuser/Eliyaz/SmallTestSampleAzure/"
    #folder_path = "/home/azureuser/Eliyaz/AzureTestSample/"
    #os.makedirs(os.path.dirname(folder_path), exist_ok=True)
    # print("checking")
    logger.info("Started collecting documents from the blob.")
    file_count=0
    all_files=list(bronze_blob_list)
    # for filename in bronze_blob_list:
    #     #print("file name is",filename.name)
    #     #download_file_path = os.path.join(folder_path, filename.name)
    #     #print("\nDownloading blob to \n\t" + download_file_path)
    #     # with open(file=download_file_path, mode="wb") as download_file:
    #     #     download_file.write(container.download_blob(filename.name).readall())
    #     file_count+=1
    #     # if(file_count==10): 
    #     #    break
    
    
    #logger.info("Finished collecting documents from the blob.")
    
    ###Code to pull files from Blob Storage end here
    
    
    #api_key = "YOUR_OPENAI_API_KEY_WnioaqDg20xEVJMe7uSaL6lAyLy7wRC2Q6XnT3BlbkFJ7AM_TajBIHcWLcmhxNO7ofPxbbfD41WxkU4iBV-wS6HZlNHjSH8g1hAm-XVjt2SpLjV_QoFd8A"
    #api_key = "YOUR_OPENAI_API_KEY_e4T0Si2dNtXfcr2CneH47KoNwOdtpVgSWRyo3UCtQYvT3BlbkFJQCzmUkFduE0e9qrFzr2bD17dgeOZnzQ0cTp4Z3KZ5TBSLdWMe_gqeCBqHiSppnwQP0QkEFYuIA"
    #model_type="gpt-4-vision-preview"
    #model_type="GPT_4o_Dexko_Test"
    #folder_path = "/home/azureuser/Eliyaz/DocSamples/"
    #folder_path = "/home/azureuser/Eliyaz/TestSamples/"
    #folder_path = "/home/azureuser/Input_Documents/Invoice_Samples_46/"
    #folder_path = "/home/azureuser/Input_Documents/Invoice_Samples_46/"
    #folder_path = "/home/azureuser/Eliyaz/TestSamples/"
    #model_type="gpt-4o"
    ### input requirements for document classification based on raw documents
    #folder_path = "/home/azureuser/Eliyaz/TestSample"
    
    # class_output_path = "/home/azureuser/Eliyaz/Results/Test_Small_Sample_Tuned_Samples_multi_classification_results_GPT_4o.xlsx"
    # DI_entity_extraction = '/home/azureuser/Eliyaz/Results/Test_Small_Sample_Invoice_AI_DI_entityExtraction.csv'
    # DI_stmt_entity_extraction = '/home/azureuser/Eliyaz/Results/Test_Small_Sample_Stmt_AI_DI_entityExtraction.csv'
    # llm_parts_other_info_extraction = '/home/azureuser/Eliyaz/Results/Test_Small_Sample_Part_Info.csv'
    # final_output_after_post_process = '/home/azureuser/Eliyaz/Results/Test_Small_Sample_filtered_Challengineg_Invoice_AI_DI_entityExtraction.csv'
    # error_file = '/home/azureuser/Eliyaz/Error/error_file.csv'
    
    ### input requirements for information extraction based on classified images
    # invoice_folder_path = "/home/azureuser/Eliyaz/Invoice/"
    # invoice_output_path = "/home/azureuser/Eliyaz/Results/Invoice_Samples_information_extraction.xlsx"
    # invoice_extraction_fields=["Invoice Date", "Ship to Address Name",	"Ship to Address Street", "Ship to Address City/State/Zip", "PO (Purchase Order)", "Invoice Total",	"Invoice No", "Part Name", "Part Description","Quantity","Extended Price", "Tax", "Shipping", "Freight", "Allowances/Discounts","Sales Order/Order","BOL (Bill of Lading)", "Additional Charges"]
    # invoice_prompt="""Can you provide me: Invoice Date, Ship to Address Name, Ship to Address Street, Ship to Addresss City/State/Zip, PO (Purchase Order), Invoice Total, Invoice No, Part Name, Part Description, Quantity, Extended Price, Tax, Shipping, Freight, Allowances/Discounts, Sales Order/Order, BOL (Bill of Lading), Additional Charges (Fuel Surcharge, Slitting Charge)
    #     and their corresponding values,don't provide any new fields except mentioned ones, return them in json format like: field1:[value1, value2], field2: [value3], if there is no value for a field return like field1:[""] 
    #     """
    # statement_folder_path = "/home/azureuser/Eliyaz/Statement/"
    # statement_extraction_fields=["Vendor","Statement Date"]
    # statement_output_path = "/home/azureuser/Eliyaz/Results/Statement_Samples_information_extraction.xlsx"
    # statement_prompt="""Can you provide me: Vendor, Statement Date and their corresponding values,don't provide any new fields except mentioned ones, return them in json format like: field1:[value1], field2: [value2], if there is no value for a field return like field1:[""]"""

    ### document classification based on raw documents
    final_error_data=pd.DataFrame({"File Name":[],"Error":[]})
    logger.info("Initialization of the variables completed successfully")
    logger.info("Starting Document Classification Process ...")
    start_time_class = datetime.now()
    stats_info["Classification Start Time"]=[start_time_class]
    error_data_class=pd.DataFrame()
    #logger.info("Starting Information Extraction Process ...")
    file_count,results, invoice_folder, statement_folder, other_folder, error_data_class = dc.process_folder(bronze_container, all_files, azure_openai_endpoint, azure_openai_api_key,deployment_name,logger)
    stats_info["Total File Count"]=[file_count]
    print("results are: ",len(results))
    #split_for_parent=error_file.split('/')[:-2]
    #error_folder=error_file.split('/')[-2]
    #parent_folder='/'.join(split_for_parent)
    #os.makedirs(os.path.dirname(parent_folder+'/'+error_folder+'/'), exist_ok=True)
    #error_data.to_csv(error_file,index=False,encoding='utf-8')
    logger.info("Document Classification Process completed successfully")
    logger.info("Started importing Classification results into file: {0}".format(class_file))
    class_info,class_without_dups=dc.export_to_excel(results, results_folder, class_file,start_time)
    #exit()
    try:
        if(class_without_dups.shape[0]>0):
            stats_info["Classification Total File Count"]=[class_without_dups.shape[0]]
            class_types=class_without_dups["Class Type"].value_counts().reset_index()
            for doc_type in ["Invoice","Statement","Other"]:
                doc_count=list(class_types.loc[class_types["Class Type"]==doc_type,"count"])
                if(len(doc_count)>0):
                    stats_info[doc_type+" File Count"]=[doc_count[0]]
                else:
                    stats_info[doc_type+" File Count"]=[0]
        else:
            stats_info["Classification Total File Count"]=[class_without_dups.shape[0]]
            for doc_type in ["Invoice","Statement","Other"]:
                stats_info[doc_type+" File Count"]=[0]
    except Exception as e:
        logger.error("Not able to extract stats information from Classification output file, Error: {0}".format(str(e)))
        stats_info["Classification Total File Count"]=[0]
        for doc_type in ["Invoice","Statement","Other"]:
            stats_info[doc_type+" File Count"]=[0]
    if error_data_class.shape[0]>0:
        stats_info["Classification Not Processed File Count"]=[error_data_class.shape[0]]
    else:
        stats_info["Classification Not Processed File Count"]=[0]
    logger.info("Importing Classification results into file: {0} completed successfully".format(class_file))
    end_time = datetime.now()
    total_time = end_time - start_time_class
    stats_info["Classification End Time"]=[end_time]
    stats_info["Execution Time for Classification"]=[total_time]
    print("[INFO] Total script execution time for document classification is: {0}".format(total_time))
    logger.info("Total script execution time for document classification is: {0}".format(total_time))
    #stats_info["Classification End Time"]=[total_time]
    logger.info("Starting Information Extraction Process for Invoices ...")
    start_time_ie = datetime.now()
    start_time_ee = datetime.now()
    stats_info["Information Extraction Start Time"]=[start_time_ie]
    stats_info["Information Extraction Invoice Start Time"]=[start_time_ee]
    #query_fields=["Shipping_Charges","Freight_Charges","Allowances_Discounts","Sales_Order","BOL","bill_of_lading","Additional_Charges"]
    inv_err_data=pd.DataFrame()
    error_inv=pd.DataFrame()
    print("Invoice folder is",invoice_folder,statement_folder,other_folder)
    if statement_folder=="":
        statement_folder="Statement"
    if invoice_folder=="":
        invoice_folder="Invoice"
    if other_folder=="":
        other_folder="Other"
    silver_blob_list_inv = silver_container.list_blobs(invoice_folder)
    invoice_files=list(silver_blob_list_inv)
    silver_blob_list_other = silver_container.list_blobs(other_folder)
    other_files=list(silver_blob_list_other)
    print("length of invoice files is: ",len(invoice_files),len(other_files))
    #exit()
    try:
        #load_dotenv(find_dotenv())
        #input_folder="/home/azureuser/Eliyaz/FewSamples/"
        #input_folder="/home/azureuser/Eliyaz/SmallSamples/"
        #input_folder="/home/azureuser/Eliyaz/ScannedSamples/"
        #input_folder="/home/azureuser/Eliyaz/GoodSamples/"
        #input_folder="/home/azureuser/Eliyaz/Invoice_Raw/"
        final_entities_all_docs=[]
        part_info_all_docs=[]
        all_error_inv=[]
        count=0
        inv_err_count=0
        
        temp_dir=os.getcwd()+'/Temp/'
        for file_count,file in enumerate(invoice_files):
            if file.name==invoice_folder:
                continue
            else:
                input_file=re.sub(invoice_folder+'/',"",file.name)
            print("file name is: ",input_file)
            os.makedirs(os.path.dirname(temp_dir), exist_ok=True)
            file_path = os.path.join(temp_dir, input_file)
            with open(file=file_path, mode="wb") as download_file:
                download_file.write(silver_container.download_blob(file.name).readall())
            #file_path = os.path.join(invoice_folder, input_file)
            if input_file.lower().endswith(('.pdf')):
                logger.info("Extracting Information from file: {0}".format(input_file))
                #final_entities,part_info=di.analyze_invoice(file_path,input_file,query_fields,azure_endpoint,azure_key,azure_openai_endpoint,azure_openai_api_key,deployment_name)
                final_entities,part_info, error_inv=di.analyze_invoice(file_path,input_file,azure_endpoint,azure_key,azure_openai_endpoint,azure_openai_api_key,deployment_name,logger)
                if error_inv.shape[0]==0:
                    count+=1
                    logger.info("Extracting Information from file: {0} completed successfully".format(input_file))
                else:
                    all_error_inv.append(error_inv)
                    inv_err_count+=1
                final_entities_all_docs.append(final_entities)
                part_info_all_docs.append(part_info)
            # if(count==150):
            #     break
            shutil.rmtree(temp_dir)
        if(len(all_error_inv)>0):
            inv_err_data=pd.concat(all_error_inv,axis=0)
        print("total Invoice files processed are: ",count)
        # if inv_err_data.shape[0]>0:
        #     stats_info["Invoice Not Processed File Count"]=[inv_err_data.shape[0]]
        # else:
        #     stats_info["Invoice Not Processed File Count"]=[0]
        stats_info["Invoice Processed File Count"]=[count]
        stats_info["Invoice Not Processed File Count"]=[inv_err_count]
        logger.info("Total files processed for information extraction for Invoices are: {0}".format(count))
        logger.info("Total files not processed related to information extraction for Invoices are: {0}".format(inv_err_count))
        all_docs_output=pd.concat(final_entities_all_docs)
        all_docs_part_output=pd.concat(part_info_all_docs)
        #print("all docs output is",all_docs_output["PartNo #"])
        utils.upload_csv_to_blob(all_docs_output,start_time,"silver",analysis_folder,DI_entity_extraction_file)
        #all_docs_output.to_csv(DI_entity_extraction,index=False,encoding='utf-8',quoting=csv.QUOTE_NONNUMERIC)
        utils.upload_csv_to_blob(all_docs_part_output,start_time,"silver",analysis_folder,llm_parts_other_info_extraction_file)
        #all_docs_part_output.to_csv(llm_parts_other_info_extraction,index=False,encoding='utf-8',quoting=csv.QUOTE_NONNUMERIC)
        logger.info("Started post processing of the entities extracted through all formats")
        all_docs_output=pp.postprocessing(all_docs_output,all_docs_part_output,class_info,logger,0)
        logger.info("Post processing of the entities extracted through all formats completed successfully")
        logger.info("Information Extraction Process completed successfully for Invoices")
        logger.info("Started importing Information Extraction results into file: {0} for Invoices".format(final_output_after_post_process_file))
        utils.upload_csv_to_blob(all_docs_output,start_time,"silver",analysis_folder,final_output_after_post_process_file)
        #all_docs_output.to_csv(final_output_after_post_process,index=False,encoding='utf-8',quoting=csv.QUOTE_NONNUMERIC)
        logger.info("Importing Information Extraction results into file: {0} completed successfully for Invoices".format(final_output_after_post_process_file))
        # all_docs_output.to_csv('/home/azureuser/Eliyaz/Results/472_invoice_azure_di_output_all_fields_inc_blank_after_class.csv',index=False,encoding='utf-8')
        end_time_ee = datetime.now()
        total_time = end_time_ee - start_time_ee
        stats_info["Information Extraction Invoice End Time"]=[end_time_ee]
        stats_info["Execution Time for Information Extraction Invoice"]=[total_time]
        logger.info("Total script execution time for Information Extraction for Invoices is: {0}".format(total_time))
        logger.info("Started removing invoice folder as invoice information extraction process completed")
        if invoice_folder:
            utils.remove_files_from_blob("silver",invoice_folder)
        #utils.remove_files_from_directory(invoice_folder)
        logger.info("Removing invoice folder completed successfully")
    except Exception as e:
        stats_info["Invoice Processed File Count"]=[0]
        stats_info["Invoice Not Processed File Count"]=[0]
        logger.error("Error processing the files during Invoice extraction process and the error is: {0}".format(str(e)))
        if invoice_folder:
            utils.remove_files_from_blob("silver",invoice_folder)
        #utils.remove_files_from_directory(invoice_folder)
        #utils.remove_files_from_directory(statement_folder)
        if other_folder:
            utils.remove_files_from_blob("silver",other_folder)
        #utils.remove_files_from_directory(other_folder)
    logger.info("Starting Information Extraction Process for Statements ...")
    #stmt_err_data=pd.DataFrame({"File Name":[],"Error":[]})
    stmt_err_data=pd.DataFrame()
    error_stmt=pd.DataFrame()
    start_time_stmt_ee = datetime.now()
    stats_info["Information Extraction Statement Start Time"]=[start_time_stmt_ee]
    
    silver_blob_list_stmt = silver_container.list_blobs(statement_folder)
    stmt_files=list(silver_blob_list_stmt)
    #print("stmt files are",stmt_files)
    print("length of invoice files is: ",len(stmt_files))
    try:
        ###Statement entity extraction
        #start_time_stmt_ee = datetime.now()
        final_stmt_all_docs=[]
        all_error_stmt=[]
        count=0
        stmt_err_count=0    
        temp_dir=os.getcwd()+'/Temp/'
        
        for file_count,file in enumerate(stmt_files):
            if file.name==statement_folder:
                continue
            else:
                input_file=re.sub(statement_folder+'/',"",file.name)
            #input_file=file.name
            os.makedirs(os.path.dirname(temp_dir), exist_ok=True)
            file_path = os.path.join(temp_dir, input_file)
            with open(file=file_path, mode="wb") as download_file:
                download_file.write(silver_container.download_blob(file.name).readall())
            #file_path = os.path.join(statement_folder, input_file)
            if input_file.lower().endswith(('.pdf')):
                #count+=1
                logger.info("Extracting Information from file: {0}".format(input_file))
                stmt_info, error_stmt=di.analyze_statement(file_path,input_file,azure_endpoint,azure_key,azure_openai_endpoint,azure_openai_api_key,deployment_name,logger)
                if error_stmt.shape[0]==0:
                    count+=1
                    logger.info("Extracting Information from file: {0} completed successfully".format(input_file))
                else:
                    all_error_stmt.append(error_stmt)
                    stmt_err_count+=1
                #logger.info("Extracting Information from file: {0} completed successfully".format(input_file))
                final_stmt_all_docs.append(stmt_info)
            # if(count==150):
            #     break
            shutil.rmtree(temp_dir)
        if(len(all_error_stmt)>0):
            stmt_err_data=pd.concat(all_error_stmt,axis=0)
        print("total Statement files processed are: ",count)
        stats_info["Statement Processed File Count"]=[count]
        stats_info["Statement Not Processed File Count"]=[stmt_err_count]
        logger.info("Total files processed for information extraction for Statements are: {0}".format(count))
        logger.info("Total files not processed related to information extraction for Statements are: {0}".format(stmt_err_count))
        all_docs_output_stmt=pd.concat(final_stmt_all_docs)
        change_cols=[col for col in list(all_docs_output_stmt.columns) if col not in "File Name"]
        for column in change_cols:
            all_docs_output_stmt[column] = all_docs_output_stmt[column].str.replace(":","")
        logger.info("Information Extraction Process completed successfully for Statements")
        logger.info("Started importing Information Extraction results into file: {0} for Statements".format(DI_stmt_entity_extraction_file))
        utils.upload_csv_to_blob(all_docs_output_stmt,start_time,"gold",results_folder,DI_stmt_entity_extraction_file)
        #all_docs_output_stmt.to_csv(DI_stmt_entity_extraction,index=False,encoding='utf-8',quoting=csv.QUOTE_NONNUMERIC)
        logger.info("Importing Information Extraction results into file: {0} completed successfully for Statements".format(DI_stmt_entity_extraction_file))
        #all_docs_output=pp.postprocessing(all_docs_output)
        #all_docs_output.to_csv(final_output_after_post_process,index=False,encoding='utf-8')
        # all_docs_output.to_csv('/home/azureuser/Eliyaz/Results/472_invoice_azure_di_output_all_fields_inc_blank_after_class.csv',index=False,encoding='utf-8')
        end_time_stmt_ee = datetime.now()
        total_time = end_time_stmt_ee - start_time_stmt_ee
        stats_info["Information Extraction Statement End Time"]=[end_time_stmt_ee]
        stats_info["Execution Time for Information Extraction Statement"]=[total_time]
        logger.info("Total script execution time for Information Extraction for Statements is: {0}".format(total_time))
        end_time_ee = datetime.now()
        total_time = end_time_ee - start_time_ie
        stats_info["Information Extraction End Time"]=[end_time_ee]
        stats_info["Execution Time for Information Extraction"]=[total_time]
        print(f"[INFO] Total script execution time for entity extraction is: {total_time}")
        logger.info("Total script execution time for Information Extraction is: {0}".format(total_time))
        logger.info("Started removing statement folder as statement information extraction process completed")
        if statement_folder:
            utils.remove_files_from_blob("silver",statement_folder)
        #utils.remove_files_from_directory(statement_folder)
        logger.info("Removing statement folder completed successfully")
        logger.info("Started removing other folder as process completed")
        if other_folder:
            utils.remove_files_from_blob("silver",other_folder)
        #utils.remove_files_from_directory(other_folder)
        logger.info("Removing other folder completed successfully")
    except Exception as e:
        stats_info["Statement Processed File Count"]=[0]
        stats_info["Statement Not Processed File Count"]=[0]
        logger.error("Error processing the files during Statement extraction process and the error is: {0}".format(str(e)))
        if invoice_folder:
            utils.remove_files_from_blob("silver",invoice_folder)
        if statement_folder:
            utils.remove_files_from_blob("silver",statement_folder)
        if other_folder:
            utils.remove_files_from_blob("silver",other_folder)
        #utils.remove_files_from_directory(invoice_folder)
        #utils.remove_files_from_directory(statement_folder)
        #utils.remove_files_from_directory(other_folder)    
    # except HttpResponseError as error:
    #     # Examples of how to check an HttpResponseError
    #     # Check by error code:
    #     if error.error is not None:
    #         if error.error.code == "InvalidImage":
    #             print(f"Received an invalid image error: {error.error}")
    #         if error.error.code == "InvalidRequest":
    #             print(f"Received an invalid request error: {error.error}")
    #         # Raise the error again after printing it
    #         raise
    #     # If the inner error is None and then it is possible to check the message to get more information:
    #     if "Invalid request".casefold() in error.message.casefold():
    #         print(f"Uh-oh! Seems there was an invalid request: {error}")
    #     # Raise the error again
    #     raise
    #     utils.remove_files_from_directory(invoice_folder)
    #     utils.remove_files_from_directory(statement_folder)
    #     utils.remove_files_from_directory(other_folder)
    # except Exception as e:
    #     utils.remove_files_from_directory(invoice_folder)
    #     utils.remove_files_from_directory(statement_folder)
    #     utils.remove_files_from_directory(other_folder)
    
    
    # ### invoice information extraction from relevant documents based on document classification
    # results = ie.process_folder(invoice_folder_path,"Invoice", output_path, api_key,model_type, invoice_prompt,invoice_extraction_fields)
    # ie.export_to_excel(results, invoice_output_path)
    
    # ### statement information extraction from relevant documents based on document classification
    # results = ie.process_folder(statement_folder_path,"Statement", output_path, api_key,model_type, statement_prompt,statement_extraction_fields)
    # ie.export_to_excel(results, statement_output_path)
    
    ###Integrating branch look up code with information extraction file
    bronze_blob_list_lookup = bronze_container.list_blobs("Input_Lookup_Files")
    lookup_files=list(bronze_blob_list_lookup)
    for lookup_file in lookup_files:
        if '/' not in lookup_file.name:
            continue
        if 'branch' in lookup_file.name.lower():
            branch_file_path=lookup_file.name
            branch_file_name=branch_file_path.split('/')[-1]
        if 'vendors' in lookup_file.name.lower():
            vendor_file_path=lookup_file.name
            vendor_file_name=vendor_file_path.split('/')[-1]
    try:
        logger.info("Starting Branch Number Mapping Process ...")
        start_time_branch = datetime.now()
        stats_info["BranchMapping Start Time"]=[start_time_branch]
        input_dir=os.getcwd()+'/Input/'
        print("input dir is: ",input_dir)
        os.makedirs(os.path.dirname(input_dir), exist_ok=True)
        local_branch_file_path = os.path.join(input_dir, branch_file_name)
        with open(file=local_branch_file_path, mode="wb") as download_file:
            download_file.write(bronze_container.download_blob(branch_file_path).readall())
        print("branch file path is: ",local_branch_file_path)
        
        branch_data=bl.process_address_matching(all_docs_output,local_branch_file_path,branch_output,azure_openai_endpoint,azure_openai_api_key,branch_chunk_size,branch_lookup_batch_size)
        utils.upload_excel_to_blob(branch_data,start_time,"silver",analysis_folder,branch_output)
        shutil.rmtree(input_dir)
        end_time_branch = datetime.now()
        total_time_branch = end_time_branch - start_time_branch
        stats_info["Branch Mapping End Time"]=[end_time_branch]
        stats_info["Total Time for Branch Mapping"]=[total_time_branch]
        logger.info("Branch Number Mapping Process Completed Successfully ...")
        logger.info("Total script execution time for Branch Number Mapping Process is: {0}".format(total_time_branch))
    except Exception as e:
        print("Not able to perform branch lookup due to error: ",str(e))
        logger.error("Not able to perform branch lookup due to error: {0}".format(str(e)))
    try:
        logger.info("Starting Vendor Number Mapping Process ...")
        start_time_vendor = datetime.now()
        stats_info["VendorMapping Start Time"]=[start_time_vendor]
        input_dir=os.getcwd()+'/Input/'
        print("input dir for vendor look up is: ",input_dir)
        os.makedirs(os.path.dirname(input_dir), exist_ok=True)
        local_vendor_file_path = os.path.join(input_dir, vendor_file_name)
        with open(file=local_vendor_file_path, mode="wb") as download_file:
            download_file.write(bronze_container.download_blob(vendor_file_path).readall())
        print("vendor file path is: ",local_vendor_file_path)
        
        vendor_data=vl.process_vendor_matching(branch_data,local_vendor_file_path,vendor_output,azure_openai_endpoint,azure_openai_api_key,vendor_chunk_size,vendor_lookup_batch_size)
        utils.upload_excel_to_blob(vendor_data,start_time,"gold",results_folder,vendor_output)
        shutil.rmtree(input_dir)
        end_time_vendor = datetime.now()
        total_time_vendor = end_time_vendor - start_time_vendor
        stats_info["Vendor Mapping End Time"]=[end_time_vendor]
        stats_info["Total Time for Vendor Mapping"]=[total_time_vendor]
        logger.info("Vendor Number Mapping Process Completed Successfully ...")
        logger.info("Total script execution time for Vendor Number Mapping Process is: {0}".format(total_time_vendor))
    except Exception as e:
        print("Not able to perform vendor lookup due to error: ",str(e))
        logger.error("Not able to perform vendor lookup due to error: {0}".format(str(e)))
    try:
        logger.info("Started moving the files to Processed and Not Processed Folders ...")
        processed_inv_files = list(vendor_data["File Name"].unique())
        try:
            processed_stmt_files=list(all_docs_output_stmt["File Name"].unique())
        except:
            processed_stmt_files=[]
        processed_other_files=[]
        # processed_stmt_files = list(all_docs_output_stmt["File Name"].unique())
        # processed_other_files = []
        for file in other_files:
            if file.name == other_folder:
                continue
            else:
                input_file = re.sub(other_folder+'/',"",file.name)
                processed_other_files.append(input_file)
        
        all_processed_files = processed_inv_files + processed_stmt_files + processed_other_files
        data_blob_list = list(bronze_container.list_blobs("Data"))
        
        # Create date and time folders
        date_folder = start_time.strftime("%m-%d-%Y")
        time_folder = start_time.strftime("%H-%M-%S")  # Adding time folder
        
        processed_file_count = 0
        not_processed_file_count = 0
        
        for file in data_blob_list:
            if file.name == "Data":
                continue
            else:
                input_file = re.sub('Data/',"",file.name)
            
            # Updated paths to include time folder
            if input_file in all_processed_files:
                processed_folder = utils.copy_file_to_container_directory(
                    "bronze",
                    "bronze",
                    f"Archive/{date_folder}/{time_folder}/ProcessedFiles/",
                    file.name,
                    input_file
                )
                processed_file_count += 1
                utils.remove_single_file_from_blob("bronze",file.name)
            else:
                not_processed_folder = utils.copy_file_to_container_directory(
                    "bronze",
                    "bronze",
                    f"Archive/{date_folder}/{time_folder}/NotProcessedFiles/",
                    file.name,
                    input_file
                )
                not_processed_file_count += 1
                utils.remove_single_file_from_blob("bronze",file.name)
        
        stats_info["No of Files in Processed Folder"] = processed_file_count
        stats_info["No of Files in Not Processed Folder"] = not_processed_file_count
        logger.info("Completed moving the files to Processed and Not Processed Folders Successfully ...") 
    except Exception as e:
        print("Not able to copy the processed/not processed files to container due to error: ",str(e))
        logger.error("Not able to copy the processed/not processed files to container due to error: {0}".format(str(e)))
    try:
        if error_data_class.shape[0]>0 and inv_err_data.shape[0]>0 and stmt_err_data.shape[0]>0:
            final_error_data=pd.concat([error_data_class,inv_err_data,stmt_err_data],axis=0)
            stats_info["Not Processed Files Classification & Information Extraction"]=stats_info["Classification Not Processed File Count"]+stats_info["Invoice Not Processed File Count"]+stats_info["Statement Not Processed File Count"]
            #logger.info("Total Not processed files during Classification and Information Extraction is: {0}".format(stats_info["Not Processed Files Classification & Information Extraction"]))
            utils.upload_csv_to_blob(final_error_data,start_time,"silver",error_folder,error_file_file)
            #final_error_data.to_csv(error_file,index=False,encoding='utf-8')
        elif error_data_class.shape[0]>0 or inv_err_data.shape[0]>0 or stmt_err_data.shape[0]>0:
            if error_data_class.shape[0]==0:
                error_data_class=pd.DataFrame({"File Name":[],"Error":[]})
            if inv_err_data.shape[0]==0:
                inv_err_data=pd.DataFrame({"File Name":[],"Error":[]})
            if stmt_err_data.shape[0]==0:
                stmt_err_data=pd.DataFrame({"File Name":[],"Error":[]})
            final_error_data=pd.concat([error_data_class,inv_err_data,stmt_err_data],axis=0)
            utils.upload_csv_to_blob(final_error_data,start_time,"silver",error_folder,error_file_file)
            #final_error_data.to_csv(error_file,index=False,encoding='utf-8')
            stats_info["Not Processed Files Classification & Information Extraction"]=stats_info["Classification Not Processed File Count"]+stats_info["Invoice Not Processed File Count"]+stats_info["Statement Not Processed File Count"]
            #logger.info("Total Not processed files during Classification and Information Extraction is: {0}".format(stats_info["Not Processed Files Classification & Information Extraction"]))
        else:
            logger.warning("It seems there might be an issue with capturing not processed files, Please check once.")
            stats_info["Not Processed Files Classification & Information Extraction"]=stats_info["Classification Not Processed File Count"]+stats_info["Invoice Not Processed File Count"]+stats_info["Statement Not Processed File Count"]
            utils.upload_csv_to_blob(final_error_data,start_time,"silver",error_folder,error_file_file)
            #final_error_data.to_csv(error_file,index=False,encoding='utf-8')
    except Exception as e:
        stats_info["Not Processed Files Classification & Information Extraction"]=[0]
        logger.error("Error combining the not processed file error information and the error is: {0}".format(str(e)))
        utils.upload_csv_to_blob(final_error_data,start_time,"silver",error_folder,error_file_file)
        #final_error_data.to_csv(error_file,index=False,encoding='utf-8')
    stats_info["Total Processed File Count"]=stats_info["Total File Count"]-(stats_info["Not Processed Files Classification & Information Extraction"])
    stats_info["Total Not Processed File Count"]=stats_info["Not Processed Files Classification & Information Extraction"]
    end_time = datetime.now()
    total_time = end_time - start_time
    stats_info["End Time"]=end_time
    stats_info["Total Script Execution Time"]=total_time
    utils.upload_csv_to_blob(stats_info,start_time,"silver",stats_folder,stats_file_file)
    try:
        #input_csv_path="/home/azureuser/Eliyaz/Input_Dataverse/Invoice_Information_Branch_VendorLookup_Output.xlsx"
        logger.info("Started pushing Data to Dataverse ...")
        start_time_dataverse = datetime.now()
        #output_json_invoice="/home/azureuser/Eliyaz/invoice_data_return_L.json"
        #output_json_line_items="/home/azureuser/Eliyaz/line_items_data_return_L.json"
        #invoice_error_file_path="/home/azureuser/Eliyaz/dataverse_invoice_error.csv"
        #line_item_error_file_path="/home/azureuser/Eliyaz/dataverse_line_items_error.csv"
        #start_time = datetime.now()
        #df = pd.read_excel(input_csv_path)
        #df["account_number"]=df["account_number"].astype('str')
        df=vendor_data.copy()
        try:
            df["Invoice Date"]=pd.to_datetime(df["Invoice Date"],format="mixed")
            df["Invoice Date"]=df["Invoice Date"].dt.strftime('%m/%d/%Y')
        except:
            df["Invoice Date"]=df["Invoice Date"]
        try:
            df_stmt=all_docs_output_stmt.copy()
        except:
            df_stmt=pd.DataFrame()
        df["Quantity"]=df["Quantity"].astype('str')
        #q_neg = df["Quantity"].str.startswith("-")
        #df["Quantity"]=np.floor(pd.to_numeric(df["Quantity"],errors='coerce'))
        df["Quantity"]=pd.to_numeric(df["Quantity"],errors='coerce')
        #df["Quantity"]=df["Quantity"].astype("Int64")
        #try:
        #df.loc[q_neg, "Quantity"] *= -1
        #print("Quantity is",df["Quantity"])
        df["Extended Price"]=df["Extended Price"].astype('str')
        #ep_neg = df["Extended Price"].str.startswith("-")
        df["Extended Price"]=pd.to_numeric(df["Extended Price"],errors='coerce')
        df["InvoiceAmount"]=df["InvoiceAmount"].astype('str')
        #ep_neg = df["Extended Price"].str.startswith("-")
        df["InvoiceAmount"]=pd.to_numeric(df["InvoiceAmount"],errors='coerce')
        
        #print("extended price",df["Extended Price"])
        df["SumTax"]=pd.to_numeric(df["SumTax"],errors='coerce')
        df["Freight"]=pd.to_numeric(df["Freight"],errors='coerce')
        df["dexko_filetype"]=619790000
        df["InvoiceId"]=df["InvoiceId"].str.lstrip("# ")
        if df_stmt.shape[0]>0:
            try:
                df_stmt["Statement Date"]=pd.to_datetime(df_stmt["Statement Date"],format="mixed")
                df_stmt["Statement Date"]=df_stmt["Statement Date"].dt.strftime('%m/%d/%Y')
            except:
                df_stmt["Statement Date"]=df_stmt["Statement Date"]
            df_stmt["dexko_filetype"]=619790001
            df_stmt_req=df_stmt.copy()
            df_stmt_req.rename(columns={"File Name":"dexko_filename","Vendor Name":"dexko_vendorname","Statement Date":"dexko_invoicedate"},inplace=True)
        else:
            df_stmt_req=df_stmt.copy()
        #except:
        #df.loc[ep_neg, "Extended Price"] *= -1
        #exit()
        #df_req=df[:100]
        
        df_req=df.copy()
        df_req.rename(columns={"account_number":"dexko_accountnumber","branch_number":"dexko_branchlocation","DeliveryName":"dexko_deliveryname",
                                "Extended Price":"dexko_amount","File Name":"dexko_filename","Freight":"dexko_freight",
                                "InvoiceAmount":"dexko_invoiceamount","Invoice Date":"dexko_invoicedate",
                                "InvoiceId":"dexko_invoiceid","PurchId":"dexko_purchaseid","Street address":"dexko_streetaddress",
                                "SumTax":"dexko_sumtax","Vendor Address":"dexko_vendoraddress","Vendor Name":"dexko_vendorname",
                                "Part Description":"dexko_partdescription","Part #":"dexko_partnumber","Quantity":"dexko_quantityfloat"
                                },inplace=True)
        df_req_unique=df_req[['dexko_filename', 'dexko_vendorname', 'dexko_vendoraddress',
            'dexko_invoicedate', 'dexko_deliveryname', 'dexko_streetaddress', 'dexko_filetype',
            'dexko_purchaseid', 'dexko_invoiceamount', 'dexko_invoiceid', 'dexko_sumtax',
            'dexko_freight', 'dexko_branchlocation', 'dexko_accountnumber']].copy()
        #print("shape is",df_req_unique.shape)
        print(df_req_unique.columns)
        df_req_unique = df_req_unique.groupby('dexko_filename').apply(lambda x: x.ffill().bfill())
        df_req_unique.drop_duplicates(subset=['dexko_filename','dexko_purchaseid','dexko_invoiceid'],inplace=True)
        #print("new shape is",df_req_unique.shape)
        df_req_line_items=df_req[["dexko_amount","dexko_partdescription", "dexko_partnumber", "dexko_quantityfloat"]].copy()
        print(df_req_line_items["dexko_quantityfloat"])
        print("new shape of line items is",df_req_line_items.shape)
        print("Started pushing data to invoice table")
        #exit()
        dataverse_error_invoice=du.push_data_to_table(json_connection_details,table_name_invoice,df_req_unique,output_json_invoice,invoice_error_file_path)
        utils.upload_csv_to_blob(dataverse_error_invoice,start_time,"silver",error_folder,invoice_error_file_path)
        print("Completed pushing data to invoice table")
        print("Started pushing data to line items table")
        dataverse_error_line_items=du.push_data_to_table(json_connection_details,table_name_line_items,df_req_line_items,output_json_line_items,line_item_error_file_path,1)
        utils.upload_csv_to_blob(dataverse_error_line_items,start_time,"silver",error_folder,line_item_error_file_path)
        print("Completed pushing data to line items table")
        if df_stmt.shape[0]>0:
            print("Started pushing data of statements to invoice table")
            dataverse_error_stmts=du.push_data_to_table(json_connection_details,table_name_invoice,df_stmt_req,output_json_stmts,stmts_error_file_path,2)
            utils.upload_csv_to_blob(dataverse_error_stmts,start_time,"silver",error_folder,stmts_error_file_path)
            print("Completed pushing data of statements to invoice table")
        else:
            print("No records present to push data of statements to invoice table")
        end_time_dataverse = datetime.now()
        total_time_dataverse=end_time_dataverse-start_time_dataverse
        print("Total execution time to push data to dataverse is:{0}".format(total_time_dataverse))
        logger.info("Pushing data to dataverse process completed Successfully ...")
        logger.info("Total script execution time for pushing data to dataverse process is: {0}".format(total_time_dataverse))
    except Exception as e:
        print("Not able to perform pushing data to dataverse due to error: ",str(e))
        logger.error("Not able to perform pushing data to dataverse due to error: {0}".format(str(e)))    
    #stats_info.to_csv(stats_file,index=False,encoding="utf-8")
    print(f"[INFO] Total script execution time for whole process is: {total_time}")
    print(f"[INFO] Total script execution time: {total_time}")
    logger.info("Total script execution time for the whole process is: {0}".format(total_time))
    utils.upload_file_to_blob(LOG_FILE_INFO,start_time,"silver",log_folder,log_file_info_name)
    utils.upload_file_to_blob(LOG_FILE_ERROR,start_time,"silver",log_folder,log_file_err_name)
    #LOG_FILE_INFO = log_file_name_pattern+'.log'
    #LOG_FILE_ERROR = log_file_name_pattern+'.err'
    