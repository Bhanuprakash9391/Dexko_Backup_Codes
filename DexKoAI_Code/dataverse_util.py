import msal
import requests 
import json
import logging
from msal import ConfidentialClientApplication
import time
import pandas as pd
import numpy as np
import uuid
from requests import Request
from datetime import datetime

def getAuthenticatedSession(envJson: str):

    config = json.load(open(envJson))

    environmentURI = config["environmentURI"]
    scope = [environmentURI + '/' + config["scopeSuffix"]]
    #clientID = config["clientID"]
    authority = config["authorityBase"] + config["tenantID"]

    # app = msal.PublicClientApplication(
    #     clientID, authority=authority,
    #     # allow_broker=True,  # If opted in, you will be guided to meet the prerequisites, when applicable
    #                         # See also: https://docs.microsoft.com/en-us/azure/active-directory/develop/scenario-desktop-acquire-token-wam#wam-value-proposition
    #     )
    app = ConfidentialClientApplication(
        client_id=config["clientID"],
        client_credential=config["clientsecret"],
        authority=authority)

    # The pattern to acquire a token looks like this.
    result = None

    logging.info("Obtaining new token from AAD.")
    #print("A local browser window will open for you to sign in. CTRL+C to cancel.")
    result = app.acquire_token_for_client(scopes=scope)
    # result = app.acquire_token_interactive(  # Only works if your app is registered with redirect_uri as http://localhost
    #     scope,
    #     #parent_window_handle=...,  # If broker is enabled, you will be guided to provide a window handle
    #     # login_hint=username,  # Optional.
    #         # If you know the username ahead of time, this parameter can pre-fill
    #         # the username (or email address) field of the sign-in page for the user,
    #         # Often, apps use this parameter during reauthentication,
    #         # after already extracting the username from an earlier sign-in
    #         # by using the preferred_username claim from returned id_token_claims.

    #     # prompt=msal.Prompt.SELECT_ACCOUNT,  # Or simply "select_account". Optional. It forces to show account selector page
    #     #prompt=msal.Prompt.CREATE,  # Or simply "create". Optional. It brings user to a self-service sign-up flow.
    #         # Prerequisite: https://docs.microsoft.com/en-us/azure/active-directory/external-identities/self-service-sign-up-user-flow
    #     )
    #print("result is :",result)
    if "access_token" in result:
        # Calling graph using the access token
        print("Token received successfully")
        session = requests.Session()
        session.headers.update(dict(Authorization='Bearer {}'.format(result['access_token'])))
        session.headers.update({'OData-MaxVersion': '4.0', 'OData-Version': '4.0', 'If-None-Match': 'null', 'Accept': 'application/json'})

        return session, environmentURI

    else:
        print(result("error"))
        print(result("error_description"))
        print(result("correlation_id"))

def check_connection_to_dataverse(json_connection_details):
    #SPN-SS-DATAVERSE-CRUD-ACCESS
    #VALUE YOUR_CLIENT_SECRET
    #SECRET ID f287ddc1-a5a8-4d50-bc3a-104b0f8eab38
    # Getting access token.
    authentication = getAuthenticatedSession(json_connection_details)
    session = authentication[0]
    environmentURI = authentication[1]

    # a test request to the URI
    request_uri = f'{environmentURI}api/data/v9.2/systemusers?$top=1&$select=internalemailaddress'

    r = session.get(request_uri)

    if r.status_code != 200:
        print("Request failed. Error code:")
        raw = r.content.decode('utf-8')
        print(raw)

    else:
        print("Connection successful")
        return r

def pull_data_from_table(json_connection_details,table_name):
# Getting access token.
    authentication = getAuthenticatedSession(json_connection_details)
    session = authentication[0]
    environmentURI = authentication[1]
    # an example download request to the URI
    #request_uri = f'{environmentURI}api/data/v9.2/{table_name}?$top=100&$select=dexko_accountnumber'
    request_uri = f"{environmentURI}api/data/v9.2/{table_name}"
    #request_uri = f"{environmentURI}api/data/v9.2/"
    r = session.get(request_uri)

    if r.status_code != 200:
        print("Request failed. Error code:",r)

    else:
        print("Request successful")

    raw = json.dumps(json.loads(r.content.decode('utf-8')), indent = True)
    # Writing to output.json
    with open("/home/azureuser/Eliyaz/table_data_new_line_items.json", "w") as outfile:
        outfile.write(raw)


