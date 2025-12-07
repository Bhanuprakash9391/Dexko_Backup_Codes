import pandas as pd
import openai
import time
import re
import numpy as np
import ast
from typing import List, Dict
from datetime import datetime, timedelta

def get_state_mapping():
    """
    Returns mapping of full state names to state codes
    """
    return {
        'ALABAMA': 'AL', 'ALASKA': 'AK', 'ARIZONA': 'AZ', 'ARKANSAS': 'AR', 
        'CALIFORNIA': 'CA', 'COLORADO': 'CO', 'CONNECTICUT': 'CT', 'DELAWARE': 'DE',
        'FLORIDA': 'FL', 'GEORGIA': 'GA', 'HAWAII': 'HI', 'IDAHO': 'ID',
        'ILLINOIS': 'IL', 'INDIANA': 'IN', 'IOWA': 'IA', 'KANSAS': 'KS',
        'KENTUCKY': 'KY', 'LOUISIANA': 'LA', 'MAINE': 'ME', 'MARYLAND': 'MD',
        'MASSACHUSETTS': 'MA', 'MICHIGAN': 'MI', 'MINNESOTA': 'MN', 'MISSISSIPPI': 'MS',
        'MISSOURI': 'MO', 'MONTANA': 'MT', 'NEBRASKA': 'NE', 'NEVADA': 'NV',
        'NEW HAMPSHIRE': 'NH', 'NEW JERSEY': 'NJ', 'NEW MEXICO': 'NM', 'NEW YORK': 'NY',
        'NORTH CAROLINA': 'NC', 'NORTH DAKOTA': 'ND', 'OHIO': 'OH', 'OKLAHOMA': 'OK',
        'OREGON': 'OR', 'PENNSYLVANIA': 'PA', 'RHODE ISLAND': 'RI', 'SOUTH CAROLINA': 'SC',
        'SOUTH DAKOTA': 'SD', 'TENNESSEE': 'TN', 'TEXAS': 'TX', 'UTAH': 'UT',
        'VERMONT': 'VT', 'VIRGINIA': 'VA', 'WASHINGTON': 'WA', 'WEST VIRGINIA': 'WV',
        'WISCONSIN': 'WI', 'WYOMING': 'WY', 'DISTRICT OF COLUMBIA': 'DC'
    }

