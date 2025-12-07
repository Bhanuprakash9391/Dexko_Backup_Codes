import pandas as pd
import numpy as np
import re
# def keep_only_price(final_entities):
#     for column_name in ['Shipping',"Freight"]:    
#         shipping_list=list(final_entities[column_name])
#         final_shipping_list=[]
#         prices=[]
#         for index,shipping_values in enumerate(shipping_list):
            
#             pattern = r'(?:\$|£|€)\s*\d+(?:,\d{3})*(?:\.\d{2})?|\b\d+(?:,\d{3})*(?:\.\d{2})?\b'
#             # Find all matches in the text
#             if shipping_values and not pd.isnull(shipping_values):
#                 #print("shipping value is",shipping_values,type(shipping_values))
#                 prices = re.findall(pattern, shipping_values)
#                 if len(prices)>0:
#                     if '.' in prices[0] or '$' in prices[0]:
#                         prices=prices
#                     # else:
#                     #     prices=[]
                    
#             else:
#                 prices=[]
#             if len(prices)>0:
#                 final_shipping_list.append(prices[0])
#             else:
#                 final_shipping_list.append("")
#         final_entities[column_name]=final_shipping_list
#     return final_entities

def keep_only_price(final_entities):
    entity_price_check_columns=["InvoiceAmount","Quantity","Extended Price","SumTax","Freight"]
    for column_name in entity_price_check_columns:
        final_entities[column_name]=final_entities[column_name].astype("str")
        #print("column name is:",column_name)
        shipping_list=list(final_entities[column_name])
        final_shipping_list=[]
        prices=[]
        for index,shipping_values in enumerate(shipping_list):
            
            #pattern = r'(?:-\$|£|€)\s*\d+(?:,\d{3})*(?:\.\d{2})?|\b\d+(?:,\d{3})*(?:\.\d{2})?\b'
            # Find all matches in the text
            pattern = r'[\d\s.,]*\d'
            
            if shipping_values and not pd.isnull(shipping_values):
                #print("shipping value is",shipping_values,type(shipping_values))
                shipping_values=re.sub(r"[$,']","",shipping_values)
                #print("after shipping values are ",shipping_values)
                prices = re.findall(pattern, shipping_values)
                #print("prices are: ",prices)
                if len(prices)>0:
                    #if '.' in prices[0] or '$' in prices[0]:
                    prices=prices
                        
                    # else:
                    #     prices=[]
                    
            else:
                prices=[]
            
            if len(prices)>0:
                prices_val=prices[0]
                if "Quantity" in column_name:
                    prices_val=prices[0].split("\n")
                    if(len(prices_val)>0):
                        prices_val=prices_val[0]
                    # else:
                    #     prices_val=prices[0]
                price_trimmed=re.sub(r"[\s$,\n]","",prices_val)
                #price_trimmed=re.sub(r",","",price_trimmed)
                #price_trimmed=re.sub(r"\n","",price_trimmed)
                #final_shipping_list.append(prices[0])
                if '-' in shipping_values:
                    # if '-'==shipping_values[-1]:
                    #     price_trimmed=str(float(price_trimmed))+'-'
                    # else:
                    #     price_trimmed='-'+str(float(price_trimmed))
                    try:
                        price_trimmed='-'+str(float(price_trimmed))
                    except:
                        price_trimmed='-'+str(price_trimmed)
                else:
                    try:
                        price_trimmed=str(float(price_trimmed))
                    except:
                        price_trimmed=str(price_trimmed)
                        check_dot=price_trimmed.split('.')
                        if len(check_dot)>2:
                            price_trimmed=re.sub(r"(\d*\.\d*)\1+",r"\1",price_trimmed)
                final_shipping_list.append(price_trimmed)
            else:
                final_shipping_list.append("")
        
        final_entities[column_name]=final_shipping_list
    return final_entities


