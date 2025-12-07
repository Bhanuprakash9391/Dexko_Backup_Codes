import os
import json
import pandas as pd
from openai import AzureOpenAI
from typing import Dict, List

def process_file(
    file_path: str,
    filename: str,
    client: AzureOpenAI,
    deployment_name: str
) -> Dict:
    """Process a single JSON file and extract vendor name and statement date."""
    with open(file_path, 'r', encoding='utf-8') as file:
        data = json.load(file)
    
    # if 'analyzeResult' in data:
    #     data = data['analyzeResult']
    
    content = data.get('content', '')
    return extract_basic_information(content, client, deployment_name)

def extract_basic_information(
    document_content: str,
    client: AzureOpenAI,
    deployment_name: str
) -> Dict:
    """Extract only vendor name and statement date using Azure OpenAI."""
    prompt = f"""
    Extract ONLY the following information from the document with these EXACT rules:

    EXTRACTION RULES - READ CAREFULLY:
    1. Vendor Name (FOCUS ON TOP OF PAGE):
       Primary Search (Top Section Priority):
       - Look for company name/logo in the header/top section
       - Check first few lines for prominent business name
       - Common formats to check:
         * "VendorName:"
         * "Vendor Name:"
         * "From:"
         * "Business Name:"
         * "Company Name:"
         * "Prepared by:"
         * "Statement from:"
         * Any prominently displayed business name at the top
         * Look for Inn., Inc., Corp., or other business suffixes
       
       Additional Checks:
       - Look for the most prominently displayed business name
       - Check for repeated company names in letterhead
       - Verify if there's a logo or header with company name
       - Look for copyright notices or footer company names as backup
       - If multiple names found, prioritize the one that appears:
         * In larger text
         * At the very top
         * In a header/letterhead
         * With official business suffixes (Inc.,Inn., Solutions., etc.)
       
       Format Rules:
       - Include complete legal business name
       - Include business suffixes ( Inc., Corp., Inn., etc.)
       - DO NOT include:
         * Addresses
         * Phone numbers
         * Websites
         * Additional contact information

    2. Statement Date:
        Primary Search:

        Look for explicit labels like:

        "Statement Date:"
        "Statement Period:"
        "As of Date:"
        "Statement Ending Date:"
        "Period Ending:"
        "For the period ending:"



        If no explicit statement date found:

        Look for dates near statement-related text
        Look for dates in the document header
        Look for dates in standard formats

        Guidelines:

        Extract only ONE date
        Capture date portion only, no extra text or numbers
        Ignore time information if present
        Skip invoice dates, due dates, or other date types
        If multiple dates found, prioritize the most recent one

        Note: DO NOT extract invoice dates or other types of dates
    
    Document Content:
    {document_content}

    Return STRICTLY in this format:
    Vendor Name: [exact vendor name only, with business suffix if present]
    Statement Date: [exact date as shown]
    """

    try:
        response = client.chat.completions.create(
            model=deployment_name,
            messages=[
                {"role": "system", "content": "You are a precise data extractor. Focus particularly on finding the correct vendor name from the top section of the document. Extract ONLY the vendor name and statement date exactly as they appear. Do not modify or standardize any values. If information is not clearly present, leave it empty."},
                {"role": "user", "content": prompt}
            ],
            temperature=0,
            max_tokens=500
        )

        result = {}
        result_text = response.choices[0].message.content.strip()
        
        for line in result_text.split('\n'):
            line = line.strip()
            if line.startswith('Vendor Name:'):
                value = line[11:].strip()
                if value and value not in ['N/A', 'None', 'not found']:
                    result['vendor_name'] = value
            elif line.startswith('Statement Date:'):
                value = line[14:].strip()
                if value and value not in ['N/A', 'None', 'not found']:
                    result['statement_date'] = value
        
        return result
        
    except Exception as e:
        print(f"Error extracting basic information: {str(e)}")
        return {}

def extract_information_from_folder(
    json_folder_path: str,
    file_name: str,
    azure_endpoint: str,
    azure_api_key: str,
    #output_excel_path: str,
    logger,
    deployment_name: str = "gpt-4o"
):
    """Process JSON files and extract only vendor name and statement date."""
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
                statement_data = process_file(file_path, filename, client, deployment_name)
                result = {
                    'File Name': file_name,
                    'Vendor Name': statement_data.get('vendor_name', ''),
                    'Statement Date': statement_data.get('statement_date', '')
                }
                all_results.append(result)
                # print(f"Processed {filename}: Vendor={result['Vendor Name']}, Date={result['Statement Date']}")
                    
            except Exception as e:
                print(f"Error processing {file_name}: {str(e)}")
                logger.error("Error Processing the file: {0} using the llm-json approach".format(file_name))
                all_results.append({
                    'File Name': file_name,
                    'Vendor Name': '',
                    'Statement Date': ''
                })
    
    if all_results:
        df = pd.DataFrame(all_results)
        #df.to_excel(output_excel_path, index=False)
        #print(f"Results saved to {output_excel_path}")
    else:
        print("No results found to save")
        logger.error("Not able to extract parts information from the file: {0} using the llm-json approach".format(file_name))
        df =pd.DataFrame([{
            'File Name': file_name,
                    'Vendor Name': '',
                    'Statement Date': ''
                }])
    return df
# if __name__ == "__main__":
#     config = {
#         'json_folder_path': "/home/azureuser/Bhanuprakash/StatementsJson",
#         'azure_endpoint': "https://oai-dexko-dev.openai.azure.com/openai/deployments/gpt-4o/chat/completions?api-version=2024-08-01-preview",
#         'azure_api_key': "YOUR_AZURE_OPENAI_KEY",
#         'output_excel_path': "Statements_data.xlsx",
#         'deployment_name': "gpt-4o"
#     }
    
    #extract_information_from_folder(**config)