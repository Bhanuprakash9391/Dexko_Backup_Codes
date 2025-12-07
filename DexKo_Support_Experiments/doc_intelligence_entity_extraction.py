# coding: utf-8

# -------------------------------------------------------------------------
# Copyright (c) Microsoft Corporation. All rights reserved.
# Licensed under the MIT License. See License.txt in the project root for
# license information.
# --------------------------------------------------------------------------

"""
FILE: sample_analyze_invoices.py

DESCRIPTION:
    This sample demonstrates how to analyze invoices.

    See fields found on a invoice here:
    https://aka.ms/invoice-field-schema

PREREQUISITES:
    The following prerequisites are necessary to run the code. For more details, please visit the "How-to guides" link: https://aka.ms/how-to-guide

    -------Python and IDE------
    1) Install Python 3.7 or later (https://www.python.org/), which should include pip (https://pip.pypa.io/en/stable/).
    2) Install the latest version of Visual Studio Code (https://code.visualstudio.com/) or your preferred IDE. 
    
    ------Azure AI services or Document Intelligence resource------ 
    Create a single-service (https://aka.ms/single-service) or multi-service (https://aka.ms/multi-service) resource.
    You can use the free pricing tier (F0) to try the service and upgrade to a paid tier for production later.
    
    ------Get the key and endpoint------
    1) After your resource is deployed, select "Go to resource". 
    2) In the left navigation menu, select "Keys and Endpoint". 
    3) Copy one of the keys and the Endpoint for use in this sample. 
    
    ------Set your environment variables------
    At a command prompt, run the following commands, replacing <yourKey> and <yourEndpoint> with the values from your resource in the Azure portal.
    1) For Windows:
       setx DOCUMENTINTELLIGENCE_API_KEY <yourKey>
       setx DOCUMENTINTELLIGENCE_ENDPOINT <yourEndpoint>
       • You need to restart any running programs that read the environment variable.
    2) For macOS:
       export key=<yourKey>
       export endpoint=<yourEndpoint>
       • This is a temporary environment variable setting method that only lasts until you close the terminal session. 
       • To set an environment variable permanently, visit: https://aka.ms/set-environment-variables-for-macOS
    3) For Linux:
       export DOCUMENTINTELLIGENCE_API_KEY=<yourKey>
       export DOCUMENTINTELLIGENCE_ENDPOINT=<yourEndpoint>
       • This is a temporary environment variable setting method that only lasts until you close the terminal session. 
       • To set an environment variable permanently, visit: https://aka.ms/set-environment-variables-for-Linux
       
    ------Set up your programming environment------
    At a command prompt,run the following code to install the Azure AI Document Intelligence client library for Python with pip:
    pip install azure-ai-documentintelligence --pre
    
    ------Create your Python application------
    1) Create a new Python file called "sample_analyze_invoices.py" in an editor or IDE.
    2) Open the "sample_analyze_invoices.py" file and insert the provided code sample into your application.
    3) At a command prompt, use the following code to run the Python code: 
       python sample_analyze_invoices.py
"""

import os
import pandas as pd
from datetime import datetime, timedelta
import time
import numpy as np
import re
import json
import gpt_doc_intelligence_entity_extraction as part
import Statement_entity_extraction as stmt

# def keep_only_price(final_entities):
#     for column_name in ['Shipping',"Freight"]:    
#         shipping_list=list(final_entities[column_name])
#         final_shipping_list=[]
#         for index,shipping_values in enumerate(shipping_list):
            
#             pattern = r'(?:\$|£|€)\s*\d+(?:,\d{3})*(?:\.\d{2})?|\b\d+(?:,\d{3})*(?:\.\d{2})?\b'
#             # Find all matches in the text
#             if shipping_values:
#                 prices = re.findall(pattern, shipping_values)
#                 if '.' in prices[0] or '$' in prices[0]:
#                     prices=prices
#                 else:
#                     prices=[]
                    
#             else:
#                 prices=[]
#             if len(prices)>0:
#                 final_shipping_list.append(prices[0])
#             else:
#                 final_shipping_list.append("")
#         final_entities[column_name]=final_shipping_list
#     return final_entities

# def keep_only_codes(final_entities):
#     for column_name in ["Sales Order/Order","BOL (Bill of Lading)","bol"]:    
#         shipping_list=list(final_entities[column_name])
#         final_shipping_list=[]
#         for index,shipping_values in enumerate(shipping_list):
#             if shipping_values:
#                 if shipping_values.isalnum() and len(shipping_values.split(" "))==1 and not shipping_values.isalpha():
#                     final_shipping_list.append(shipping_values)
#                 else:
#                     final_shipping_list.append("")
#             else:
#                 final_shipping_list.append("")
#         final_entities[column_name]=final_shipping_list
#     return final_entities

# def postprocessing(final_entities):
#     #invoice_extraction_fields=['File Name',"Vendor Name","Invoice Date", "Ship to Address Name","Ship to Address Street", "Ship to Address City/State/Zip", "PO (Purchase Order)", "Invoice Total",	"Invoice No", "Part Name", "Part Description","Quantity","Extended Price", "Tax", "Shipping", "Freight", "Allowances/Discounts","Sales Order/Order","BOL (Bill of Lading)", "Additional Charges"]
#     invoice_extraction_fields=['File Name',"Vendor Name","Invoice Date", "Ship to Address Name", "Ship to Address City/State/Zip", "PO (Purchase Order)", "Invoice Total",	"Invoice No", "Part Name", "Part Description","Quantity","Extended Price", "Tax", "Shipping", "Freight", "Shipping_Freight","Allowances/Discounts","Sales Order/Order","BOL (Bill of Lading)", "Additional Charges"]
#     final_entities.rename(columns={"vendor_name":"Vendor Name","invoice_date":"Invoice Date","shipping_address_recipient":"Ship to Address Name","shipping_address":"Ship to Address City/State/Zip","purchase_order":"PO (Purchase Order)","invoice_total":"Invoice Total","invoice_id":"Invoice No","product_code":"Part Name","item_description":"Part Description","item_quantity":"Quantity","amount":"Extended Price","total_tax":"Tax","shipping":"Shipping","freight":"Freight","allowances_discounts":"Allowances/Discounts","salesorder":"Sales Order/Order","bill_of_lading":"BOL (Bill of Lading)","additional_charges":"Additional Charges"},inplace=True)
#     #final_entities["Ship to Address Street"]=""
#     print("column names are",final_entities.columns)
#     final_entities['Vendor Name']=np.where(final_entities['Vendor Name'].str.len()>final_entities['vendor_address_recipient'].str.len(),final_entities['Vendor Name'],final_entities['vendor_address_recipient'])
#     final_entities['Vendor Name']=np.where(final_entities['Vendor Name'].str.len()>final_entities['remittance_address_recipient'].str.len(),final_entities['Vendor Name'],final_entities['remittance_address_recipient'])
#     final_entities['Shipping_Freight']=np.where(final_entities['Freight'],final_entities['Freight'],final_entities['Shipping'])
#     final_entities=keep_only_price(final_entities)
#     final_entities=keep_only_codes(final_entities)
#     final_entities["BOL (Bill of Lading)"]=np.where(final_entities["BOL (Bill of Lading)"].str.len()>0,final_entities["BOL (Bill of Lading)"],final_entities["bol"])
#     final_entities=final_entities[invoice_extraction_fields]
#     return final_entities
    