def push_data_to_table_batch(json_connection_details,table_name,csv_path,batch_size=500):
    
    # The Pandas data types of the columns imported to avoid import issues
    # dtypes = {
    #     "parentcustomerid_account@odata.bind": "object",
    #     "lastname": "object",
    #     "firstname": "object"
    # }
    #dexko_accountnumber	dexko_branchlocation	dexko_deliveryname	exchangerate	dexko_extendedprice	dexko_extendedprice_base	dexko_filename	dexko_filetype	dexko_freight	dexko_freight_base	importsequencenumber	dexko_invoiceamount	dexko_invoiceamount_base	dexko_invoicedate	dexko_invoiceid	dexko_purchaseid	dexko_read	statuscode	statecode	dexko_streetaddress	dexko_sumtax	dexko_sumtax_base	timezoneruleversionnumber	utcconversiontimezonecode	dexko_vendoraddress	dexko_vendorname
    # Getting access token.
    authentication = getAuthenticatedSession(json_connection_details)
    session = authentication[0]
    environmentURI = authentication[1]
    # choose how you would like to act on errors
    session.headers.update({"Prefer" : "odata.continue-on-error"})

    # the post uri
    batch_uri = f'{environmentURI}api/data/v9.2/$batch'
    request_uri = f'/api/data/v9.2/{table_name}'

    base_preamble = """
    Content-Type: application/http
    Content-Transfer-Encoding: binary

    POST """ + request_uri + """ HTTP/1.1
    Content-Type: application/json; type=entry

    """

    # read the CSV and convert to dataframe
    df = pd.read_csv(csv_path)
    print("shape of df is",df)
    first = 0
    last = batch_size - 1

    resultdf = df.copy()
    resultdf['codes'] = ""
    resultdf['messages'] = ""
    resultdf['batch'] = ""

    timeStart = time.perf_counter()

    while first < len(df.index):

        boundary = f"batch_{str(uuid.uuid4())}"
        session.headers.update({"Content-Type" : f'multipart/mixed; boundary="{boundary}"'})
        boundary = ("--"+boundary).encode()
        preamble = boundary + base_preamble.encode()

        requestdf = df.loc[first:last]
        body = "".encode()
        records = json.loads(requestdf.to_json(orient = "records"))

        for record in records:
            body = body + preamble + json.dumps(record).encode()

        body = body + "\n".encode() + boundary + "--".encode()

        req = Request(
            'POST', 
            batch_uri, 
            data = body, 
            headers = session.headers
            ).prepare()

        r = session.send(req)

        response = r.content.decode('utf-8')
        delimiter = response[0:52]

        responses = response.split(delimiter)
        print("response is",responses)
        codes = []
        messages = []

        for i in range(1,len(responses)-1):
            responses[i] = responses[i].removeprefix("\r\nContent-Type: application/http\r\nContent-Transfer-Encoding: binary\r\n\r\nHTTP/1.1 ")
            responses[i] = responses[i].split('\r\n',1)
            codes.append(responses[i][0])
            messages.append(responses[i][1])
            i += 1
        
        print("result df is",codes)
        resultdf.loc[first:last,'codes'] = codes
        resultdf.loc[first:last,'messages'] = messages
        resultdf.loc[first:last,'batch'] = boundary.decode()

        resultdf.loc[first:last].to_csv(f"output\{boundary.decode()}.csv")

        successes =  sum(1 for i in codes if i == "204 No Content")
        sent = len(requestdf.index)

        print(f"Records {first} : {last} sent for import. {sent - successes} failures.")

        first = last + 1
        last = min(last + batch_size,len(df.index))

    print(f'IMPORTING TOOK: {round(time.perf_counter() - timeStart,0)} SECONDS ')

