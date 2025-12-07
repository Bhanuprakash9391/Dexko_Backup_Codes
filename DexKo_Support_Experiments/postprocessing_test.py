import pandas as pd
import numpy as np
import re

def keep_only_price(final_entities):
    entity_price_check_columns=["InvoiceAmount","Quantity","Extended Price","SumTax","Freight"]
    for column_name in entity_price_check_columns:
        final_entities[column_name]=final_entities[column_name].astype("str")
        shipping_list=list(final_entities[column_name])
        final_shipping_list=[]
        prices=[]
        for index,shipping_values in enumerate(shipping_list):
            pattern = r'[\d\s.,]*\d'
            
            if shipping_values and not pd.isnull(shipping_values):
                shipping_values=re.sub(r"[$,']","",shipping_values)
                prices = re.findall(pattern, shipping_values)
                
                if len(prices)>0:
                    prices=prices
            else:
                prices=[]
            
            if len(prices)>0:
                prices_val=prices[0]
                if "Quantity" in column_name:
                    prices_val=prices[0].split("\n")
                    if(len(prices_val)>0):
                        prices_val=prices_val[0]
                price_trimmed=re.sub(r"[\s$,\n]","",prices_val)
                
                if '-' in shipping_values:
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

def postprocessing(final_entities, part_info, class_info, logger, no_class=0):
    try:
        invoice_extraction_fields=['File Name',"Vendor Name","Vendor Address","Invoice Date", "DeliveryName", 
                                 "Street address", "PurchId", "InvoiceAmount", "InvoiceId", "Part #", 
                                 "Part Description", "Quantity", "Extended Price", "SumTax", "Freight"]
        
        # Fill NA values for vendor-related columns
        vendor_addr_columns=["vendor_address","remittance_address",'Vendor_Name',
                           'vendor_address_recipient','remittance_address_recipient']
        for col in vendor_addr_columns:
            final_entities[col] = final_entities[col].fillna("")

        # Priority-based vendor name selection
        final_entities['Vendor_Name'] = np.where(
            final_entities['Vendor_Name'] != '',
            final_entities['Vendor_Name'],
            np.where(
                final_entities['vendor_address_recipient'] != '',
                final_entities['vendor_address_recipient'],
                final_entities['remittance_address_recipient']
            )
        )

        # Priority-based vendor address selection
        final_entities['Vendor Address'] = np.where(
            final_entities['vendor_address'] != '',
            final_entities['vendor_address'],
            final_entities['remittance_address']
        )

        if no_class==1:
            parts_only=part_info[["File Name","Vendor Name","Part #","Part Description","Quantity",
                                "Extended Price","Delivery Name","Street Address"]].copy()
            class_info_ship_frei=class_info[["File Name","Shipping","Freight"]].copy()
            final_entities=pd.merge(final_entities,class_info_ship_frei,on=["File Name"],how="left")    
        else:
            parts_only=part_info[["File Name","Vendor Name","Part #","Part Description","Quantity",
                                "Extended Price","Delivery Name","Street Address","Shipping","Freight"]].copy()
            parts_vendor_only=part_info[["File Name","Vendor Name"]].copy()
            parts_vendor_only.rename(columns={"Vendor Name":"Part_Vendor_Name"},inplace=True)
            parts_vendor_only.drop_duplicates(inplace=True)

        final_entities=pd.merge(final_entities,parts_only,on=["File Name","Extended Price"],how="left")
        final_entities=pd.merge(final_entities,parts_vendor_only,on=["File Name"],how="left")

        # Fill NA values for required columns
        fill_na_cols=["Vendor Name","Part_Vendor_Name","Vendor_Name",'DeliveryName','Delivery Name',
                     'Street address','Street Address',"Part #","PartNo #","Part Description",
                     "Part Description_Val","Quantity","QuantityNo",'Freight','Shipping']
        for col in fill_na_cols:
            final_entities[col] = final_entities[col].fillna("")

        # Priority-based field selections
        final_entities["Part #"]=np.where(final_entities["PartNo #"]!="",
                                        final_entities["PartNo #"],
                                        final_entities["Part #"])
        
        final_entities["Part Description"]=np.where(final_entities["Part Description_Val"]!="",
                                                  final_entities["Part Description_Val"],
                                                  final_entities["Part Description"])
        
        final_entities["Quantity"]=np.where(final_entities["QuantityNo"]!="",
                                          final_entities["QuantityNo"],
                                          final_entities["Quantity"])
        
        final_entities['Freight']=np.where(final_entities['Freight']!="",
                                         final_entities['Freight'],
                                         final_entities['Shipping'])

        # Priority-based vendor name selection from all sources
        final_entities['Vendor Name'] = np.where(
            final_entities['Vendor Name'] != '',
            final_entities['Vendor Name'],
            np.where(
                final_entities['Vendor_Name'] != '',
                final_entities['Vendor_Name'],
                final_entities["Part_Vendor_Name"]
            )
        )

        final_entities['DeliveryName']=np.where(final_entities['DeliveryName']!="",
                                              final_entities['DeliveryName'],
                                              final_entities['Delivery Name'])
        
        final_entities['Street address']=np.where(final_entities['Street address']!="",
                                                final_entities['Street address'],
                                                final_entities['Street Address'])

        # Process prices
        final_entities = keep_only_price(final_entities)
        
        # Select final fields and remove duplicates
        final_entities = final_entities[invoice_extraction_fields]
        final_entities.drop_duplicates(inplace=True)
        final_entities = final_entities.groupby('File Name').apply(lambda x: x.ffill().bfill())
        
        return final_entities

    except Exception as e:
        logger.error("There is an issue in postprocessing of the entities, Please check once: {0}".format(str(e)))
        if final_entities.shape[0]>0 and parts_only.shape[0]>0:
            invoice_extraction_fields=['File Name',"Vendor Name","Vendor Address","Invoice Date", 
                                    "DeliveryName", "Street address", "PurchId", "InvoiceAmount", 
                                    "InvoiceId", "Part #", "Part Description", "Quantity", 
                                    "Extended Price", "SumTax", "Freight"]
            
            parts_only=part_info[["File Name","Vendor Name","Part #","Part Description","Quantity",
                                "Extended Price","Shipping","Freight"]].copy()
            
            # Priority-based vendor selections in exception handling
            final_entities['Vendor_Name'] = np.where(
                final_entities['Vendor_Name'] != '',
                final_entities['Vendor_Name'],
                np.where(
                    final_entities['vendor_address_recipient'] != '',
                    final_entities['vendor_address_recipient'],
                    final_entities['remittance_address_recipient']
                )
            )
            
            final_entities['Vendor Address'] = np.where(
                final_entities['vendor_address'] != '',
                final_entities['vendor_address'],
                final_entities['remittance_address']
            )

            final_entities=pd.merge(final_entities,parts_only,on=["File Name","Extended Price"],how="left")
            
            # Priority-based field selections in exception handling
            final_entities["Part #"]=np.where(final_entities["PartNo #"]!="",
                                            final_entities["PartNo #"],
                                            final_entities["Part #"])
            
            final_entities["Part Description"]=np.where(final_entities["Part Description_Val"]!="",
                                                      final_entities["Part Description_Val"],
                                                      final_entities["Part Description"])
            
            final_entities["Quantity"]=np.where(final_entities["QuantityNo"]!="",
                                              final_entities["QuantityNo"],
                                              final_entities["Quantity"])
            
            final_entities['Freight']=np.where(final_entities['Freight']!="",
                                             final_entities['Freight'],
                                             final_entities['Shipping'])
            
            final_entities['Vendor Name']=np.where(final_entities['Vendor Name']!="",
                                                 final_entities['Vendor Name'],
                                                 final_entities['Vendor_Name'])
            
            final_entities['DeliveryName']=np.where(final_entities['DeliveryName']!="",
                                                  final_entities['DeliveryName'],
                                                  final_entities['Delivery Name'])
            
            final_entities['Street address']=np.where(final_entities['Street address']!="",
                                                    final_entities['Street address'],
                                                    final_entities['Street Address'])
            
            final_entities = final_entities[invoice_extraction_fields]
            final_entities.drop_duplicates(inplace=True)
            return final_entities
            
        else:
            final_entities = pd.DataFrame()
            invoice_extraction_fields=['File Name',"Vendor Name","Vendor Address","Invoice Date", 
                                    "DeliveryName", "Street address", "PurchId", "InvoiceAmount", 
                                    "InvoiceId", "Part #", "Part Description", "Quantity", 
                                    "Extended Price", "SumTax", "Freight"]
            for entity in invoice_extraction_fields:
                final_entities[entity] = [""]
            return final_entities