def keep_only_codes(final_entities):
    for column_name in ["Sales Order/Order","BOL (Bill of Lading)","bol"]:    
        
        shipping_list=list(final_entities[column_name].astype('str'))
        final_shipping_list=[]
        for index,shipping_values in enumerate(shipping_list):
            if shipping_values:
                if shipping_values.isalnum() and len(shipping_values.split(" "))==1 and not shipping_values.isalpha():
                    final_shipping_list.append(shipping_values)
                else:
                    final_shipping_list.append("")
            else:
                final_shipping_list.append("")
        final_entities[column_name]=final_shipping_list
    return final_entities

def postprocessing(final_entities,part_info,class_info,logger,no_class=0):
    try:
        #invoice_extraction_fields=['File Name',"Vendor Name","Invoice Date", "Ship to Address Name","Ship to Address Street", "Ship to Address City/State/Zip", "PO (Purchase Order)", "Invoice Total",	"Invoice No", "Part Name", "Part Description","Quantity","Extended Price", "Tax", "Shipping", "Freight", "Allowances/Discounts","Sales Order/Order","BOL (Bill of Lading)", "Additional Charges"]
        invoice_extraction_fields=['File Name',"Vendor Name","Vendor Address","Invoice Date", "DeliveryName", "Street address", "PurchId", "InvoiceAmount", "InvoiceId", "Part #", "Part Description", "Quantity", "Extended Price", "SumTax", "Freight"]
        #final_entities.rename(columns={"vendor_name":"Vendor Name","invoice_date":"Invoice Date","shipping_address_recipient":"Ship to Address Name","shipping_address":"Ship to Address City/State/Zip","purchase_order":"PO (Purchase Order)","invoice_total":"Invoice Total","invoice_id":"Invoice No","product_code":"Part Name","item_description":"Part Description","item_quantity":"Quantity","amount":"Extended Price","total_tax":"Tax","shipping":"Shipping","freight":"Freight","allowances_discounts":"Allowances/Discounts","salesorder":"Sales Order/Order","bill_of_lading":"BOL (Bill of Lading)","additional_charges":"Additional Charges"},inplace=True)
        #final_entities["Ship to Address Street"]=""
        print("column names are",final_entities.columns)
        vendor_addr_columns=["vendor_address","remittance_address",'Vendor_Name','vendor_address_recipient','remittance_address_recipient']
        for col in vendor_addr_columns:
            final_entities[col].fillna("",inplace=True)
        final_entities['Vendor_Name']=np.where(final_entities['Vendor_Name'].str.len()>final_entities['vendor_address_recipient'].str.len(),final_entities['Vendor_Name'],final_entities['vendor_address_recipient'])
        final_entities['Vendor_Name']=np.where(final_entities['Vendor_Name'].str.len()>final_entities['remittance_address_recipient'].str.len(),final_entities['Vendor_Name'],final_entities['remittance_address_recipient'])
        final_entities['Vendor Address']=np.where(final_entities['vendor_address'].str.len()>final_entities['remittance_address'].str.len(),final_entities['vendor_address'],final_entities['remittance_address'])
        #final_entities['Shipping_Freight']=np.where(final_entities['Freight'],final_entities['Freight'],final_entities['Shipping'])
        #final_entities["BOL (Bill of Lading)"]=np.where(final_entities["BOL (Bill of Lading)"].str.len()>0,final_entities["BOL (Bill of Lading)"],final_entities["bol"])
        #part_info["File Name"]=part_info["File Name"].str.replace(".json",".pdf")
        if no_class==1:
            parts_only=part_info[["File Name","Vendor Name","Part #","Part Description","Quantity","Extended Price","Delivery Name","Street Address"]].copy()
            class_info_ship_frei=class_info[["File Name","Shipping","Freight"]].copy()
            final_entities=pd.merge(final_entities,class_info_ship_frei,on=["File Name"],how="left")    
        else:
            parts_only=part_info[["File Name","Vendor Name","Part #","Part Description","Quantity","Extended Price","Delivery Name","Street Address","Shipping","Freight"]].copy()
            parts_vendor_only=part_info[["File Name","Vendor Name"]].copy()
            parts_vendor_only.rename(columns={"Vendor Name":"Part_Vendor_Name"},inplace=True)
            parts_vendor_only.drop_duplicates(inplace=True)
            #print("part cols are",parts_only.columns)
        #final_entities=keep_only_codes(final_entities)
        final_entities=pd.merge(final_entities,parts_only,on=["File Name","Extended Price"],how="left")
        final_entities=pd.merge(final_entities,parts_vendor_only,on=["File Name"],how="left")
        #final_entities.to_csv("/home/azureuser/Eliyaz/Results/12_24_L_Small_test_merge_all_data.csv",index=False,encoding="utf-8")
        #final_entities.fillna("",inplace=True)
        # final_entities["Vendor_Name"].fillna("",inplace=True)
        # final_entities[""].fillna("",inplace=True)
        # final_entities[""].fillna("",inplace=True)
        fill_na_cols=["Vendor Name","Part_Vendor_Name","Vendor_Name",'DeliveryName','Delivery Name','Street address','Street Address',"Part #","PartNo #","Part Description","Part Description_Val","Quantity","QuantityNo",'Freight','Shipping']
        for col in fill_na_cols:
            final_entities[col].fillna("",inplace=True)
        final_entities["Part #"]=np.where(final_entities["PartNo #"],final_entities["PartNo #"],final_entities["Part #"])
        final_entities["Part Description"]=np.where(final_entities["Part Description_Val"],final_entities["Part Description_Val"],final_entities["Part Description"])
        final_entities["Quantity"]=np.where(final_entities["QuantityNo"]!="",final_entities["QuantityNo"],final_entities["Quantity"])
        #print("final cols are",final_entities.columns)
        final_entities['Freight']=np.where(final_entities['Freight']!="",final_entities['Freight'],final_entities['Shipping'])
        final_entities['Vendor Name_Len']=final_entities['Vendor Name'].str.len()
        final_entities['Vendor_Name_Len']=final_entities['Vendor_Name'].str.len()
        final_entities['Vendor Name']=np.where(final_entities['Vendor Name'].str.len()>final_entities['Vendor_Name'].str.len(),final_entities['Vendor Name'],final_entities['Vendor_Name'])
        final_entities['Vendor Name']=np.where(final_entities['Vendor Name'].str.len()>final_entities["Part_Vendor_Name"].str.len(),final_entities['Vendor Name'],final_entities["Part_Vendor_Name"])
        final_entities['DeliveryName']=np.where(final_entities['DeliveryName']!="",final_entities['DeliveryName'],final_entities['Delivery Name'])
        final_entities['Street address']=np.where(final_entities['Street address']!="",final_entities['Street address'],final_entities['Street Address'])
        #final_entities=keep_only_price(final_entities)
        #final_entities.to_csv("/home/azureuser/Eliyaz/Results/12_24_L_Small_test_merge_latest_vendor_data.csv",index=False,encoding="utf-8")
        final_entities=final_entities[invoice_extraction_fields]
        final_entities.drop_duplicates(inplace=True)
        final_entities.groupby('File Name').apply(lambda x:x.ffill().bfill())
        #dups_subset=['File Name',"Vendor Name","Invoice Date", "DeliveryName", "Street address", "PurchId", "InvoiceAmount", "InvoiceId", "Part Description", "Quantity", "Extended Price", "SumTax", "Freight"]
        #final_entities.sort_values(by=['File Name',"Part #"],na_position='last',inplace=True)
        #final_entities.drop_duplicates(subset=dups_subset,keep='first',inplace=True)
        return final_entities
    except Exception as e:
        logger.error("There is an issue in postprocessing of the entities, Please check once: {0}".format(str(e)))
        if final_entities.shape[0]>0 and parts_only.shape[0]>0:
            invoice_extraction_fields=['File Name',"Vendor Name","Vendor Address","Invoice Date", "DeliveryName", "Street address", "PurchId", "InvoiceAmount", "InvoiceId", "Part #", "Part Description", "Quantity", "Extended Price", "SumTax", "Freight"]
            parts_only=part_info[["File Name","Vendor Name","Part #","Part Description","Quantity","Extended Price","Shipping","Freight"]].copy()
            final_entities['Vendor_Name']=np.where(final_entities['Vendor_Name'].str.len()>final_entities['vendor_address_recipient'].str.len(),final_entities['Vendor_Name'],final_entities['vendor_address_recipient'])
            final_entities['Vendor_Name']=np.where(final_entities['Vendor_Name'].str.len()>final_entities['remittance_address_recipient'].str.len(),final_entities['Vendor_Name'],final_entities['remittance_address_recipient'])
            final_entities['Vendor Address']=np.where(final_entities['vendor_address'].str.len()>final_entities['remittance_address'].str.len(),final_entities['vendor_address'],final_entities['remittance_address'])
            final_entities=pd.merge(final_entities,parts_only,on=["File Name","Extended Price"],how="left")
            final_entities["Part #"]=np.where(final_entities["PartNo #"],final_entities["PartNo #"],final_entities["Part #"])
            final_entities["Part Description"]=np.where(final_entities["Part Description_Val"],final_entities["Part Description_Val"],final_entities["Part Description"])
            final_entities["Quantity"]=np.where(final_entities["QuantityNo"]!="",final_entities["QuantityNo"],final_entities["Quantity"])
            final_entities['Freight']=np.where(final_entities['Freight']!="",final_entities['Freight'],final_entities['Shipping'])
            final_entities['Vendor Name']=np.where(final_entities['Vendor Name']!="",final_entities['Vendor Name'],final_entities['Vendor_Name'])
            final_entities['DeliveryName']=np.where(final_entities['DeliveryName']!="",final_entities['DeliveryName'],final_entities['Delivery Name'])
            final_entities['Street address']=np.where(final_entities['Street address']!="",final_entities['Street address'],final_entities['Street Address'])
            final_entities=final_entities[invoice_extraction_fields]
            final_entities.drop_duplicates(inplace=True)
            # dups_subset=['File Name',"Vendor Name","Invoice Date", "DeliveryName", "Street address", "PurchId", "InvoiceAmount", "InvoiceId", "Part Description", "Quantity", "Extended Price", "SumTax", "Freight"]
            # final_entities.sort_values(by=['File Name',"Part #"],na_position='last',inplace=True)
            # final_entities.drop_duplicates(subset=dups_subset,keep='first',inplace=True)
            return final_entities
        else:
            final_entities=pd.DataFrame()
            invoice_extraction_fields=['File Name',"Vendor Name","Vendor Address","Invoice Date", "DeliveryName", "Street address", "PurchId", "InvoiceAmount", "InvoiceId", "Part #", "Part Description", "Quantity", "Extended Price", "SumTax", "Freight"]
            for entity in invoice_extraction_fields:
                final_entities[entity]=[""]
            return final_entities

# all_docs_output=pd.read_csv("/home/azureuser/DexKoAI_IE/Results/Invoice_AI_DI_Information_Extraction.csv")
# all_docs_part_output=pd.read_csv("/home/azureuser/DexKoAI_IE/Results/LLM_Part_Info.csv")
# class_info=pd.read_excel("/home/azureuser/DexKoAI_IE/Results/DocumentClassification_Output.xlsx")
# final_output_after_post_process_file = '/home/azureuser/DexKoAI_IE/Results/postprocessing_final_output.csv'
# all_docs_output=postprocessing(all_docs_output,all_docs_part_output,class_info,0)
# all_docs_output.to_csv(final_output_after_post_process_file,index=False,encoding='utf-8')