def push_data_to_table(json_connection_details,table_name,df,output_json,error_file_path,line_items_table=0):
    #AttributesToReturn = "?$select=lastname" # optionally include the attributes to return, otherwise all are returned

    # The Pandas data types of the columns imported to avoid import issues
    # dtypes = {
    #     "parentcustomerid_account@odata.bind": "object",
    #     "lastname": "object",
    #     "firstname": "object"
    # }

    # read the CSV and convert to dataframe
    #df = pd.read_csv(csv_path)
    # df = pd.read_excel(csv_path)
    # df["account_number"]=df["account_number"].astype('str')
    # df_req=df[:30]
    # df_req.rename(columns={"account_number":"dexko_accountnumber","branch_number":"dexko_branchlocation","DeliveryName":"dexko_deliveryname",
    #                        "Extended Price":"dexko_extendedprice","File Name":"dexko_filename","Freight":"dexko_freight",
    #                        "InvoiceAmount":"dexko_invoiceamount","Invoice Date":"dexko_invoicedate",
    #                        "InvoiceId":"dexko_invoiceid","PurchId":"dexko_purchaseid","Street address":"dexko_streetaddress",
    #                        "SumTax":"dexko_sumtax","Vendor Address":"dexko_vendoraddress","Vendor Name":"dexko_vendorname"
    #                        },inplace=True)
    # df_req=df_req[['dexko_filename', 'dexko_vendorname', 'dexko_vendoraddress',
    #    'dexko_invoicedate', 'dexko_deliveryname', 'dexko_streetaddress',
    #    'dexko_purchaseid', 'dexko_invoiceamount', 'dexko_invoiceid', 'dexko_sumtax',
    #    'dexko_freight', 'dexko_branchlocation', 'dexko_accountnumber']].copy()
    # print(df_req.shape)
    # print(df_req.columns)
    # df_req.drop_duplicates(inplace=True)
    # print("new shape is",df_req.shape)
    #exit()
    
    # records = json.loads(df.to_json(orient = "records",double_precision=2))
    records = json.loads(df.to_json(orient = "records",double_precision=2))
    #print("records are",records)
    # Getting access token.
    authentication = getAuthenticatedSession(json_connection_details)
    session = authentication[0]
    environmentURI = authentication[1]
    session.headers.update({"Prefer" : "return=representation"})

    # the post uri
    #request_uri = f'{environmentURI}api/data/v9.2/{table_name}{AttributesToReturn}'
    request_uri = f'{environmentURI}api/data/v9.2/{table_name}'
    row = 0
    successful_updates = 0
    failures = 0
    expected_updates = len(df)
    percent_complete = 0
    timeStart = time.perf_counter()
    failed_index=[]
    failed_error=[]
    failed_record=[]
    # for index,record in enumerate(records):
    #     if line_items_table==0:
    #         #if record["dexko_quantityfloat"]!=None:
    #         #    record["dexko_quantityfloat"]=int(record["dexko_quantityfloat"])
    #     #else:
    #         if record["dexko_accountnumber"]!=None: 
    #             record["dexko_accountnumber"]=int(record["dexko_accountnumber"])
    #     #exit()
    #     print("record is",record)
    # exit()
    for index,record in enumerate(records):
        if line_items_table==0:
        #     if record["dexko_quantityfloat"]!=None: 
        #         record["dexko_quantityfloat"]=int(record["dexko_quantityfloat"])
        # else:
            if record["dexko_accountnumber"]!=None: 
                try:
                    record["dexko_accountnumber"]=str(int(record["dexko_accountnumber"]))
                except:
                    record["dexko_accountnumber"]=str(record["dexko_accountnumber"])
                
        print("record is",record)
        #exit()
        actual_record=record.copy()
        req = Request('POST', request_uri, json=record, headers = session.headers).prepare()
        r = session.send(req)
        record['HTTP_RESPONSE'] = r.status_code
        record['HTTP_CONTENT'] = json.loads(r.content.decode('utf-8'))

        if r.status_code != 201:
            failures += 1
            print("failed index is",index)
            failed_index.append(index)
            err_details=json.loads(r.content.decode('utf-8'))
            failed_error.append(err_details["error"]["message"])
            failed_record.append(actual_record)
        else:
            successful_updates +=1 


        row += 1
        if round(row/expected_updates * 100,0) != percent_complete:
            percent_complete = round(row/expected_updates * 100,0)
            #print(f"{percent_complete}% complete")

    print(f'{successful_updates} UPDATES MADE OF {expected_updates} EXPECTED UPDATES. {failures} FAILURES.') 
    print(f'IMPORTING TOOK: {round(time.perf_counter() - timeStart,0)} SECONDS ')

    error_df=pd.DataFrame()
    error_df["Index"]=failed_index
    error_df["Error_Message"]=failed_error
    error_df["Failed_Record"]=failed_record
    # Writing to output.json
    with open(output_json, "w") as outfile:
        outfile.write(json.dumps(records))
    #error_df.to_csv(error_file_path,index=False)
    return error_df
