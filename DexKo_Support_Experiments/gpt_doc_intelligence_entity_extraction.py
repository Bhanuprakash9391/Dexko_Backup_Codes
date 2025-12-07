import os
import json
from typing import List, Dict, Tuple
import pandas as pd
from openai import AzureOpenAI
from azure.core.exceptions import AzureError

def process_file(
    file_path: str,
    filename: str,
    client: AzureOpenAI,
    deployment_name: str
) -> Tuple[Dict, List[Dict]]:
    """Process a single JSON file and extract both invoice and parts information."""
    with open(file_path, 'r', encoding='utf-8') as file:
        data = json.load(file)
    
    # if 'analyzeResult' in data:
    #     data = data['analyzeResult']
    
    content = data.get('content', '')
    
    # Extract all invoice information
    invoice_data = extract_invoice_information(content, client, deployment_name)
    
    # Extract parts information from tables if present
    parts_data = []
    if 'tables' in data:
        tables_content = format_tables(data['tables'])
        parts_data = extract_parts_and_descriptions(tables_content, client, deployment_name)
    
    return invoice_data, parts_data


def extract_information_from_folder(
    json_folder_path: str,
    input_file_name: str,
    azure_endpoint: str,
    azure_api_key: str,
    logger,
    # output_excel_path: str,
    deployment_name: str = "gpt-4o",
    
) -> None:
    """
    Process JSON files and extract comprehensive invoice information using GPT.
    """
    try:
        client = AzureOpenAI(
            api_key=azure_api_key,
            api_version="2024-08-01-preview",
            azure_endpoint=azure_endpoint
        )
    except Exception as e:
        logger.error("Please provide correct azure open ai credentials, make sure all the details are provided correctly")
    
    all_results = []
    
    for filename in os.listdir(json_folder_path):
        if filename.endswith('.json'):
            file_path = os.path.join(json_folder_path, filename)
            try:
                # Process each file
                invoice_data, parts_data = process_file(file_path, filename, client, deployment_name)
                
                if parts_data:
                    for part in parts_data:
                        result = create_result_dict(input_file_name, invoice_data, part)
                        all_results.append(result)
                else:
                    result = create_result_dict(input_file_name, invoice_data, {})
                    all_results.append(result)
                    
            except Exception as e:
                print(f"Error processing {input_file_name}: {str(e)}")
                result = create_empty_result_dict(input_file_name)
                all_results.append(result)
                logger.error("Error Processing the file: {0} using the llm-json approach".format(input_file_name))
    
    if all_results:
        df = pd.DataFrame(all_results)
        #df.to_excel(output_excel_path, index=False)
        #print(f"Results saved to {output_excel_path}")
    else:
        print("No results found to save")
        logger.error("Not able to extract parts information from the file: {0} using the llm-json approach".format(input_file_name))
        df =pd.DataFrame([{
                    'File Name': input_file_name,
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
    return df

def extract_invoice_information(
    document_content: str,
    client: AzureOpenAI,
    deployment_name: str
) -> Dict:
    """Extract all invoice information using Azure OpenAI with precise rules."""
    prompt = f"""
    EXTRACTION RULES - READ CAREFULLY:

    Vendor Name:

        Look for "Vendor:", "Supplier:", "From:", or a company name in the letterhead.
        Extract the complete legal business name.
        Do NOT include addresses or any other details.
    Invoice Date:

        Look for "Invoice Date:", "Date:", or "Dated:".
        Extract the date exactly as it appears on the invoice.
        Do NOT reformat or standardize the date.
    Delivery Information:

        Look specifically for any of these delivery-related patterns:
        "Ship To:", "Deliver To:", "Recipient:", "Shipping Recipient:"
        "Service Address:", "Service Recipient:", "Service Location:"
        "Customer Address:", "Customer Recipient:"
    Do NOT extract information from "Bill To:" or any variations of billing-related addresses.
    
    Extract the delivery information in these components:
        Delivery Name: ONLY the business/recipient name (Do not include addresses).
        Street Address: ONLY the street number and name, including unit/suite if available.
        City/State: ONLY the city, state/province, and zip/postal code.
    Purchase Order:

        Look for "PO:", "P.O.#:", "Purchase Order:", or "PO Number:".
        Extract ONLY the number/identifier.
    Invoice Number:

        or "Invoice #:", "Invoice Number:", or "Invoice No.:".
        Extract ONLY the number/identifier.
    Amounts:

        Extract the exact amounts as shown on the invoice for:
        Invoice Total (Look for "Total:", "Amount Due:", or "Invoice Amount:").
        Tax (Look for "Tax:", "Sales Tax:", or "VAT:").
        Shipping (Look for "Shipping:", "Shipping Cost:", or "Delivery:").
        Freight (Look for "Freight:", "Freight Charges:", "Ground Surcharge:",  "Ground Shipping:" ,"Shipping:", "Shipping Cost:", or "Delivery:").
        Include currency symbols if present.
        Maintain the exact formatting (commas, decimals).
    Additional References:

        Sales Order: Look for "SO#:", "Sales Order:", or "Order Number:".
        BOL: Look for "BOL#:", "B/L:", or "Bill of Lading:".
        Extract ONLY the reference numbers.
        
    NOTES:
        Do NOT extract "Bill To" or any billing-related recipient information in place of "Ship To" or delivery addresses.
        Focus exclusively on shipping/delivery-related terms when extracting the recipient address information.

    Document Content:
    {document_content}

    Return STRICTLY in this format:
    Vendor Name: [exact vendor name only]
    Invoice Date: [exact date as shown]
    Delivery Name: [exact recipient/business name only]
    Street Address: [street number and name only, including unit/suite]
    City/State/Zip: [city and state/province/postal/ZIP code only]
    Purchase ID: [PO number only]
    Invoice Amount: [exact total with formatting]
    Invoice ID: [invoice number only]
    Tax Amount: [exact amount with formatting]
    Shipping Amount: [exact amount with formatting]
    Freight Charges: [exact amount with formatting]
    Allowances/Discounts: [exact amount with formatting]
    Sales Order: [order number only]
    BOL Number: [BOL number only]
    Additional Charges: [exact amount with formatting]
    """

    try:
        response = client.chat.completions.create(
            model=deployment_name,
            messages=[
                {"role": "system", "content": "You are a precise data extractor. Extract ONLY the exact information requested. Do not modify, interpret, or standardize any values. If information is not clearly present, leave it empty."},
                {"role": "user", "content": prompt}
            ],
            temperature=0,
            max_tokens=2000
        )

        result = {}
        result_text = response.choices[0].message.content.strip()
        
        field_mapping = {
            'Vendor Name:': 'vendor_name',
            'Invoice Date:': 'invoice_date',
            'Delivery Name:': 'delivery_name',
            'Street Address:': 'street_address',
            'City/State/Zip:': 'city_state',
            'Purchase ID:': 'purch_id',
            'Invoice Amount:': 'invoice_amount',
            'Invoice ID:': 'invoice_id',
            'Tax Amount:': 'sumtax',
            'Shipping Amount:': 'shipping',
            'Freight Charges:': 'freight',
            'Allowances/Discounts:': 'allowances_discounts',
            'Sales Order:': 'sales_order',
            'BOL Number:': 'bol',
            'Additional Charges:': 'additional_charges'
        }
        
        for line in result_text.split('\n'):
            line = line.strip()
            for field_prefix, result_key in field_mapping.items():
                if line.startswith(field_prefix):
                    value = line[len(field_prefix):].strip()
                    # Only store non-empty values
                    if value and value not in ['N/A', 'None', 'not found']:
                        result[result_key] = value
                    break
        
        return result
        
    except Exception as e:
        print(f"Error extracting invoice information: {str(e)}")
        return {}
    

def format_tables(tables: List[Dict]) -> str:
    """Format tables data into a string."""
    formatted_content = []
    
    for table in tables:
        if 'cells' not in table:
            continue
            
        rows = {}
        for cell in table['cells']:
            row_idx = cell.get('rowIndex', 0)
            col_idx = cell.get('columnIndex', 0)
            content = cell.get('content', '').strip()
            
            if row_idx not in rows:
                rows[row_idx] = {}
            rows[row_idx][col_idx] = content
        
        table_str = ""
        for row_idx in sorted(rows.keys()):
            row = rows[row_idx]
            row_str = " | ".join([row.get(col_idx, "") for col_idx in sorted(row.keys())])
            table_str += row_str + "\n"
            
        formatted_content.append(table_str)
        
    return "\n---\n".join(formatted_content)

def extract_parts_and_descriptions(
    table_content: str,
    client: AzureOpenAI,
    deployment_name: str
) -> List[Dict]:
    """Extract part numbers, descriptions, quantities, and prices using Azure OpenAI."""
    prompt = f"""
    Extract line item information following these STRICT rules:

    EXTRACTION RULES:
    1. ALWAYS extract the description even if there's no part number
    2. If no dedicated part number column exists:
       - Look for part numbers within the description
       - If found, extract it as the part number
       - If not found, leave part number empty but keep the description
    3. Quantities and Extended Prices:
       - MUST match exactly with the table values
       - MUST correspond to the correct line item
       - NO mixing or mismatching of values between rows
       - Leave empty if unclear or ambiguous
    
    DO NOT EXTRACT:
    - Order totals
    - Subtotals
    - Tax amounts
    - Shipping/handling costs
    - Summary rows
    - Footer information
    
    Look for:
    1. Part numbers: 
       - Dedicated "part number", "item number", "item#", "part no.", "SKU" columns
       - Part numbers embedded in description text
    2. Descriptions: ALL product descriptions, even without part numbers
    3. Quantities: "qty", "quantity", "units", "pcs" (exact values only)
    4. Extended prices: "ext. price", "extended price", "line total", "amount" (exact values only)

    Table Content:
    {table_content}
    
    Return ONLY in this format:
    Part Number: [part number if found, otherwise leave empty]
    Description: [full description text]
    Quantity: [exact quantity matching the line item]
    Extended Price: [exact extended price matching the line item]
    ---
    """

    try:
        response = client.chat.completions.create(
            model=deployment_name,
            messages=[
                {"role": "system", "content": """You are a precise data extractor that:
                    1. Always captures descriptions even without part numbers
                    2. Checks descriptions for embedded part numbers
                    3. Ensures exact matching of quantities and prices with their line items
                    4. Never mixes or mismatches values between different items"""},
                {"role": "user", "content": prompt}
            ],
            temperature=0,
            max_tokens=2000
        )

        result_text = response.choices[0].message.content.strip()
        
        if result_text == "No parts found.":
            return []
            
        parts = []
        current_part = {}
        
        for line in result_text.split('\n'):
            line = line.strip()
            if not line:
                continue
                
            if line.startswith('Part Number:'):
                if current_part:
                    desc = current_part.get('description', '').lower()
                    if not any(word in desc for word in ['total', 'tax', 'shipping', 'handling', 'subtotal']):
                        if 'description' in current_part:
                            parts.append(current_part)
                current_part = {'part_number': line[12:].strip()}
            elif line.startswith('Description:'):
                current_part['description'] = line[12:].strip()
            elif line.startswith('Quantity:'):
                current_part['quantity'] = line[9:].strip()
            elif line.startswith('Extended Price:'):
                current_part['extended_price'] = line[15:].strip()
            elif line == '---' and current_part:
                desc = current_part.get('description', '').lower()
                if not any(word in desc for word in ['total', 'tax', 'shipping', 'handling', 'subtotal']):
                    if 'description' in current_part:
                        parts.append(current_part)
                current_part = {}
        
        # Add the last part if valid
        if current_part and 'description' in current_part:
            desc = current_part['description'].lower()
            if not any(word in desc for word in ['total', 'tax', 'shipping', 'handling', 'subtotal']):
                parts.append(current_part)
        
        return parts
        
    except Exception as e:
        print(f"Error extracting parts and descriptions: {str(e)}")
        return []

def create_result_dict(input_file_name: str, invoice_data: Dict, part_data: Dict) -> Dict:
    """Create a standardized result dictionary with exact values."""
    
    return {
        'File Name': input_file_name,
        'Vendor Name': invoice_data.get('vendor_name', ''),
        'Invoice Date': invoice_data.get('invoice_date', ''),
        'Delivery Name': invoice_data.get('delivery_name', ''),
        'Street Address': invoice_data.get('street_address', ''),
        'City/State/Zip': invoice_data.get('city_state', ''),
        'PurchId': invoice_data.get('purch_id', ''),
        'Invoice Amount': invoice_data.get('invoice_amount', ''),
        'InvoiceId': invoice_data.get('invoice_id', ''),
        'Part #': part_data.get('part_number', ''),
        'Part Description': part_data.get('description', ''),
        'Quantity': part_data.get('quantity', ''),
        'Extended Price': part_data.get('extended_price', ''),
        'SumTax': invoice_data.get('sumtax', ''),
        'Shipping': invoice_data.get('shipping', ''),
        'Freight': invoice_data.get('freight', ''),
        'Allowances/Discounts': invoice_data.get('allowances_discounts', ''),
        'Sales Order/Order': invoice_data.get('sales_order', ''),
        'BOL (Bill of Lading)': invoice_data.get('bol', ''),
        'Additional Charges': invoice_data.get('additional_charges', '')
    }

def create_empty_result_dict(input_file_name: str) -> Dict:
    """Create an empty result dictionary with all fields."""
    return {
        'File Name': input_file_name,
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
    }

# if __name__ == "__main__":
#     config = {
#         'json_folder_path': "/home/azureuser/Bhanuprakash/jsonfiles",
#         'azure_endpoint': "https://oai-dexko-dev.openai.azure.com/openai/deployments/gpt-4o/chat/completions?api-version=2024-08-01-preview",
#         'azure_api_key': "YOUR_AZURE_OPENAI_KEY",
#         'output_excel_path': "alljson_extracted_data.xlsx",
#         'deployment_name': "gpt-4o"
#     }
    
#     extract_information_from_folder(**config)