def combine_address_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Combines address-related columns into a single address column for lookup file
    """
    result_df = df.copy()
    result_df['accountnum'] = result_df['accountnum'].astype(str)
    
    # Add state code extraction
    result_df['state_code'] = result_df['state'].apply(lambda x: str(x).upper() if pd.notna(x) else None)
    
    address_columns = ['street', 'city', 'state', 'zipcode', 'countryregionid']
    result_df['combined_address'] = result_df[address_columns].fillna('').apply(
        lambda x: ', '.join(str(val) for val in x if val != ''), axis=1
    )
    return result_df[['accountnum', 'name', 'combined_address', 'state_code']]

def extract_state_code(address: str) -> str:
    """
    Extracts state code from address string, handling both codes and full names
    """
    if pd.isna(address):
        return None
        
    state_mapping = get_state_mapping()
    us_states = set(state_mapping.keys()) | set(state_mapping.values())
    
    words = str(address).upper().split()
    
    # Check for two-letter state codes
    for word in words:
        if word in state_mapping.values():
            return word
    
    # Check for full state names
    for state_name in state_mapping.keys():
        if state_name in ' '.join(words):
            return state_mapping[state_name]
            
    return None

def create_batched_prompt(entries: List[Dict], batch_size: int = 50) -> List[str]:
    """
    Creates batched prompts to handle token limits
    """
    batched_entries = [entries[i:i + batch_size] for i in range(0, len(entries), batch_size)]
    prompts = []
    
    for batch in batched_entries:
        entry_strings = [f"Account: {entry['accountnum']} - Name: {entry['name']}" for entry in batch]
        prompts.append(entry_strings)
        
    return prompts



def normalize_address(address: str) -> str:
    """
    Normalizes address string by removing special characters and standardizing common terms
    """
    if pd.isna(address):
        return ""
    
    # Convert to uppercase and remove special characters
    address = str(address).upper()
    
    # Standardize common terms
    replacements = {
        'SUITE': 'STE',
        'STREET': 'ST',
        'AVENUE': 'AVE',
        'ROAD': 'RD',
        'BOULEVARD': 'BLVD',
        'DRIVE': 'DR',
        'NORTH': 'N',
        'SOUTH': 'S',
        'EAST': 'E',
        'WEST': 'W',
        '#': '',
        ',': ' ',
        '.': ' ',
        '-': ' ',
    }
    
    for old, new in replacements.items():
        address = address.replace(old, new)
    
    # Remove all special characters and extra spaces
    address = re.sub(r'[^A-Z0-9\s]', '', address)
    address = ' '.join(address.split())
    
    return address

def find_vendor_match(vendor_info: str, vendor_address: str, state_code: str, lookup_entries: List[Dict], processed_lookup: pd.DataFrame, client: openai.Client, batch_size: int = 20) -> str:
    """
    Uses GPT to find matching vendor by processing state-filtered lookup entries with batching.
    Uses simplified prompts for better accuracy and normalized addresses.
    """
    print(f"\nSearching for match:")
    print(f"Input Vendor: {vendor_info}")
    print(f"Input Address: {vendor_address}")
    print(f"Input State Code: {state_code}")
    
    state_filtered_entries = [
        entry for entry in lookup_entries 
        if not state_code or (
            entry['state_code'] == state_code or 
            (entry['state_code'] and entry['state_code'].upper() == state_code)
        )
    ]
    
    if not state_filtered_entries:
        print(f"No entries found for state: {state_code}, using all entries")
        state_filtered_entries = lookup_entries
    
    batched_prompts = create_batched_prompt(state_filtered_entries, batch_size)
    all_matches = []
    
    for batch_entries in batched_prompts:
        try:
            vendor_prompt = f"""
            Find matching vendors from the list. Return ONLY matching account numbers in list format ["000001"] or ["N"] if no match.

            Vendor: {vendor_info}

            Potential matches:
            {batch_entries}

            Follow the given rules stricly

            Match these cases:
            - Same company name with different separators (spaces, hyphens, dots)
              Example: "EMCO INDUSTRIES" = "EMCO SPRING LLC"
            - Main company name with divisions/DBAs after slash
              Example: "SAF-HOLLAND USA/BINKLEY" = "SAF HOLLAND INC"
            - Different variations of company names
              Example: "RENTAL & SALES INC" = "RENTAL AND SALES INCORPORATED"
            - Names with/without legal suffixes (Inc, Corp, LLC, Co)
            - Names with/without location indicators (USA, America)

            Return ONLY the list of account numbers or ["N"]. No explanations.
            """
            
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": vendor_prompt}],
                temperature=0,
                max_tokens=100
            )
            
            result = response.choices[0].message.content.strip()
            result = result.replace("```json","").replace("```","")
            result = ast.literal_eval(result)
            
            if result and result[0] != "N":
                all_matches.extend(result)
                print(f"Found name matches: {result}")
                # Print matching vendor details
                for acc_num in result:
                    matched_vendor = next((entry for entry in lookup_entries if entry['accountnum'] == acc_num), None)
                    if matched_vendor:
                        print(f"Matched Vendor: {matched_vendor['name']}")
                        print(f"Matched Address: {matched_vendor['combined_address']}")
                
            time.sleep(1.0)
            
        except Exception as e:
            print(f"Error processing vendor match batch: {e}")
            continue
    
    if not all_matches:
        print("\nNo name matches found, trying address matching")
        normalized_vendor_address = normalize_address(vendor_address)
        print(f"Normalized Input Address: {normalized_vendor_address}")
        
        for batch_entries in batched_prompts:
            try:
                normalized_batch_addresses = [
                    f"Account: {entry.split(' - ')[0].split(': ')[1]} - Address: {normalize_address(entry.split(' - ')[1])}" 
                    for entry in batch_entries
                ]
                
                address_prompt = f"""
                Find matching addresses from the list. Return ONLY the matching account number or 'N' if no match.

                Address: {normalized_vendor_address}
                
                Potential matches:
                {normalized_batch_addresses}
                
                Rules:
                - Match street number and name (ignore special characters)
                - Match city and state (ignore special characters)
                - Match first 5 digits of ZIP code
                - Suite/unit numbers should match if present
                - Ignore case, special characters, and spacing differences
                - Examples of matching addresses:
                  "124 1st Ave S Ste 100 Franklin TN 37064" = "124 1ST AVENUE SOUTH SUITE 100 Franklin TN 37064"
                  "123 MAIN STREET" = "123 MAIN ST"
                
                Return ONLY the account number or 'N'. No explanations.
                """
                
                response = client.chat.completions.create(
                    model="gpt-4o",
                    messages=[{"role": "user", "content": address_prompt}],
                    temperature=0,
                    max_tokens=200
                )
                
                address_result = response.choices[0].message.content.strip()
                if address_result != "N":
                    print(f"\nFound address match: {address_result}")
                    # Print matching vendor details
                    matched_vendor = next((entry for entry in lookup_entries if entry['accountnum'] == address_result), None)
                    if matched_vendor:
                        print(f"Matched Vendor: {matched_vendor['name']}")
                        print(f"Matched Address: {matched_vendor['combined_address']}")
                    return address_result
                    
                time.sleep(1.0)
                
            except Exception as e:
                print(f"Error processing address match batch: {e}")
                continue
    
    elif len(all_matches) == 1:
        print(f"\nSingle match found: {all_matches[0]}")
        return all_matches[0]
    
    elif len(all_matches) > 1:
        print(f"\nMultiple name matches found ({len(all_matches)}), using address to disambiguate")
        matched_data = processed_lookup[processed_lookup['accountnum'].isin(all_matches)].copy()
        match_lookup_entries = matched_data.to_dict('records')
        
        try:
            normalized_vendor_address = normalize_address(vendor_address)
            print(f"Normalized Input Address: {normalized_vendor_address}")
            
            normalized_match_addresses = [
                f"Account: {entry['accountnum']} - Address: {normalize_address(entry['combined_address'])}" 
                for entry in match_lookup_entries
            ]
            
            address_prompt = f"""
                Find matching addresses from the list. Return ONLY the matching account number or 'N' if no match.

                Address: {normalized_vendor_address}
                
                Potential matches:
                {normalized_match_addresses}
                
                Rules:
                - Match street number and name (ignore special characters)
                - Match city and state (ignore special characters)
                - Match first 5 digits of ZIP code
                - Suite/unit numbers should match if present
                - Ignore case, special characters, and spacing differences
                - Examples of matching addresses:
                  "124 1st Ave S Ste 100 Franklin TN 37064" = "124 1ST AVENUE SOUTH SUITE 100 Franklin TN 37064"
                  "123 MAIN STREET" = "123 MAIN ST"
                
                Return ONLY the account number or 'N'. No explanations.
                """
            
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": address_prompt}],
                temperature=0,
                max_tokens=200
            )
            
            address_result = response.choices[0].message.content.strip()
            if address_result != "N":
                print(f"\nFound final match after address disambiguation: {address_result}")
                # Print matching vendor details
                matched_vendor = next((entry for entry in lookup_entries if entry['accountnum'] == address_result), None)
                if matched_vendor:
                    print(f"Matched Vendor: {matched_vendor['name']}")
                    print(f"Matched Address: {matched_vendor['combined_address']}")
            return address_result if address_result != "N" else ""
            
        except Exception as e:
            print(f"Error processing address disambiguation: {e}")
            return ""
    
    print("\nNo matches found")
    return ""


# def process_vendor_matching(
#     branch_data,
#     lookup_file_path: str,
#     output_path: str,
#     azure_endpoint: str,
#     azure_key: str,
#     chunk_size: int = 100,
#     lookup_batch_size: int = 20
# ) -> None:
#     """
#     Main function to process vendor matching and update account numbers
#     """
#     # Read files
#     all_df = branch_data.copy()
#     print("input entities file size is", all_df.shape)
    