from azure.core.credentials import AzureKeyCredential
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzeResult, AnalyzeDocumentRequest, DocumentAnalysisFeature

def analyze_statement(input_file,file_name,endpoint,key,azure_openai_endpoint,azure_openai_api_key,deployment_name,logger):
    not_processed_files=[]
    error_str=[]
    error_data=pd.DataFrame()
    try:
        document_intelligence_client = DocumentIntelligenceClient(endpoint=endpoint, credential=AzureKeyCredential(key))
    except Exception as e:
        logger.error("Please provide correct azure document intelligence credentials, make sure all the details are provided correctly")
    
    path_to_sample_document = input_file
    print("input file is",input_file)
    stmt_info={
                    'File Name': file_name,
                    'Vendor Name': '',
                    'Statement Date': ''
                }
    try:
        with open(path_to_sample_document, "rb") as f:
            poller = document_intelligence_client.begin_analyze_document(
                "prebuilt-invoice", analyze_request=f, locale="en-US", content_type="application/octet-stream"
            )
        statements: AnalyzeResult = poller.result()   
        result_json = statements.as_dict()
        # Save the JSON to a local file
        input_file_without_ext = '.'.join(file_name.split('.')[:-1])
        folder_path = "/".join(input_file.split('/')[:-1])+'/Temp_Json_Files/'
        os.makedirs(os.path.dirname(folder_path), exist_ok=True)
        output_json_path = folder_path+input_file_without_ext+".json"
        with open(output_json_path, "w") as output_file:
            json.dump(result_json, output_file, indent=4)
        print("Analysis result saved to:", output_json_path)
        stmt_info=stmt.extract_information_from_folder(folder_path,file_name,azure_openai_endpoint,azure_openai_api_key,logger,deployment_name)
        #if os.path.exists(output_json_path):
        os.remove(output_json_path)
        return stmt_info,error_data
    except Exception as e:
        print("Exception in extracting statement information",str(e))
        stmt_info={
                    'File Name': file_name,
                    'Vendor Name': '',
                    'Statement Date': ''
                }
        logger.error("Error Processing the file: {0} during the information extraction for Statements".format(file_name))
        not_processed_files.append(file_name)
        error_str.append(str(e))
        error_data["File Name"]=not_processed_files
        error_data["Error"]=error_str
        return stmt_info,error_data
        
