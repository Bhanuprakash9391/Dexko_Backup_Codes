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
    return result_df[['accountnum', 'name', 'namealias', 'combined_address', 'state_code']]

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

def create_alias_batched_prompt(entries: List[Dict], batch_size: int = 50) -> List[str]:
    """
    Creates batched prompts for alias matching
    """
    batched_entries = [entries[i:i + batch_size] for i in range(0, len(entries), batch_size)]
    prompts = []
    
    for batch in batched_entries:
        entry_strings = [f"Account: {entry['accountnum']} - Alias: {entry['namealias']}" for entry in batch]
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
    Uses GPT to find matching vendor using name, alias, and address matching in sequence
    """
    print(f"\nSearching for match:")
    print(f"Input Vendor: {vendor_info}")
    print(f"Input Address: {vendor_address}")
    print(f"Input State Code: {state_code}")
    
    # Step 1: Try name matching first
    batched_prompts = create_batched_prompt(lookup_entries, batch_size)
    name_matches = []
    
    print("\nAttempting name matching...")
    for batch_entries in batched_prompts:
        try:
            vendor_prompt = f"""
            Find matching vendors from the list. Return ONLY matching account numbers in list format ["000001"] or ["N"] if no match.

            Vendor: {vendor_info}

            Potential matches:
            {batch_entries}

            Follow the given rules strictly:

            Match these cases:
            - Same company name with different separators (spaces, hyphens, dots)
            - Main company name with divisions/DBAs after slash
            - Different variations of company names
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
                name_matches.extend(result)
                print(f"Found name matches: {result}")
                
            time.sleep(1.0)
            
        except Exception as e:
            print(f"Error processing name match batch: {e}")
            continue
    
    if name_matches:
        if len(name_matches) == 1:
            print(f"\nSingle name match found: {name_matches[0]}")
            return name_matches[0]
        else:
            print(f"\nMultiple name matches found ({len(name_matches)}), proceeding with address disambiguation")
            return disambiguate_matches(name_matches, vendor_address, lookup_entries, processed_lookup, client)
    
    # Step 2: Try alias matching if name matching failed
    print("\nNo name matches found, attempting alias matching...")
    alias_batched_prompts = create_alias_batched_prompt(lookup_entries, batch_size)
    alias_matches = []
    
    for batch_entries in alias_batched_prompts:
        try:
            alias_prompt = f"""
            Find matching vendors from the list using alias names. Return ONLY matching account numbers in list format ["000001"] or ["N"] if no match.

            Vendor: {vendor_info}

            Potential matches:
            {batch_entries}

            Follow the given rules strictly:

            Match these cases:
            - Same company name with different separators
            - Alternate business names or trading names
            - Different variations of company names
            - Names with/without legal suffixes
            - Names with/without location indicators

            Return ONLY the list of account numbers or ["N"]. No explanations.
            """
            
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": alias_prompt}],
                temperature=0,
                max_tokens=100
            )
            
            result = response.choices[0].message.content.strip()
            result = result.replace("```json","").replace("```","")
            result = ast.literal_eval(result)
            
            if result and result[0] != "N":
                alias_matches.extend(result)
                print(f"Found alias matches: {result}")
                
            time.sleep(1.0)
            
        except Exception as e:
            print(f"Error processing alias match batch: {e}")
            continue
    
    if alias_matches:
        if len(alias_matches) == 1:
            print(f"\nSingle alias match found: {alias_matches[0]}")
            return alias_matches[0]
        else:
            print(f"\nMultiple alias matches found ({len(alias_matches)}), proceeding with address disambiguation")
            return disambiguate_matches(alias_matches, vendor_address, lookup_entries, processed_lookup, client)
    
    # Step 3: If no name or alias matches, proceed with state-filtered address matching
    print("\nNo name or alias matches found, proceeding with state-filtered address matching...")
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
    
    normalized_vendor_address = normalize_address(vendor_address)
    print(f"Normalized Input Address: {normalized_vendor_address}")
    
    batched_prompts = create_batched_prompt(state_filtered_entries, batch_size)
    
    for batch_entries in batched_prompts:
        try:
            normalized_batch_addresses = [
                f"Account: {entry.split(' - ')[0].split(': ')[1]} - Address: {normalize_address(entry['combined_address'])}" 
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
                return address_result
                
            time.sleep(1.0)
            
        except Exception as e:
            print(f"Error processing address match batch: {e}")
            continue
    
    print("\nNo matches found")
    return ""

def disambiguate_matches(matches: List[str], vendor_address: str, lookup_entries: List[Dict], processed_lookup: pd.DataFrame, client: openai.Client) -> str:
    """
    Helper function to disambiguate multiple matches using address comparison
    """
    matched_data = processed_lookup[processed_lookup['accountnum'].isin(matches)].copy()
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
            return address_result
        
        return matches[0]  # Return first match if no address match found
        
    except Exception as e:
        print(f"Error processing address disambiguation: {e}")
        return matches[0]  # Return first match if error occurs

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
    lookup_df["namealias"] = lookup_df["namealias"].fillna("")  # Handle missing alias values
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
    start_time = datetime.now()
    
    for idx, row in main_df.iterrows():
        count += 1
        print(f"\nProcessing vendor {count}/{main_df.shape[0]}: {row['Vendor Name']}")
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
        
        # Print progress statistics
        if count % 10 == 0:
            current_time = datetime.now()
            elapsed_time = current_time - start_time
            avg_time_per_vendor = elapsed_time / count
            remaining_vendors = main_df.shape[0] - count
            estimated_time_remaining = avg_time_per_vendor * remaining_vendors
            
            print(f"\nProgress Update:")
            print(f"Processed: {count}/{main_df.shape[0]} vendors")
            print(f"Elapsed time: {elapsed_time}")
            print(f"Average time per vendor: {avg_time_per_vendor}")
            print(f"Estimated time remaining: {estimated_time_remaining}")
    
    main_df["account_number"] = all_accnt_nos
    
    # Calculate matching statistics
    total_vendors = len(main_df)
    matched_vendors = len([x for x in all_accnt_nos if x])
    match_rate = (matched_vendors / total_vendors) * 100 if total_vendors > 0 else 0
    
    print("\nMatching Statistics:")
    print(f"Total vendors processed: {total_vendors}")
    print(f"Successfully matched vendors: {matched_vendors}")
    print(f"Match rate: {match_rate:.2f}%")
    
    # Merge results back - only include the account_number column
    sub_set = main_df[['Vendor Name', 'Vendor Address', 'account_number']].copy()
    final_data = pd.merge(all_df, sub_set, on=['Vendor Name', 'Vendor Address'], how='left')
    
    # Ensure final output only has original columns plus account_number
    output_columns = original_columns + ['account_number']
    final_data = final_data[output_columns]
    
    # Save results
    final_data.to_excel(output_path, index=False)
    
    end_time = datetime.now()
    total_time = end_time - start_time
    print("\nProcessing completed!")
    print(f"[INFO] Total script execution time: {total_time}")
    
    return final_data