#     vendor_addr_columns = ['Vendor Name', 'Vendor Address']
#     for col in vendor_addr_columns:
#         all_df[col].fillna("", inplace=True)
#     all_df['vendor_info'] = all_df[vendor_addr_columns].apply(lambda x: ','.join(x.dropna()), axis=1)
    
#     # Extract state codes from vendor addresses
#     all_df['state_code'] = all_df['Vendor Address'].apply(extract_state_code)
    
#     #lookup_df = pd.read_excel(lookup_file_path, sheet_name="Vendor Address", dtype={'accountnum': str})
#     lookup_df = pd.read_excel(lookup_file_path, sheet_name="vendors", dtype={'accountnum': str})
    
#     lookup_df["accountnum"] = lookup_df["accountnum"].astype('str')
#     print("shape of dataframe is", lookup_df.shape)
    
#     # Process vendor lookup file
#     processed_lookup = combine_address_columns(lookup_df)
#     lookup_entries = processed_lookup.to_dict('records')
    
#     # Initialize Azure OpenAI client
#     client = openai.AzureOpenAI(
#         api_key=azure_key,
#         api_version="2024-08-01-preview",
#         azure_endpoint=azure_endpoint
#     )
    
#     # Process unique vendors
#     main_df = all_df[['Vendor Name', 'Vendor Address', 'vendor_info', 'state_code']].copy()
#     main_df.drop_duplicates(keep='first', inplace=True)
#     # main_df_only = main_df[0:50].copy()
#     print("Processing", main_df.shape[0], "unique vendors")
    