def analyze_invoice(input_file,file_name,endpoint,key,azure_openai_endpoint,azure_openai_api_key,deployment_name,logger):
    

    # For how to obtain the endpoint and key, please see PREREQUISITES above.
    #endpoint = os.environ["DOCUMENTINTELLIGENCE_ENDPOINT"]
    #endpoint = "https://di-dexko.cognitiveservices.azure.com/"
    #key = "4f679fd238ce475e98bf81ecbe2ba6ff"
    # endpoint = "https://fr-dexko-dev.cognitiveservices.azure.com/"
    # key = "YOUR_AZURE_FORM_RECOGNIZER_KEY"
    
    # azure_openai_endpoint = "https://oai-dexko-dev.openai.azure.com/openai/deployments/gpt-4o/chat/completions?api-version=2024-08-01-preview"
    # azure_openai_api_key = "YOUR_AZURE_OPENAI_KEY"
    # #key = os.environ["DOCUMENTINTELLIGENCE_API_KEY"]
    # deployment_name = "gpt-4o"
    not_processed_files=[]
    error_str=[]
    error_data=pd.DataFrame()
    try:
        document_intelligence_client = DocumentIntelligenceClient(endpoint=endpoint, credential=AzureKeyCredential(key))
    except Exception as e:
        logger.error("Please provide correct azure document intelligence credentials, make sure all the details are provided correctly")
        
    # Analyze a document at a URL:
    #invoiceUrl = "https://github.com/Azure-Samples/cognitive-services-REST-api-samples/raw/master/curl/form-recognizer/rest-api/invoice.pdf"
    # Replace with your actual invoiceUrl:
    # If you use the URL of a public website, to find more URLs, please visit: https://aka.ms/more-URLs 
    # If you analyze a document in Blob Storage, you need to generate Public SAS URL, please visit: https://aka.ms/create-sas-tokens
    # poller = document_intelligence_client.begin_analyze_document(
    #     "prebuilt-invoice",
    #     AnalyzeDocumentRequest(url_source=invoiceUrl)
    # )       
    
    # # If analyzing a local document, remove the comment markers (#) at the beginning of these 8 lines.
    # # Delete or comment out the part of "Analyze a document at a URL" above.
    # # Replace <path to your sample file>  with your actual file path.
    path_to_sample_document = input_file
    print("input file is",input_file)
    part_info=pd.DataFrame([{
        'File Name': file_name,
        'Vendor Name': '',
        'Invoice Date': '',
        'Delivery Name': '',
        'Street Address': '',
        'City/State/Zip': '',
        'PurchId': '',
        'Invoice Amount': '',
        'InvoiceId': '',
        'Part #': '',
        'Part Description': '',
        'Quantity': '',
        'Extended Price': '',
        'SumTax': '',
        'Shipping': '',
        'Freight': '',
        'Allowances/Discounts': '',
        'Sales Order/Order': '',
        'BOL (Bill of Lading)': '',
        'Additional Charges': ''
    }])
    try:
        with open(path_to_sample_document, "rb") as f:
            poller = document_intelligence_client.begin_analyze_document(
                "prebuilt-invoice", analyze_request=f, locale="en-US", content_type="application/octet-stream")
            # poller = document_intelligence_client.begin_analyze_document(
            #     "prebuilt-invoice", analyze_request=f, locale="en-US", content_type="application/octet-stream",features=[DocumentAnalysisFeature.QUERY_FIELDS],query_fields=query_fields
            # )
        invoices: AnalyzeResult = poller.result()   
        result_json = invoices.as_dict()
        # Save the JSON to a local file
        input_file_without_ext = '.'.join(file_name.split('.')[:-1])
        folder_path = "/".join(input_file.split('/')[:-1])+'/Temp_Json_Files/'
        os.makedirs(os.path.dirname(folder_path), exist_ok=True)
        output_json_path = folder_path+input_file_without_ext+".json"
        with open(output_json_path, "w") as output_file:
            json.dump(result_json, output_file, indent=4)
        print("Analysis result saved to:", output_json_path)
        part_info=part.extract_information_from_folder(folder_path,file_name,azure_openai_endpoint,azure_openai_api_key,logger,deployment_name)
        #if os.path.exists(output_json_path):
        os.remove(output_json_path)
        #exit()
        # [START analyze_invoices]
        final_output=[]
        if invoices.documents:
            for idx, invoice in enumerate(invoices.documents):
                print(f"--------Analyzing invoice --------")
                vendor_name_list,vendor_address_list,vendor_address_recipient_list,invoice_id_list,invoice_date_list,invoice_total_list=[],[],[],[],[],[]
                purchase_order_list,billing_address_list,billing_address_recipient_list,shipping_address_list,shipping_address_recipient_list=[],[],[],[],[]
                item_description_list,item_quantity_list,unit_list,unit_price_list,product_code_list,item_date_list=[],[],[],[],[],[]
                tax_list,amount_list,total_tax_list,amount_due_list=[],[],[],[]
                shipping_list,freight_list,allowances_discounts_list,salesorder_list,bol_list,bill_of_lading_list,additional_charges_list=[],[],[],[],[],[],[]
                customer_name_list,customer_address_list,customer_id_list,due_date_list = [],[],[],[]
                customer_address_recipient_list,previous_unpaid_balance_list = [],[]
                previous_unpaid_balance_list,amount_due_list,service_start_date_list=[],[],[]
                service_end_date_list, service_address_list, remittance_address_list,service_address_recipient_list,remittance_address_recipient_list = [],[],[],[],[]
                #print(invoice.fields)
                vendor_name_conf,vendor_address_conf,vendor_address_recipient_conf,customer_name_conf,customer_id_conf,customer_address_conf=[],[],[],[],[],[]
                customer_address_recipient_conf,invoice_id_conf,invoice_date_conf,invoice_total_conf,due_date_conf=[],[],[],[],[]
                purchase_order_conf,billing_address_conf,billing_address_recipient_conf,shipping_address_conf,shipping_address_recipient_conf=[],[],[],[],[]
                item_description_conf,item_quantity_conf,unit_conf,unit_price_conf,product_code_conf,item_date_conf,tax_conf,amount_conf=[],[],[],[],[],[],[],[]
                total_tax_conf,previous_unpaid_balance_conf,amount_due_conf,service_start_date_conf,service_end_date_conf,service_address_conf=[],[],[],[],[],[]
                service_address_recipient_conf,remittance_address_conf,remittance_address_recipient_conf,shipping_conf,freight_conf,allowances_discounts_conf=[],[],[],[],[],[]
                salesorder_conf,bol_conf,bill_of_lading_conf,additional_charges_conf=[],[],[],[]
                if invoice.fields:
                    vendor_name = invoice.fields.get("VendorName")
                    if vendor_name:
                        vendor_name_list.append(vendor_name.get('content'))
                        #print(f"Vendor Name: {vendor_name.get('content')} has confidence: {vendor_name.get('confidence')}")
                        vendor_name_conf.append(vendor_name.get('confidence'))
                    vendor_address = invoice.fields.get("VendorAddress")
                    if vendor_address:
                        vendor_address_list.append(vendor_address.get('content'))
                        # print(
                        #     f"Vendor Address: {vendor_address.get('content')} has confidence: {vendor_address.get('confidence')}"
                        # )
                        vendor_address_conf.append(vendor_address.get('confidence'))
                    vendor_address_recipient = invoice.fields.get("VendorAddressRecipient")
                    if vendor_address_recipient:
                        vendor_address_recipient_list.append(vendor_address_recipient.get('content'))
                        # print(
                        #     f"Vendor Address Recipient: {vendor_address_recipient.get('content')} has confidence: {vendor_address_recipient.get('confidence')}"
                        # )
                        vendor_address_recipient_conf.append(vendor_address_recipient.get('confidence'))
                    customer_name = invoice.fields.get("CustomerName")
                    if customer_name:
                        # print(
                        #     f"Customer Name: {customer_name.get('content')} has confidence: {customer_name.get('confidence')}"
                        # )
                        customer_name_list.append(customer_name.get('content'))
                        customer_name_conf.append(customer_name.get('confidence'))
                    customer_id = invoice.fields.get("CustomerId")
                    if customer_id:
                        # print(f"Customer Id: {customer_id.get('content')} has confidence: {customer_id.get('confidence')}")
                        customer_id_list.append(customer_id.get('content'))
                        customer_id_conf.append(customer_id.get('confidence'))
                    customer_address = invoice.fields.get("CustomerAddress")
                    if customer_address:
                        # print(
                        #     f"Customer Address: {customer_address.get('content')} has confidence: {customer_address.get('confidence')}"
                        # )
                        customer_address_list.append(customer_address.get('content'))
                        customer_address_conf.append(customer_address.get('confidence'))
                    customer_address_recipient = invoice.fields.get("CustomerAddressRecipient")
                    if customer_address_recipient:
                        # print(
                        #     f"Customer Address Recipient: {customer_address_recipient.get('content')} has confidence: {customer_address_recipient.get('confidence')}"
                        # )
                        customer_address_recipient_list.append(customer_address_recipient.get('content'))
                        customer_address_recipient_conf.append(customer_address_recipient.get('confidence'))
                    invoice_id = invoice.fields.get("InvoiceId")
                    if invoice_id:
                        invoice_id_list.append(invoice_id.get('content'))
                        #print(f"Invoice Id: {invoice_id.get('content')} has confidence: {invoice_id.get('confidence')}")
                        invoice_id_conf.append(invoice_id.get('confidence'))
                    invoice_date = invoice.fields.get("InvoiceDate")
                    if invoice_date:
                        invoice_date_list.append(invoice_date.get('content'))
                        invoice_date_conf.append(invoice_date.get('confidence'))
                        #print(
                        #     f"Invoice Date: {invoice_date.get('content')} has confidence: {invoice_date.get('confidence')}"
                        # )
                        #invoice_date_conf.append(invoice_date.get('confidence'))
                    invoice_total = invoice.fields.get("InvoiceTotal")
                    if invoice_total:
                        invoice_total_list.append(invoice_total.get('content'))
                        invoice_total_conf.append(invoice_total.get('confidence'))
                        # print(
                        #     f"Invoice Total: {invoice_total.get('content')} has confidence: {invoice_total.get('confidence')}"
                        # )
                    due_date = invoice.fields.get("DueDate")
                    if due_date:
                    #     #print(f"Due Date: {due_date.get('content')} has confidence: {due_date.get('confidence')}")
                        due_date_list.append(due_date.get('content'))
                        due_date_conf.append(due_date.get('confidence'))
                    purchase_order = invoice.fields.get("PurchaseOrder")
                    if purchase_order:
                        purchase_order_list.append(purchase_order.get('content'))
                        purchase_order_conf.append(purchase_order.get('confidence'))
                        # print(
                        #     f"Purchase Order: {purchase_order.get('content')} has confidence: {purchase_order.get('confidence')}"
                        # )
                    billing_address = invoice.fields.get("BillingAddress")
                    if billing_address:
                        billing_address_list.append(billing_address.get('content'))
                        billing_address_conf.append(billing_address.get('confidence'))
                        # print(
                        #     f"Billing Address: {billing_address.get('content')} has confidence: {billing_address.get('confidence')}"
                        # )
                    billing_address_recipient = invoice.fields.get("BillingAddressRecipient")
                    if billing_address_recipient:
                        billing_address_recipient_list.append(billing_address_recipient.get('content'))
                        billing_address_recipient_conf.append(billing_address_recipient.get('confidence'))
                        # print(
                        #     f"Billing Address Recipient: {billing_address_recipient.get('content')} has confidence: {billing_address_recipient.get('confidence')}"
                        # )
                    shipping_address = invoice.fields.get("ShippingAddress")
                    if shipping_address:
                        shipping_address_list.append(shipping_address.get('content'))
                        shipping_address_conf.append(shipping_address.get('confidence'))
                        # print(
                        #     f"Shipping Address: {shipping_address.get('content')} has confidence: {shipping_address.get('confidence')}"
                        # )
                    shipping_address_recipient = invoice.fields.get("ShippingAddressRecipient")
                    if shipping_address_recipient:
                        shipping_address_recipient_list.append(shipping_address_recipient.get('content'))
                        shipping_address_recipient_conf.append(shipping_address_recipient.get('confidence'))
                        # print(
                        #     f"Shipping Address Recipient: {shipping_address_recipient.get('content')} has confidence: {shipping_address_recipient.get('confidence')}"
                        # )
                    print("Invoice items:")
                    items = invoice.fields.get("Items")
                    if items:
                        for idx, item in enumerate(items.get("valueArray")):
                            
                            if item and item.get("valueObject"):
                                #print(f"...Item #{idx + 1}")
                                item_description = item.get("valueObject").get("Description")
                                if item_description:
                                    item_description_list.append(item_description.get('content'))
                                    item_description_conf.append(item_description.get('confidence'))
                                    # print(
                                    #     f"......Description: {item_description.get('content')} has confidence: {item_description.get('confidence')}"
                                    # )
                                else:
                                    item_description_list.append("")
                                    item_description_conf.append("")
                                item_quantity = item.get("valueObject").get("Quantity")
                                if item_quantity:
                                    item_quantity_list.append(item_quantity.get('content'))
                                    item_quantity_conf.append(item_quantity.get('confidence'))
                                    # print(
                                    #     f"......Quantity: {item_quantity.get('content')} has confidence: {item_quantity.get('confidence')}"
                                    # )
                                else:
                                    item_quantity_list.append("")
                                    item_quantity_conf.append("")
                                unit = item.get("valueObject").get("Unit")
                                if unit:
                                    unit_list.append(unit.get('content'))
                                    unit_conf.append(unit.get('confidence'))
                                    #print(f"......Unit: {unit.get('content')} has confidence: {unit.get('confidence')}")
                                else:
                                    unit_list.append("")
                                    unit_conf.append("")
                                unit_price = item.get("valueObject").get("UnitPrice")
                                if unit_price:
                                    unit_price_list.append(unit_price.get('content'))
                                    unit_price_conf.append(unit_price.get('confidence'))
                                    unit_price_code = (
                                        unit_price.get("valueCurrency").get("currencyCode")
                                        if unit_price.get("valueCurrency").get("currencyCode")
                                        else ""
                                    )
                                else:
                                    unit_price_list.append("")
                                    unit_price_conf.append("")
                                    # print(
                                    #     f"......Unit Price: {unit_price.get('content')}{unit_price_code} has confidence: {unit_price.get('confidence')}"
                                    # )
                                product_code = item.get("valueObject").get("ProductCode")
                                if product_code:
                                    #print("product code is latest: ",product_code.get('content'))
                                    product_code_list.append(str(product_code.get('content')))
                                    product_code_conf.append(product_code.get('confidence'))
                                    # print(
                                    #     f"......Product Code: {product_code.get('content')} has confidence: {product_code.get('confidence')}"
                                    # )
                                else:
                                    product_code_list.append("")
                                    product_code_conf.append("")
                                item_date = item.get("valueObject").get("Date")
                                if item_date:
                                    item_date_list.append(item_date.get('content'))
                                    item_date_conf.append(item_date.get('confidence'))
                                    # print(
                                    #     f"......Date: {item_date.get('content')} has confidence: {item_date.get('confidence')}"
                                    # )
                                else:
                                    item_date_list.append("")
                                    item_date_conf.append("")
                                tax = item.get("valueObject").get("Tax")
                                if tax:
                                    tax_list.append(tax.get('content'))
                                    tax_conf.append(tax.get('confidence'))
                                    #print(f"......Tax: {tax.get('content')} has confidence: {tax.get('confidence')}")
                                else:
                                    tax_list.append("")
                                    tax_conf.append("")
                                amount = item.get("valueObject").get("Amount")
                                if amount:
                                    amount_list.append(amount.get('content'))
                                    amount_conf.append(amount.get('confidence'))
                                else:
                                    amount_list.append("")
                                    amount_conf.append("")
                                    #print(f"......Amount: {amount.get('content')} has confidence: {amount.get('confidence')}")
                    # subtotal = invoice.fields.get("SubTotal")
                    # if subtotal:
                    #     #print(f"Subtotal: {subtotal.get('content')} has confidence: {subtotal.get('confidence')}")
                    total_tax = invoice.fields.get("TotalTax")
                    if total_tax:
                        total_tax_list.append(total_tax.get('content'))
                        total_tax_conf.append(total_tax.get('confidence'))
                        #print(f"Total Tax: {total_tax.get('content')} has confidence: {total_tax.get('confidence')}")
                    previous_unpaid_balance = invoice.fields.get("PreviousUnpaidBalance")
                    if previous_unpaid_balance:
                    #     # print(
                    #     #     f"Previous Unpaid Balance: {previous_unpaid_balance.get('content')} has confidence: {previous_unpaid_balance.get('confidence')}"
                    #     # )
                        previous_unpaid_balance_list.append(previous_unpaid_balance.get('content'))
                        previous_unpaid_balance_conf.append(previous_unpaid_balance.get('confidence'))
                    amount_due = invoice.fields.get("AmountDue")
                    if amount_due:
                        amount_due_list.append(amount_due.get('content'))
                        amount_due_conf.append(amount_due.get('confidence'))
                        #print(f"Amount Due: {amount_due.get('content')} has confidence: {amount_due.get('confidence')}")
                    service_start_date = invoice.fields.get("ServiceStartDate")
                    if service_start_date:
                        service_start_date_list.append(service_start_date.get('content'))
                        service_start_date_conf.append(service_start_date.get('confidence'))
                    #     # print(
                    #     #     f"Service Start Date: {service_start_date.get('content')} has confidence: {service_start_date.get('confidence')}"
                    #     # )
                    service_end_date = invoice.fields.get("ServiceEndDate")
                    if service_end_date:
                        service_end_date_list.append(service_end_date.get('content'))
                        service_end_date_conf.append(service_end_date.get('confidence'))
                    #     # print(
                    #     #     f"Service End Date: {service_end_date.get('content')} has confidence: {service_end_date.get('confidence')}"
                    #     # )
                    service_address = invoice.fields.get("ServiceAddress")
                    if service_address:
                        service_address_list.append(service_address.get('content'))
                        service_address_conf.append(service_address.get('confidence'))
                    #     # print(
                    #     #     f"Service Address: {service_address.get('content')} has confidence: {service_address.get('confidence')}"
                    #     # )
                    service_address_recipient = invoice.fields.get("ServiceAddressRecipient")
                    if service_address_recipient:
                        service_address_recipient_list.append(service_address_recipient.get('content'))
                        service_address_recipient_conf.append(service_address_recipient.get('confidence'))
                    #     # print(
                    #     #     f"Service Address Recipient: {service_address_recipient.get('content')} has confidence: {service_address_recipient.get('confidence')}"
                    #     # )
                    remittance_address = invoice.fields.get("RemittanceAddress")
                    if remittance_address:
                        remittance_address_list.append(remittance_address.get('content'))
                        remittance_address_conf.append(remittance_address.get('confidence'))
                    #     # print(
                    #     #     f"Remittance Address: {remittance_address.get('content')} has confidence: {remittance_address.get('confidence')}"
                    #     # )
                    remittance_address_recipient = invoice.fields.get("RemittanceAddressRecipient")
                    if remittance_address_recipient:
                        remittance_address_recipient_list.append(remittance_address_recipient.get('content'))
                        remittance_address_recipient_conf.append(remittance_address_recipient.get('confidence'))
                    #     # print(
                    #     #     f"Remittance Address Recipient: {remittance_address_recipient.get('content')} has confidence: {remittance_address_recipient.get('confidence')}"
                    #     # )
                    # shipping = invoice.fields.get("Shipping_Charges")
                    # if shipping:
                    #     if shipping not in total_tax_list and shipping not in invoice_total_list and shipping not in amount_list and shipping not in tax_list and shipping not in unit_price_list and shipping not in amount_due_list:
                    #         shipping_list.append(shipping.get('content'))
                    #         shipping_conf.append(shipping.get('confidence'))
                    #     # print(
                    #     #     f"shipping Address: {shipping.get('content')} has confidence: {shipping.get('confidence')}"
                    #     # )
                    # freight = invoice.fields.get("Freight_Charges")
                    # if freight:
                    #     if freight not in total_tax_list and freight not in invoice_total_list and freight not in amount_list and freight not in tax_list and freight not in unit_price_list and freight not in amount_due_list:
                    #         freight_list.append(freight.get('content'))
                    #         freight_conf.append(freight.get('confidence'))
                    #     # print(
                    #     #     f"freight: {freight.get('content')} has confidence: {freight.get('confidence')}"
                    #     # )
                    # allowances_discounts = invoice.fields.get("Allowances_Discounts")
                    # if allowances_discounts:
                    #     allowances_discounts_list.append(allowances_discounts.get('content'))
                    #     allowances_discounts_conf.append(allowances_discounts.get('confidence'))
                    #     # print(
                    #     #     f"allowances_discounts: {allowances_discounts.get('content')} has confidence: {allowances_discounts.get('confidence')}"
                    #     # )
                    # salesorder = invoice.fields.get("Sales_Order")
                    # if salesorder:
                    #     salesorder_list.append(salesorder.get('content'))
                    #     salesorder_conf.append(salesorder.get('confidence'))
                    #     # print(
                    #     #     f"salesorder: {salesorder.get('content')} has confidence: {salesorder.get('confidence')}"
                    #     # )
                    # bol = invoice.fields.get("BOL")
                    # if bol:
                    #     bol_list.append(bol.get('content'))
                    #     bol_conf.append(bol.get('confidence'))
                    #     # print(
                    #     #     f"bill_of_lading: {bill_of_lading.get('content')} has confidence: {bill_of_lading.get('confidence')}"
                    #     # )
                    # bill_of_lading = invoice.fields.get("bill_of_lading")
                    # if bill_of_lading:
                    #     bill_of_lading_list.append(bill_of_lading.get('content'))
                    #     bill_of_lading_conf.append(bill_of_lading.get('confidence'))
                    #     # print(
                    #     #     f"bill_of_lading: {bill_of_lading.get('content')} has confidence: {bill_of_lading.get('confidence')}"
                    #     # )
                    # additional_charges = invoice.fields.get("Additional_Charges")
                    # if additional_charges:
                    #     additional_charges_list.append(additional_charges.get('content'))
                    #     additional_charges_conf.append(additional_charges.get('confidence'))
                        # print(
                        #     f"additional_charges: {additional_charges.get('content')} has confidence: {additional_charges.get('confidence')}"
                        # )
                #     all_lists=["vendor_name_list","vendor_address_list","vendor_address_recipient_list","invoice_id_list","invoice_date_list","invoice_total_list",
                # "purchase_order_list","billing_address_list","billing_address_recipient_list","shipping_address_list","shipping_address_recipient_list",
                # "item_description_list","item_quantity_list","unit_list","unit_price_list","product_code_list","item_date_list"
                # "tax_list","amount_list","total_tax_list","amount_due_list",
                # "shipping_list","freight_list","allowances_discounts_list","salesorder_list","bill_of_lading_list","additional_charges_list"]
                    #all_entities=['vendor_name', 'vendor_address', 'vendor_address_recipient', 'customer_name','customer_id','customer_address','customer_address_recipient','due_date','service_start_date','service_end_date','service_address','service_address_recipient','remittance_address','remittance_address_recipient','invoice_id', 'invoice_date', 'invoice_total', 'purchase_order', 'billing_address', 'billing_address_recipient', 'shipping_address', 'shipping_address_recipient', 'item_description', 'item_quantity', 'unit', 'unit_price', 'product_code', 'item_datetax', 'amount', 'total_tax', 'amount_due', 'shipping', 'freight', 'allowances_discounts', 'salesorder', 'bill_of_lading', 'additional_charges']
                    all_entities=['File Name', 'Vendor_Name', 'vendor_name_confidence', 'vendor_address',
       'vendor_address_confidence', 'vendor_address_recipient',
       'vendor_address_recipient_confidence', 'customer_name',
       'customer_name_confidence', 'customer_id', 'customer_id_confidence',
       'customer_address', 'customer_address_confidence',
       'customer_address_recipient', 'customer_address_recipient_confidence',
       'due_date', 'due_date_confidence', 'InvoiceId',
       'invoice_id_confidence', 'Invoice Date', 'invoice_date_confidence',
       'InvoiceAmount', 'invoice_total_confidence', 'PurchId',
       'purchase_order_confidence', 'billing_address',
       'billing_address_confidence', 'billing_address_recipient',
       'billing_address_recipient_confidence', 'shipping_address_confidence',
       'Ship to Address City/State/Zip', 'Ship to Address Name',
       'shipping_address_recipient_confidence', 'Part Description_Val',
       'item_description_confidence', 'QuantityNo', 'Quantity_confidence',
       'unit', 'unit_confidence', 'Unit Price', 'unit_price_confidence',
       'PartNo #', 'product_code_confidence', 'item_date',
       'item_date_confidence', 'tax', 'tax_confidence', 'Extended Price',
       'Extended Price_confidence', 'SumTax', 'SumTax_confidence', 'amount_due',
       'amount_due_confidence', 'service_start_date',
       'service_start_date_confidence', 'service_end_date',
       'service_end_date_confidence', 'service_address',
       'service_address_confidence', 'service_address_recipient',
       'service_address_recipient_confidence', 'remittance_address',
       'remittance_address_confidence', 'remittance_address_recipient',
       'remittance_address_recipient_confidence']
                    entities_dict={}
                    entities_dict['Vendor_Name']=vendor_name_list
                    entities_dict['vendor_name_confidence']=vendor_name_conf
                    entities_dict['vendor_address']=vendor_address_list
                    entities_dict['vendor_address_confidence']=vendor_address_conf
                    entities_dict['vendor_address_recipient']=vendor_address_recipient_list
                    entities_dict['vendor_address_recipient_confidence']=vendor_address_recipient_conf
                    entities_dict['customer_name']=customer_name_list
                    entities_dict['customer_name_confidence']=customer_name_conf
                    entities_dict['customer_id']=customer_id_list
                    entities_dict['customer_id_confidence']=customer_id_conf
                    entities_dict['customer_address']=customer_address_list
                    entities_dict['customer_address_confidence']=customer_address_conf
                    entities_dict['customer_address_recipient']=customer_address_recipient_list
                    entities_dict['customer_address_recipient_confidence']=customer_address_recipient_conf
                    entities_dict['due_date']=due_date_list
                    entities_dict['due_date_confidence']=due_date_conf
                    entities_dict['InvoiceId']=invoice_id_list
                    entities_dict['invoice_id_confidence']=invoice_id_conf
                    entities_dict['Invoice Date']=invoice_date_list
                    entities_dict['invoice_date_confidence']=invoice_date_conf
                    entities_dict['InvoiceAmount']=invoice_total_list
                    entities_dict['invoice_total_confidence']=invoice_total_conf
                    entities_dict['PurchId']=purchase_order_list
                    entities_dict['purchase_order_confidence']=purchase_order_conf
                    entities_dict['billing_address']=billing_address_list
                    entities_dict['billing_address_confidence']=billing_address_conf
                    entities_dict['billing_address_recipient']=billing_address_recipient_list
                    entities_dict['billing_address_recipient_confidence']=billing_address_recipient_conf
                    entities_dict['shipping_address_confidence']=shipping_address_conf
                    entities_dict['Street address']=shipping_address_list
                    entities_dict['shipping_address_confidence']=shipping_address_conf
                    entities_dict['DeliveryName']=shipping_address_recipient_list
                    entities_dict['shipping_address_recipient_confidence']=shipping_address_recipient_conf
                    entities_dict['Part Description_Val']=item_description_list
                    entities_dict['item_description_confidence']=item_description_conf
                    entities_dict['QuantityNo']=item_quantity_list
                    entities_dict['Quantity_confidence']=item_quantity_conf
                    entities_dict['unit']=unit_list
                    entities_dict['unit_confidence']=unit_conf
                    entities_dict['unit_price']=unit_price_list
                    entities_dict['unit_price_confidence']=unit_price_conf
                    entities_dict['PartNo #']=product_code_list
                    entities_dict['product_code_confidence']=product_code_conf
                    entities_dict['item_date']=item_date_list
                    entities_dict['item_date_confidence']=item_date_conf
                    entities_dict['tax']=tax_list
                    entities_dict['tax_confidence']=tax_conf
                    entities_dict['Extended Price']=amount_list
                    entities_dict['Extended Price_confidence']=amount_conf
                    entities_dict['SumTax']=total_tax_list
                    entities_dict['SumTax_confidence']=total_tax_conf
                    entities_dict['amount_due']=amount_due_list
                    entities_dict['amount_due_confidence']=amount_due_conf
                    entities_dict['service_start_date']=service_start_date_list
                    entities_dict['service_start_date_confidence']=service_start_date_conf
                    entities_dict['service_end_date']=service_end_date_list
                    entities_dict['service_end_date_confidence']=service_end_date_conf
                    entities_dict['service_address']=service_address_list
                    entities_dict['service_address_confidence']=service_address_conf
                    entities_dict['service_address_recipient']=service_address_recipient_list
                    entities_dict['service_address_recipient_confidence']=service_address_recipient_conf
                    entities_dict['remittance_address']=remittance_address_list
                    entities_dict['remittance_address_confidence']=remittance_address_conf
                    entities_dict['remittance_address_recipient']=remittance_address_recipient_list
                    entities_dict['remittance_address_recipient_confidence']=remittance_address_recipient_conf
                    # entities_dict['shipping']=shipping_list
                    # entities_dict['shipping_confidence']=shipping_conf
                    # entities_dict['Freight']=freight_list
                    # entities_dict['Freight_confidence']=freight_conf
                    # entities_dict['allowances_discounts']=allowances_discounts_list
                    # entities_dict['allowances_discounts_confidence']=allowances_discounts_conf
                    # entities_dict['salesorder']=salesorder_list
                    # entities_dict['salesorder_confidence']=salesorder_conf
                    # entities_dict['bill_of_lading']=bill_of_lading_list
                    # entities_dict['bill_of_lading_confidence']=bill_of_lading_conf
                    # entities_dict['bol']=bol_list
                    # entities_dict['bol_confidence']=bol_conf
                    # entities_dict['additional_charges']=additional_charges_list
                    # entities_dict['additional_charges_confidence']=additional_charges_conf
                    max_value=0
                    output_data=pd.DataFrame()
                    for key,value in entities_dict.items():
                        #print(key, len(value))
                        if len(value)>max_value:
                            max_value=len(value)
                    #print("max value is",max_value)
                    for key,value in entities_dict.items():
                        #print("key and values are",key, value)
                        if(len(value)<max_value):
                            rem_value=max_value-len(value)
                            new_value=value
                            new_value.extend([np.nan for i in range(rem_value)])
                            #print("new value and its key are",key, new_value)
                        else:
                            new_value=value
                            #print("in else new value and its key are",key, new_value)
                        output_data[key]=new_value
                final_output.append(output_data)
        # [END analyze_invoices]
        final_entities=pd.concat(final_output)
        #final_entities.to_csv('/home/azureuser/Eliyaz/Results/azure_sample_di_output.csv',index=False,encoding='utf-8')
        ent_cols=list(final_entities.columns)
        final_entities['File Name']=file_name
        all_cols=['File Name']+ent_cols
        final_entities=final_entities[all_cols]
        final_entities.ffill(inplace=True)
        #print("final entities",final_entities["PartNo #"])
        #print("final entities are in doc intelligence",list(final_entities.columns),final_entities.shape)
        return final_entities,part_info, error_data
    except Exception as e:
        #all_entities=['vendor_name', 'vendor_address', 'vendor_address_recipient', 'customer_name','customer_id','customer_address','customer_address_recipient','due_date','service_start_date','service_end_date','service_address','service_address_recipient','remittance_address','remittance_address_recipient','invoice_id', 'invoice_date', 'invoice_total', 'purchase_order', 'billing_address', 'billing_address_recipient', 'shipping_address', 'shipping_address_recipient', 'item_description', 'item_quantity', 'unit', 'unit_price', 'product_code', 'item_datetax', 'amount', 'total_tax', 'amount_due', 'shipping', 'freight', 'allowances_discounts', 'salesorder', 'bill_of_lading', 'additional_charges']
        all_entities=['File Name', 'Vendor_Name', 'vendor_name_confidence', 'vendor_address', 'vendor_address_confidence', 'vendor_address_recipient', 'vendor_address_recipient_confidence', 'customer_name', 'customer_name_confidence', 'customer_id', 'customer_id_confidence', 'customer_address', 'customer_address_confidence', 'customer_address_recipient', 'customer_address_recipient_confidence', 'due_date', 'due_date_confidence', 'InvoiceId', 'invoice_id_confidence', 'Invoice Date', 'invoice_date_confidence', 'InvoiceAmount', 'invoice_total_confidence', 'PurchId', 'purchase_order_confidence', 'billing_address', 'billing_address_confidence', 'billing_address_recipient', 'billing_address_recipient_confidence', 'shipping_address_confidence', 'Street address', 'DeliveryName', 'shipping_address_recipient_confidence', 'Part Description_Val', 'item_description_confidence', 'QuantityNo', 'Quantity_confidence', 'unit', 'unit_confidence', 'unit_price', 'unit_price_confidence', 'PartNo #', 'product_code_confidence', 'item_date', 'item_date_confidence', 'tax', 'tax_confidence', 'Extended Price', 'Extended Price_confidence', 'SumTax', 'SumTax_confidence', 'amount_due', 'amount_due_confidence', 'service_start_date', 'service_start_date_confidence', 'service_end_date', 'service_end_date_confidence', 'service_address', 'service_address_confidence', 'service_address_recipient', 'service_address_recipient_confidence', 'remittance_address', 'remittance_address_confidence', 'remittance_address_recipient', 'remittance_address_recipient_confidence']
        final_entities=pd.DataFrame()
        for entity in all_entities:
            final_entities[entity]=[""]
        #ent_cols=list(final_entities.columns)
        final_entities['File Name']=file_name
        #all_cols=ent_cols
        #final_entities=final_entities[all_cols]
        print("In exception: ",str(e))
        part_info=pd.DataFrame([{
        'File Name': file_name,
        'Vendor Name': '',
        'Invoice Date': '',
        'Delivery Name': '',
        'Street Address': '',
        'City/State/Zip': '',
        'PurchId': '',
        'Invoice Amount': '',
        'InvoiceId': '',
        'Part #': '',
        'Part Description': '',
        'Quantity': '',
        'Extended Price': '',
        'SumTax': '',
        'Shipping': '',
        'Freight': '',
        'Allowances/Discounts': '',
        'Sales Order/Order': '',
        'BOL (Bill of Lading)': '',
        'Additional Charges': ''
    }])
        logger.error("Error Processing the file: {0} during the information extraction of Invoices".format(file_name))
        not_processed_files.append(file_name)
        error_str.append("only pdf file format is supported")
        error_data["File Name"]=not_processed_files
        error_data["Error"]=error_str
        return final_entities,part_info, error_data