# # Parameters
# json_connection_details = "/home/azureuser/Eliyaz/dataverse_env.json"
# #table_name = "dexko_AccountsPayableInvoiceHeader"
# table_name_invoice="dexko_accountspayableinvoiceheaders"
# table_name_line_items="dexko_accountspayableinvoicelineitemses"
# #check_connection_to_dataverse(json_connection_details)
# #pull_data_from_table(json_connection_details,table_name_invoice)
# #pull_data_from_table(json_connection_details,table_name_line_items)
# #exit()
# #csv_path="/home/azureuser/Eliyaz/unique_invoices.csv"
# input_csv_path="/home/azureuser/Eliyaz/Input_Dataverse/Invoice_Information_Branch_VendorLookup_Output.xlsx"
# output_json_invoice="/home/azureuser/Eliyaz/invoice_data_return_L.json"
# output_json_line_items="/home/azureuser/Eliyaz/line_items_data_return_L.json"
# invoice_error_file_path="/home/azureuser/Eliyaz/dataverse_invoice_error.csv"
# line_item_error_file_path="/home/azureuser/Eliyaz/dataverse_line_items_error.csv"
# start_time = datetime.now()
# df = pd.read_excel(input_csv_path)
# #df["account_number"]=df["account_number"].astype('str')
# df["Quantity"]=df["Quantity"].astype('str')
# #q_neg = df["Quantity"].str.startswith("-")
# #df["Quantity"]=np.floor(pd.to_numeric(df["Quantity"],errors='coerce'))
# df["Quantity"]=pd.to_numeric(df["Quantity"],errors='coerce')
# #df["Quantity"]=df["Quantity"].astype("Int64")
# #try:
# #df.loc[q_neg, "Quantity"] *= -1
# print("Quantity is",df["Quantity"])
# df["Extended Price"]=df["Extended Price"].astype('str')
# #ep_neg = df["Extended Price"].str.startswith("-")
# df["Extended Price"]=pd.to_numeric(df["Extended Price"],errors='coerce')
# print("extended price",df["Extended Price"])
# df["dexko_filetype"]=619790000
# df["InvoiceId"]=df["InvoiceId"].str.lstrip("# ")
# #except:
# #df.loc[ep_neg, "Extended Price"] *= -1
# #exit()
# df_req=df[:100]
# #df_req=df.copy()
# df_req.rename(columns={"account_number":"dexko_accountnumber","branch_number":"dexko_branchlocation","DeliveryName":"dexko_deliveryname",
#                            "Extended Price":"dexko_amount","File Name":"dexko_filename","Freight":"dexko_freight",
#                            "InvoiceAmount":"dexko_invoiceamount","Invoice Date":"dexko_invoicedate",
#                            "InvoiceId":"dexko_invoiceid","PurchId":"dexko_purchaseid","Street address":"dexko_streetaddress",
#                            "SumTax":"dexko_sumtax","Vendor Address":"dexko_vendoraddress","Vendor Name":"dexko_vendorname",
#                            "Part Description":"dexko_partdescription","Part #":"dexko_partnumber","Quantity":"dexko_quantityfloat"
#                            },inplace=True)
# df_req_unique=df_req[['dexko_filename', 'dexko_vendorname', 'dexko_vendoraddress',
#        'dexko_invoicedate', 'dexko_deliveryname', 'dexko_streetaddress', 'dexko_filetype',
#        'dexko_purchaseid', 'dexko_invoiceamount', 'dexko_invoiceid', 'dexko_sumtax',
#        'dexko_freight', 'dexko_branchlocation', 'dexko_accountnumber']].copy()
# print("shape is",df_req_unique.shape)
# print(df_req_unique.columns)
# df_req_unique.drop_duplicates(inplace=True)
# print("new shape is",df_req_unique.shape)
# df_req_line_items=df_req[["dexko_amount","dexko_partdescription", "dexko_partnumber", "dexko_quantityfloat"]].copy()
# print(df_req_line_items["dexko_quantityfloat"])
# print("new shape of line items is",df_req_line_items.shape)
# print("Started pushing data to invoice table")
# #exit()
# push_data_to_table(json_connection_details,table_name_invoice,df_req_unique,output_json_invoice,invoice_error_file_path)
# print("Completed pushing data to invoice table")
# print("Started pushing data to line items table")
# push_data_to_table(json_connection_details,table_name_line_items,df_req_line_items,output_json_line_items,line_item_error_file_path,1)
# print("Completed pushing data to line items table")
# end_time = datetime.now()
# total_time=end_time-start_time
# print("Total execution time to push data to dataverse is:{0}".format(total_time))