#     all_accnt_nos = []
#     count = 0
    
#     for idx, row in main_df.iterrows():
#         count += 1
#         print(f"checking for vendor: {row['Vendor Name']}")
#         start_time_row = datetime.now()
        
#         account_num = find_vendor_match(
#             row['Vendor Name'],
#             row['Vendor Address'],
#             row['state_code'],  # Pass state code for filtering
#             lookup_entries,
#             processed_lookup,
#             client,
#             batch_size=lookup_batch_size
#         )
        
#         all_accnt_nos.append(account_num if account_num else "")
        
#         end_time_row = datetime.now()
#         total_time_row = end_time_row - start_time_row
#         print(f"[INFO] Execution time for searching vendor {count}: {total_time_row}")
    
#     main_df["account_number"] = all_accnt_nos
    
#     # Merge results back
#     sub_set = main_df[['Vendor Name', 'Vendor Address', 'vendor_info', 'account_number']].copy()
#     final_data = pd.merge(all_df, sub_set, on=['Vendor Name', 'Vendor Address'], how='left')
#     final_data_add_accnt = pd.merge(final_data, lookup_df, left_on=["account_number"], right_on=["accountnum"], how='left')
    
#     # Save results
#     final_data.to_excel(output_path, index=False)
#     #final_data_add_accnt.to_excel("/home/azureuser/Bhanuprakash/Vendorlookupresults/modified_Sample_vendorlookup_updated.xlsx", index=False)
    
#     print("Processing completed!")
#     return final_data