# if __name__ == "__main__":
#     from azure.core.exceptions import HttpResponseError
#     #from dotenv import find_dotenv, load_dotenv
#     start_time = datetime.now()
#     #query_fields=["Shipping_Charges","Freight_Charges","Allowances_Discounts","Sales_Order","BOL","bill_of_lading","Additional_Charges"]
#     #input_file = "/home/azureuser/Eliyaz/TestSample/IC20240731_084359_01.pdf"
#     #input_file = "/home/azureuser/Eliyaz/TestSample/IC20240731_084359_01.pdf"
#     try:
#         #load_dotenv(find_dotenv())
#         # input_folder="/home/azureuser/Eliyaz/FewSamples/"
#         # input_folder="/home/azureuser/Eliyaz/TestSamples/"
#         input_folder="/home/azureuser/Bhanuprakash/ValidationFiles/"

#         #input_folder="/home/azureuser/Eliyaz/SmallSamples/"
#         #input_folder="/home/azureuser/Eliyaz/ScannedSamples/"
#         #input_folder="/home/azureuser/Eliyaz/GoodSamples/"
#         #input_folder="/home/azureuser/Eliyaz/Invoice_Raw/"
#         final_entities_all_docs=[]
#         part_info_all_docs=[]
#         count=0
#         for file_count,input_file in enumerate(os.listdir(input_folder)):
#             file_path = os.path.join(input_folder, input_file)
#             if input_file.lower().endswith(('.pdf')):
#                 count+=1
#                 final_entities,part_info=analyze_invoice(file_path,input_file,query_fields)
#                 final_entities_all_docs.append(final_entities)
#                 part_info_all_docs.append(part_info)
#             # if(count==150):
#             #     break
#         print("total file count is",count)
#         all_docs_output=pd.concat(final_entities_all_docs)
#         all_docs_part_output=pd.concat(part_info_all_docs)
#         all_docs_output.to_csv('/home/azureuser/Bhanuprakash/Results/97DI_entityExtraction.csv',index=False,encoding='utf-8')
#         all_docs_part_output.to_csv('/home/azureuser/Bhanuprakash/Results/97DI_Sample_Part_Info.csv',index=False,encoding='utf-8')
#         #all_docs_output=postprocessing(all_docs_output)
#         #all_docs_output.to_csv('/home/azureuser/Bhanuprakash/Results/97DI_filtered_Challengineg_Invoice_AI_DI_entityExtraction.csv',index=False,encoding='utf-8')
#         # all_docs_output.to_csv('/home/azureuser/Eliyaz/Results/472_invoice_azure_di_output_all_fields_inc_blank_after_class.csv',index=False,encoding='utf-8')
#         end_time = datetime.now()
#         total_time = end_time - start_time
#         print(f"[INFO] Total script execution time: {total_time}")
#     except HttpResponseError as error:
#         # Examples of how to check an HttpResponseError
#         # Check by error code:
#         if error.error is not None:
#             if error.error.code == "InvalidImage":
#                 print(f"Received an invalid image error: {error.error}")
#             if error.error.code == "InvalidRequest":
#                 print(f"Received an invalid request error: {error.error}")
#             # Raise the error again after printing it
#             raise
#         # If the inner error is None and then it is possible to check the message to get more information:
#         if "Invalid request".casefold() in error.message.casefold():
#             print(f"Uh-oh! Seems there was an invalid request: {error}")
#         # Raise the error again
#         raise

# Next steps:
# Learn more about Invoice model: https://aka.ms/concept-invoice
# Find more sample code: https://aka.ms/doc-intelligence-samples