def process_vendor_matching(
    branch_data,
    lookup_file_path: str,
    output_path: str,
    azure_endpoint: str,
    azure_key: str,
    chunk_size: int = 100,
    lookup_batch_size: int = 20
) -> None:
    """
    Main function to process vendor matching and update account numbers
    """
    # Read files
    all_df = branch_data.copy()
    print("input entities file size is", all_df.shape)
    
    # Store original columns to ensure only these appear in final output
    original_columns = all_df.columns.tolist()
    
    vendor_addr_columns = ['Vendor Name', 'Vendor Address']
    for col in vendor_addr_columns:
        all_df[col].fillna("", inplace=True)
    
    # Create temporary columns for processing
    temp_df = all_df.copy()
    temp_df['vendor_info'] = temp_df[vendor_addr_columns].apply(lambda x: ','.join(x.dropna()), axis=1)
    temp_df['state_code'] = temp_df['Vendor Address'].apply(extract_state_code)
    
    lookup_df = pd.read_excel(lookup_file_path, sheet_name="vendors", dtype={'accountnum': str})
    lookup_df["accountnum"] = lookup_df["accountnum"].astype('str')
    print("shape of dataframe is", lookup_df.shape)
    
    # Process vendor lookup file
    processed_lookup = combine_address_columns(lookup_df)
    lookup_entries = processed_lookup.to_dict('records')
    
    # Initialize Azure OpenAI client
    client = openai.AzureOpenAI(
        api_key=azure_key,
        api_version="2024-08-01-preview",
        azure_endpoint=azure_endpoint
    )
    
    # Process unique vendors
    main_df = temp_df[['Vendor Name', 'Vendor Address', 'vendor_info', 'state_code']].copy()
    main_df.drop_duplicates(subset=['Vendor Name', 'Vendor Address'], keep='first', inplace=True)
    print("Processing", main_df.shape[0], "unique vendors")
    
    all_accnt_nos = []
    count = 0
    
    for idx, row in main_df.iterrows():
        count += 1
        print(f"checking for vendor: {row['Vendor Name']}")
        start_time_row = datetime.now()
        
        account_num = find_vendor_match(
            row['Vendor Name'],
            row['Vendor Address'],
            row['state_code'],
            lookup_entries,
            processed_lookup,
            client,
            batch_size=lookup_batch_size
        )
        
        all_accnt_nos.append(account_num if account_num else "")
        
        end_time_row = datetime.now()
        total_time_row = end_time_row - start_time_row
        print(f"[INFO] Execution time for searching vendor {count}: {total_time_row}")
    
    main_df["account_number"] = all_accnt_nos
    
    # Merge results back - only include the account_number column
    sub_set = main_df[['Vendor Name', 'Vendor Address', 'account_number']].copy()
    final_data = pd.merge(all_df, sub_set, on=['Vendor Name', 'Vendor Address'], how='left')
    
    # Ensure final output only has original columns plus account_number
    output_columns = original_columns + ['account_number']
    final_data = final_data[output_columns]
    
    # Save results
    final_data.to_excel(output_path, index=False)
    
    print("Processing completed!")
    return final_data

# Example usage
# if __name__ == "__main__":
#     config = {
#         'main_file_path': '/home/azureuser/Eliyaz/Results/12_19_L_Small_Sample_filtered_Challengineg_Invoice_AI_DI_entityExtraction.csv',
#         'lookup_file_path': '/home/azureuser/Eliyaz/Lookup_Input/D365 Active Vendors - 2.xlsx',
#         'output_path': '/home/azureuser/Bhanuprakash/Vendorlookupresults/modified_Sample_vendorlookup_updated.xlsx',
#         'azure_endpoint': 'https://oai-dexko-dev.openai.azure.com/openai/deployments/gpt-4o/chat/completions?api-version=2024-08-01-preview',
#         'azure_key': 'YOUR_AZURE_OPENAI_KEY',
#         'chunk_size': 100,
#         'lookup_batch_size': 500
#     }
    
#     start_time = datetime.now()
#     print(f"script start time is: {start_time}")
#     process_vendor_matching(**config)
#     end_time = datetime.now()
#     total_time = end_time - start_time
#     print(f"[INFO] Total script execution time for whole process is: {total_time}")