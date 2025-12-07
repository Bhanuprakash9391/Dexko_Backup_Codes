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
    Returns mapping of full state names to state codes, including international locations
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
        'WISCONSIN': 'WI', 'WYOMING': 'WY', 'DISTRICT OF COLUMBIA': 'DC',
        
        # Canadian Provinces
        'ALBERTA': 'AB', 'ONTARIO': 'ON', 'QUEBEC': 'QU', 'BRITISH COLUMBIA': 'BC',
        
        # Chinese Provinces/Cities
        'HANGZHOU': 'ZJ', 'ZHEJIANG': 'ZJ', 'JIAXING CITY': 'ZJ',
        'PINGDU CITY': 'SD', 'SHANDONG': 'SD', 'GUANGRAO': 'SD',
        'NANCHANG': 'JX', 'JIANGXI': 'JX',
        'NENGBO CITY': 'ZJ', 'NINGBO': 'ZJ',
        'YUYAO': 'ZJ', 'FUYANG': 'ZJ', 'ANJI': 'ZJ',
        'CIDONG BINGAI': 'ZJ', 'XIASHA': 'ZJ',
        
        # Indian States
        'AHMEDABAD': 'AMD', 'GUJARAT': 'GJ',
        
        # Additional International
        'ALAMO': 'VZ', 'VENEZUELA': 'VZ',
        'ORAGADAM': 'TM', 'TAMIL NADU': 'TM',
        
        # Additional Canadian Cities
        'MONTREAL': 'QU', 'TORONTO': 'ON', 'MISSISSAUGA': 'ON',
        'BRANTFORD': 'ON', 'INGERSOLL': 'ON', 'LETHBRIDGE': 'AB',
        
        # US Territories
        'PUERTO RICO': 'PR', 'VIRGIN ISLANDS': 'VI',
        
        # South Korean Cities
        'DONYONG CITY': 'SK'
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
    Creates batched prompts for namealias check
    """
    batched_entries = [entries[i:i + batch_size] for i in range(0, len(entries), batch_size)]
    prompts = []
    
    for batch in batched_entries:
        entry_strings = [f"Account: {entry['accountnum']} - Alias: {entry['namealias']}" for entry in batch]
        prompts.append(entry_strings)
        
    return prompts


################### WITHOUT STATE FILTERING IN THE NAME MATCH ITSELF #################################

# def find_vendor_match(vendor_info: str, vendor_address: str, state_code: str, lookup_entries: List[Dict], processed_lookup: pd.DataFrame, client: openai.Client, batch_size: int = 20) -> str:
#     """
#     Uses GPT to find matching vendor following the new matching flow:
#     1. Check vendor name against name
#     2. If multiple matches, check addresses
#     3. If no match, check against namealias
#     4. If still no match, filter by state and check addresses
#     """
#     print(f"\nSearching for match:")
#     print(f"Input Vendor: {vendor_info}")
#     print(f"Input Address: {vendor_address}")
#     print(f"Input State Code: {state_code}")
    
#     # Step 1: Check vendor name against name field
#     batched_prompts = create_batched_prompt(lookup_entries, batch_size)
#     name_matches = []
    
#     print("\nChecking vendor name matches...")
#     for batch_entries in batched_prompts:
#         try:
#             vendor_prompt = f"""
#             Find matching vendors from the list. Return ONLY matching account numbers in list format ["000001"] or ["N"] if no match.

#             Vendor: {vendor_info}

#             Potential matches:
#             {batch_entries}

#             Follow the given rules strictly:

#             Match these cases:
#             - Same company name with different separators (spaces, hyphens, dots)
#             - Main company name with divisions/DBAs after slash
#             - Different variations of company names
#             - Names with/without legal suffixes (Inc, Corp, LLC, Co)
#             - Names with/without location indicators (USA, America)

#             Return ONLY the list of account numbers or ["N"]. No explanations.
#             """
            
#             response = client.chat.completions.create(
#                 model="gpt-4o",
#                 messages=[{"role": "user", "content": vendor_prompt}],
#                 temperature=0,
#                 max_tokens=100
#             )
            
#             result = response.choices[0].message.content.strip()
#             result = result.replace("```json","").replace("```","")
#             result = ast.literal_eval(result)
            
#             if result and result[0] != "N":
#                 name_matches.extend(result)
#                 print(f"Found name matches: {result}")
            
#             time.sleep(1.0)
            
#         except Exception as e:
#             print(f"Error processing vendor name match batch: {e}")
#             continue
    
#     # If single name match found, return it
#     if len(name_matches) == 1:
#         print(f"\nSingle name match found: {name_matches[0]}")
#         return name_matches[0]
    
#     # If multiple name matches found, check addresses
#     elif len(name_matches) > 1:
#         print(f"\nMultiple name matches found ({len(name_matches)}), checking addresses...")
#         matched_data = processed_lookup[processed_lookup['accountnum'].isin(name_matches)].copy()
        
#         for idx, row in matched_data.iterrows():
#             try:
#                 address_prompt = f"""
#                 Compare these addresses and return ONLY "Y" if they match or "N" if they don't.

#                 Address 1: {vendor_address}
#                 Address 2: {row['combined_address']}

#                 Rules:
#                 - Match street number and name
#                 - Match city and state
#                 - Match first 5 digits of ZIP code
#                 - Suite/unit numbers should match if present
#                 """
                
#                 response = client.chat.completions.create(
#                     model="gpt-4o",
#                     messages=[{"role": "user", "content": address_prompt}],
#                     temperature=0,
#                     max_tokens=10
#                 )
                
#                 result = response.choices[0].message.content.strip()
#                 if result == "Y":
#                     print(f"\nFound address match: {row['accountnum']}")
#                     return row['accountnum']
                
#                 time.sleep(1.0)
                
#             except Exception as e:
#                 print(f"Error in address comparison: {e}")
#                 continue
    
#     # If no name matches found or no address matches, check namealias
#     print("\nChecking name alias matches...")
#     alias_batched_prompts = create_alias_batched_prompt(lookup_entries, batch_size)
#     alias_matches = []
    
#     for batch_entries in alias_batched_prompts:
#         try:
#             alias_prompt = f"""
#             Find matching aliases from the list. Return ONLY matching account numbers in list format ["000001"] or ["N"] if no match.

#             Vendor: {vendor_info}

#             Potential matches:
#             {batch_entries}

#             Follow the given rules strictly:

#             Match these cases:
#             - Same company name with different separators
#             - Main company name with divisions/DBAs
#             - Different variations of company names
#             - Names with/without legal suffixes
#             - Names with/without location indicators

#             Return ONLY the list of account numbers or ["N"]. No explanations.
#             """
            
#             response = client.chat.completions.create(
#                 model="gpt-4o",
#                 messages=[{"role": "user", "content": alias_prompt}],
#                 temperature=0,
#                 max_tokens=100
#             )
            
#             result = response.choices[0].message.content.strip()
#             result = result.replace("```json","").replace("```","")
#             result = ast.literal_eval(result)
            
#             if result and result[0] != "N":
#                 alias_matches.extend(result)
#                 print(f"Found alias matches: {result}")
            
#             time.sleep(1.0)
            
#         except Exception as e:
#             print(f"Error processing alias match batch: {e}")
#             continue
    
#     # If single alias match found, return it
#     if len(alias_matches) == 1:
#         print(f"\nSingle alias match found: {alias_matches[0]}")
#         return alias_matches[0]
    
#     # If multiple alias matches found, check addresses
#     elif len(alias_matches) > 1:
#         print(f"\nMultiple alias matches found ({len(alias_matches)}), checking addresses...")
#         matched_data = processed_lookup[processed_lookup['accountnum'].isin(alias_matches)].copy()
        
#         for idx, row in matched_data.iterrows():
#             try:
#                 address_prompt = f"""
#                 Compare these addresses and return ONLY "Y" if they match or "N" if they don't.

#                 Address 1: {vendor_address}
#                 Address 2: {row['combined_address']}

#                 Rules:
#                 - Match street number and name
#                 - Match city and state
#                 - Match first 5 digits of ZIP code
#                 - Suite/unit numbers should match if present
#                 """
                
#                 response = client.chat.completions.create(
#                     model="gpt-4o",
#                     messages=[{"role": "user", "content": address_prompt}],
#                     temperature=0,
#                     max_tokens=10
#                 )
                
#                 result = response.choices[0].message.content.strip()
#                 if result == "Y":
#                     print(f"\nFound address match: {row['accountnum']}")
#                     return row['accountnum']
                
#                 time.sleep(1.0)
                
#             except Exception as e:
#                 print(f"Error in address comparison: {e}")
#                 continue
    
#     # If still no matches, filter by state and check addresses
#     if state_code:
#         print(f"\nNo matches found, filtering by state {state_code} and checking addresses...")
#         state_filtered_entries = [
#             entry for entry in lookup_entries 
#             if entry['state_code'] == state_code
#         ]
        
#         if state_filtered_entries:
#             for entry in state_filtered_entries:
#                 try:
#                     address_prompt = f"""
#                     Compare these addresses and return ONLY "Y" if they match or "N" if they don't.

#                     Address 1: {vendor_address}
#                     Address 2: {entry['combined_address']}

#                     Rules:
#                     - Match street number and name
#                     - Match city and state
#                     - Match first 5 digits of ZIP code
#                     - Suite/unit numbers should match if present
#                     """
                    
#                     response = client.chat.completions.create(
#                         model="gpt-4o",
#                         messages=[{"role": "user", "content": address_prompt}],
#                         temperature=0,
#                         max_tokens=10
#                     )
                    
#                     result = response.choices[0].message.content.strip()
#                     if result == "Y":
#                         print(f"\nFound address match: {entry['accountnum']}")
#                         return entry['accountnum']
                    
#                     time.sleep(1.0)
                    
#                 except Exception as e:
#                     print(f"Error in final address comparison: {e}")
#                     continue
    
#     print("\nNo matches found")
#     return ""

################### WITH STATE FILTERING IN THE NAME MATCH ITSELF + ADDRESS TO ADDRESS MAPPING #################################

# def find_vendor_match(vendor_info: str, vendor_address: str, state_code: str, lookup_entries: List[Dict], processed_lookup: pd.DataFrame, client: openai.Client, batch_size: int = 20) -> str:
#     """
#     Uses GPT to find matching vendor with state filtering first:
#     1. Filter entries by state if available
#     2. Check vendor name against filtered entries
#     3. If multiple matches, check addresses
#     4. If no match, check against namealias
#     5. If still no match, expand search to all states as fallback
#     6. If still no match, perform address-only matching as final check
#     """
#     print(f"\nSearching for match:")
#     print(f"Input Vendor: {vendor_info}")
#     print(f"Input Address: {vendor_address}")
#     print(f"Input State Code: {state_code}")
    
#     # Initial state filtering
#     filtered_entries = lookup_entries
#     if state_code:
#         filtered_entries = [
#             entry for entry in lookup_entries 
#             if entry['state_code'] == state_code
#         ]
#         print(f"\nFiltered to {len(filtered_entries)} entries in state {state_code}")
        
#         # If no entries found in state, keep all entries for fallback
#         if not filtered_entries:
#             print("No entries found in state, using all entries as fallback")
#             filtered_entries = lookup_entries
    
#     # Step 1: Check vendor name against name field
#     batched_prompts = create_batched_prompt(filtered_entries, batch_size)
#     name_matches = []
    
#     print("\nChecking vendor name matches...")
#     for batch_entries in batched_prompts:
#         try:
#             vendor_prompt = f"""
#             Find matching vendors from the list. Return ONLY matching account numbers in list format ["000001"] or ["N"] if no match.

#             Vendor: {vendor_info}

#             Potential matches:
#             {batch_entries}

#             Follow the given rules strictly:

#             Match these cases:
#             - Same company name with different separators (spaces, hyphens, dots)
#             - Main company name with divisions/DBAs after slash
#             - Different variations of company names
#             - Names with/without legal suffixes (Inc, Corp, LLC, Co)
#             - Names with/without location indicators (USA, America)

#             Return ONLY the list of account numbers or ["N"]. No explanations.
#             """
            
#             response = client.chat.completions.create(
#                 model="gpt-4o",
#                 messages=[{"role": "user", "content": vendor_prompt}],
#                 temperature=0,
#                 max_tokens=100
#             )
            
#             result = response.choices[0].message.content.strip()
#             result = result.replace("```json","").replace("```","")
#             result = ast.literal_eval(result)
            
#             if result and result[0] != "N":
#                 name_matches.extend(result)
#                 print(f"Found name matches: {result}")
            
#             time.sleep(3.0)
            
#         except Exception as e:
#             print(f"Error processing vendor name match batch: {e}")
#             continue
    
#     # If single name match found, return it
#     if len(name_matches) == 1:
#         print(f"\nSingle name match found: {name_matches[0]}")
#         return name_matches[0]
    
#     # If multiple name matches found, check addresses
#     elif len(name_matches) > 1:
#         print(f"\nMultiple name matches found ({len(name_matches)}), checking addresses...")
#         matched_data = processed_lookup[processed_lookup['accountnum'].isin(name_matches)].copy()
        
#         for idx, row in matched_data.iterrows():
#             try:
#                 address_prompt = f"""
#                 Compare these addresses and return ONLY "Y" if they match or "N" if they don't.

#                 Address 1: {vendor_address}
#                 Address 2: {row['combined_address']}

#                 Rules:
#                 - Match street number and name
#                 - Match city and state
#                 - Match first 5 digits of ZIP code
#                 - Suite/unit numbers should match if present
#                 """
                
#                 response = client.chat.completions.create(
#                     model="gpt-4o",
#                     messages=[{"role": "user", "content": address_prompt}],
#                     temperature=0,
#                     max_tokens=10
#                 )
                
#                 result = response.choices[0].message.content.strip()
#                 if result == "Y":
#                     print(f"\nFound address match: {row['accountnum']}")
#                     return row['accountnum']
                
#                 time.sleep(1.0)
                
#             except Exception as e:
#                 print(f"Error in address comparison: {e}")
#                 continue
    
#     # If no name matches found, check namealias within state-filtered entries
#     print("\nChecking name alias matches...")
#     alias_batched_prompts = create_alias_batched_prompt(filtered_entries, batch_size)
#     alias_matches = []
    
#     for batch_entries in alias_batched_prompts:
#         try:
#             alias_prompt = f"""
#             Find matching aliases from the list. Return ONLY matching account numbers in list format ["000001"] or ["N"] if no match.

#             Vendor: {vendor_info}

#             Potential matches:
#             {batch_entries}

#             Follow the given rules strictly:

#             Match these cases:
#             - Same company name with different separators
#             - Main company name with divisions/DBAs
#             - Different variations of company names
#             - Names with/without legal suffixes
#             - Names with/without location indicators

#             Return ONLY the list of account numbers or ["N"]. No explanations.
#             """
            
#             response = client.chat.completions.create(
#                 model="gpt-4o",
#                 messages=[{"role": "user", "content": alias_prompt}],
#                 temperature=0,
#                 max_tokens=100
#             )
            
#             result = response.choices[0].message.content.strip()
#             result = result.replace("```json","").replace("```","")
#             result = ast.literal_eval(result)
            
#             if result and result[0] != "N":
#                 alias_matches.extend(result)
#                 print(f"Found alias matches: {result}")
            
#             time.sleep(3.0)
            
#         except Exception as e:
#             print(f"Error processing alias match batch: {e}")
#             continue
    
#     # If single alias match found, return it
#     if len(alias_matches) == 1:
#         print(f"\nSingle alias match found: {alias_matches[0]}")
#         return alias_matches[0]
    
#     # If multiple alias matches found, check addresses
#     elif len(alias_matches) > 1:
#         print(f"\nMultiple alias matches found ({len(alias_matches)}), checking addresses...")
#         matched_data = processed_lookup[processed_lookup['accountnum'].isin(alias_matches)].copy()
        
#         for idx, row in matched_data.iterrows():
#             try:
#                 address_prompt = f"""
#                 Compare these addresses and return ONLY "Y" if they match or "N" if they don't.

#                 Address 1: {vendor_address}
#                 Address 2: {row['combined_address']}

#                 Rules:
#                 - Match street number and name
#                 - Match city and state
#                 - Match first 5 digits of ZIP code
#                 - Suite/unit numbers should match if present
#                 """
                
#                 response = client.chat.completions.create(
#                     model="gpt-4o",
#                     messages=[{"role": "user", "content": address_prompt}],
#                     temperature=0,
#                     max_tokens=10
#                 )
                
#                 result = response.choices[0].message.content.strip()
#                 if result == "Y":
#                     print(f"\nFound address match: {row['accountnum']}")
#                     return row['accountnum']
                
#                 time.sleep(3.0)
                
#             except Exception as e:
#                 print(f"Error in address comparison: {e}")
#                 continue
    
#     # If still no matches and we initially filtered by state, try without state filter
#     if state_code and filtered_entries != lookup_entries:
#         print("\nNo matches found in state, trying without state filter...")
#         return find_vendor_match(vendor_info, vendor_address, None, lookup_entries, processed_lookup, client, batch_size)
    
#     # Final check: Address-only matching as last resort
#     print("\nPerforming final address-only matching check...")
    
#     # Create batches of addresses to process
#     address_batches = [processed_lookup[i:i + batch_size] for i in range(0, len(processed_lookup), batch_size)]
    
#     for batch in address_batches:
#         for _, row in batch.iterrows():
#             try:
#                 # More detailed address comparison prompt for final check
#                 address_prompt = f"""
#                 Compare these addresses and return ONLY "Y" if they are highly similar or "N" if they don't match.

#                 Address 1: {vendor_address}
#                 Address 2: {row['combined_address']}

#                 Rules for matching:
#                 - Street number and name must match exactly
#                 - City must match exactly
#                 - State must match exactly
#                 - First 5 digits of ZIP code must match
#                 - Suite/unit numbers must match if present in both addresses
#                 - Ignore minor differences in formatting (St. vs Street, Ave vs Avenue)
#                 - Ignore case differences
                
#                 Return ONLY "Y" or "N".
#                 """
                
#                 response = client.chat.completions.create(
#                     model="gpt-4o",
#                     messages=[{"role": "user", "content": address_prompt}],
#                     temperature=0,
#                     max_tokens=10
#                 )
                
#                 result = response.choices[0].message.content.strip()
#                 if result == "Y":
#                     print(f"\nFound exact address match: {row['accountnum']}")
#                     return row['accountnum']
                
#                 time.sleep(3.0)
                
#             except Exception as e:
#                 print(f"Error in final address comparison: {e}")
#                 continue
    
#     print("\nNo matches found")
#     return ""

################### WITH STATE FILTERING IN THE NAME MATCH ITSELF + WITHOUT ADDRESS TO ADDRESS MAPPING #################################

# def find_vendor_match(vendor_info: str, vendor_address: str, state_code: str, lookup_entries: List[Dict], processed_lookup: pd.DataFrame, client: openai.Client, batch_size: int = 20) -> str:
#     """
#     Uses GPT to find matching vendor with state filtering first:
#     1. Filter entries by state if available
#     2. Check vendor name against filtered entries
#     3. If multiple matches, check addresses
#     4. If no match, check against namealias
#     5. If still no match, expand search to all states as fallback
#     """
#     print(f"\nSearching for match:")
#     print(f"Input Vendor: {vendor_info}")
#     print(f"Input Address: {vendor_address}")
#     print(f"Input State Code: {state_code}")
    
#     # Initial state filtering
#     filtered_entries = lookup_entries
#     if state_code:
#         filtered_entries = [
#             entry for entry in lookup_entries 
#             if entry['state_code'] == state_code
#         ]
#         print(f"\nFiltered to {len(filtered_entries)} entries in state {state_code}")
        
#         # If no entries found in state, keep all entries for fallback
#         if not filtered_entries:
#             print("No entries found in state, using all entries as fallback")
#             filtered_entries = lookup_entries
    
#     # Step 1: Check vendor name against name field
#     batched_prompts = create_batched_prompt(filtered_entries, batch_size)
#     name_matches = []
    
#     print("\nChecking vendor name matches...")
#     for batch_entries in batched_prompts:
#         try:
#             vendor_prompt = f"""
#             Find matching vendors from the list. Return ONLY matching account numbers in list format ["000001"] or ["N"] if no match.

#             Vendor: {vendor_info}

#             Potential matches:
#             {batch_entries}

#             Follow the given rules strictly:

#             Match these cases:
#             - Same company name with different separators (spaces, hyphens, dots)
#             - Main company name with divisions/DBAs after slash
#             - Different variations of company names
#             - Names with/without legal suffixes (Inc, Corp, LLC, Co)
#             - Names with/without location indicators (USA, America)

#             Return ONLY the list of account numbers or ["N"]. No explanations.
#             """
            
#             response = client.chat.completions.create(
#                 model="gpt-4o",
#                 messages=[{"role": "user", "content": vendor_prompt}],
#                 temperature=0,
#                 max_tokens=100
#             )
            
#             result = response.choices[0].message.content.strip()
#             result = result.replace("```json","").replace("```","")
#             result = ast.literal_eval(result)
            
#             if result and result[0] != "N":
#                 name_matches.extend(result)
#                 print(f"Found name matches: {result}")
            
#             time.sleep(3.0)
            
#         except Exception as e:
#             print(f"Error processing vendor name match batch: {e}")
#             continue
    
#     # If single name match found, return it
#     if len(name_matches) == 1:
#         print(f"\nSingle name match found: {name_matches[0]}")
#         return name_matches[0]
    
#     # If multiple name matches found, check addresses
#     elif len(name_matches) > 1:
#         print(f"\nMultiple name matches found ({len(name_matches)}), checking addresses...")
#         matched_data = processed_lookup[processed_lookup['accountnum'].isin(name_matches)].copy()
        
#         for idx, row in matched_data.iterrows():
#             try:
#                 address_prompt = f"""
#                 Compare these addresses and return ONLY "Y" if they match or "N" if they don't.

#                 Address 1: {vendor_address}
#                 Address 2: {row['combined_address']}

#                 Rules:
#                 - Match street number and name
#                 - Match city and state
#                 - Match first 5 digits of ZIP code
#                 - Suite/unit numbers should match if present
#                 """
                
#                 response = client.chat.completions.create(
#                     model="gpt-4o",
#                     messages=[{"role": "user", "content": address_prompt}],
#                     temperature=0,
#                     max_tokens=10
#                 )
                
#                 result = response.choices[0].message.content.strip()
#                 if result == "Y":
#                     print(f"\nFound address match: {row['accountnum']}")
#                     return row['accountnum']
                
#                 time.sleep(3.0)
                
#             except Exception as e:
#                 print(f"Error in address comparison: {e}")
#                 continue
    
#     # If no name matches found, check namealias within state-filtered entries
#     print("\nChecking name alias matches...")
#     alias_batched_prompts = create_alias_batched_prompt(filtered_entries, batch_size)
#     alias_matches = []
    
#     for batch_entries in alias_batched_prompts:
#         try:
#             alias_prompt = f"""
#             Find matching aliases from the list. Return ONLY matching account numbers in list format ["000001"] or ["N"] if no match.

#             Vendor: {vendor_info}

#             Potential matches:
#             {batch_entries}

#             Follow the given rules strictly:

#             Match these cases:
#             - Same company name with different separators
#             - Main company name with divisions/DBAs
#             - Different variations of company names
#             - Names with/without legal suffixes
#             - Names with/without location indicators

#             Return ONLY the list of account numbers or ["N"]. No explanations.
#             """
            
#             response = client.chat.completions.create(
#                 model="gpt-4o",
#                 messages=[{"role": "user", "content": alias_prompt}],
#                 temperature=0,
#                 max_tokens=100
#             )
            
#             result = response.choices[0].message.content.strip()
#             result = result.replace("```json","").replace("```","")
#             result = ast.literal_eval(result)
            
#             if result and result[0] != "N":
#                 alias_matches.extend(result)
#                 print(f"Found alias matches: {result}")
            
#             time.sleep(3.0)
            
#         except Exception as e:
#             print(f"Error processing alias match batch: {e}")
#             continue
    
#     # If single alias match found, return it
#     if len(alias_matches) == 1:
#         print(f"\nSingle alias match found: {alias_matches[0]}")
#         return alias_matches[0]
    
#     # If multiple alias matches found, check addresses
#     elif len(alias_matches) > 1:
#         print(f"\nMultiple alias matches found ({len(alias_matches)}), checking addresses...")
#         matched_data = processed_lookup[processed_lookup['accountnum'].isin(alias_matches)].copy()
        
#         for idx, row in matched_data.iterrows():
#             try:
#                 address_prompt = f"""
#                 Compare these addresses and return ONLY "Y" if they match or "N" if they don't.

#                 Address 1: {vendor_address}
#                 Address 2: {row['combined_address']}

#                 Rules:
#                 - Match street number and name
#                 - Match city and state
#                 - Match first 5 digits of ZIP code
#                 - Suite/unit numbers should match if present
#                 """
                
#                 response = client.chat.completions.create(
#                     model="gpt-4o",
#                     messages=[{"role": "user", "content": address_prompt}],
#                     temperature=0,
#                     max_tokens=10
#                 )
                
#                 result = response.choices[0].message.content.strip()
#                 if result == "Y":
#                     print(f"\nFound address match: {row['accountnum']}")
#                     return row['accountnum']
                
#                 time.sleep(3.0)
                
#             except Exception as e:
#                 print(f"Error in address comparison: {e}")
#                 continue
    
#     # If still no matches and we initially filtered by state, try without state filter
#     if state_code and filtered_entries != lookup_entries:
#         print("\nNo matches found in state, trying without state filter...")
#         return find_vendor_match(vendor_info, vendor_address, None, lookup_entries, processed_lookup, client, batch_size)
    
#     print("\nNo matches found")
#     return ""


############################ UPDATED STATE FILTERING IN NAME MATCH ITSELF WITHOUT ADDRESS TO ADDRESS TO MATCHING  ##################

def find_vendor_match(vendor_info: str, vendor_address: str, state_code: str, lookup_entries: List[Dict], processed_lookup: pd.DataFrame, client: openai.Client, batch_size: int = 20) -> str:
    """
    Uses GPT to find matching vendor following the optimized matching flow:
    1. Within state: Check vendor name against name
    2. Within state: If multiple matches, check addresses
    3. Within state: Check against namealias
    4. Within state: If multiple alias matches, check addresses
    5. If no matches in state: Check name and alias across all entries
    """
    print(f"\nSearching for match:")
    print(f"Input Vendor: {vendor_info}")
    print(f"Input Address: {vendor_address}")
    print(f"Input State Code: {state_code}")
    
    # Filter entries by state if state_code provided
    current_entries = [
        entry for entry in lookup_entries 
        if entry['state_code'] == state_code
    ] if state_code else []
    
    if current_entries:
        print(f"\nChecking matches within state {state_code}...")
        # Step 1: Check vendor name against name field within state
        batched_prompts = create_batched_prompt(current_entries, batch_size)
        name_matches = []
        
        print("\nChecking vendor name matches...")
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
                print(f"Error processing vendor name match batch: {e}")
                continue
        
        # If single name match found within state, return it
        if len(name_matches) == 1:
            print(f"\nSingle name match found: {name_matches[0]}")
            return name_matches[0]
        
        # If multiple name matches found within state, check addresses
        elif len(name_matches) > 1:
            print(f"\nMultiple name matches found ({len(name_matches)}), checking addresses...")
            matched_data = processed_lookup[processed_lookup['accountnum'].isin(name_matches)].copy()
            
            for idx, row in matched_data.iterrows():
                try:
                    address_prompt = f"""
                    Compare these addresses and return ONLY "Y" if they match or "N" if they don't.

                    Address 1: {vendor_address}
                    Address 2: {row['combined_address']}

                    Rules:
                    - Match street number and name
                    - Match city and state
                    - Match first 5 digits of ZIP code
                    - Suite/unit numbers should match if present
                    """
                    
                    response = client.chat.completions.create(
                        model="gpt-4o",
                        messages=[{"role": "user", "content": address_prompt}],
                        temperature=0,
                        max_tokens=10
                    )
                    
                    result = response.choices[0].message.content.strip()
                    if result == "Y":
                        print(f"\nFound address match: {row['accountnum']}")
                        return row['accountnum']
                    
                    time.sleep(1.0)
                    
                except Exception as e:
                    print(f"Error in address comparison: {e}")
                    continue
        
        # If no name matches found or no address matches, check namealias within state
        print("\nChecking name alias matches...")
        alias_batched_prompts = create_alias_batched_prompt(current_entries, batch_size)
        alias_matches = []
        
        for batch_entries in alias_batched_prompts:
            try:
                alias_prompt = f"""
                Find matching aliases from the list. Return ONLY matching account numbers in list format ["000001"] or ["N"] if no match.

                Vendor: {vendor_info}

                Potential matches:
                {batch_entries}

                Follow the given rules strictly:

                Match these cases:
                - Same company name with different separators
                - Main company name with divisions/DBAs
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
        
        # If single alias match found within state, return it
        if len(alias_matches) == 1:
            print(f"\nSingle alias match found: {alias_matches[0]}")
            return alias_matches[0]
        
        # If multiple alias matches found within state, check addresses
        elif len(alias_matches) > 1:
            print(f"\nMultiple alias matches found ({len(alias_matches)}), checking addresses...")
            matched_data = processed_lookup[processed_lookup['accountnum'].isin(alias_matches)].copy()
            
            for idx, row in matched_data.iterrows():
                try:
                    address_prompt = f"""
                    Compare these addresses and return ONLY "Y" if they match or "N" if they don't.

                    Address 1: {vendor_address}
                    Address 2: {row['combined_address']}

                    Rules:
                    - Match street number and name
                    - Match city and state
                    - Match first 5 digits of ZIP code
                    - Suite/unit numbers should match if present
                    """
                    
                    response = client.chat.completions.create(
                        model="gpt-4o",
                        messages=[{"role": "user", "content": address_prompt}],
                        temperature=0,
                        max_tokens=10
                    )
                    
                    result = response.choices[0].message.content.strip()
                    if result == "Y":
                        print(f"\nFound address match: {row['accountnum']}")
                        return row['accountnum']
                    
                    time.sleep(1.0)
                    
                except Exception as e:
                    print(f"Error in address comparison: {e}")
                    continue
    
    # If no matches found within state or no state filter, check all entries
    print("\nNo matches found within state, checking all entries...")
    
    # Check name matches across all entries
    all_batched_prompts = create_batched_prompt(lookup_entries, batch_size)
    all_name_matches = []
    
    for batch_entries in all_batched_prompts:
        try:
            vendor_prompt = f"""
            Find EXACT matching vendors from the list. Return ONLY matching account numbers in list format ["000001"] or ["N"] if no match.
            Return ["N"] unless you are COMPLETELY CERTAIN it is the same company.

            Vendor: {vendor_info}

            Potential matches:
            {batch_entries}

            Follow these strict matching rules:
            - Must match the main company name exactly (ignoring spaces, hyphens, dots)
            - If one name contains additional divisions/DBAs after slash, the main name must still match exactly
            - Legal suffixes (Inc, Corp, LLC) and location indicators (USA, America) can be ignored
            - If there's ANY doubt about the match, return ["N"]
            - DO NOT return matches unless you are 100% certain it's the same company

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
                all_name_matches.extend(result)
                print(f"Found name matches across all entries: {result}")
            
            time.sleep(1.0)
            
        except Exception as e:
            print(f"Error processing all-entries name match batch: {e}")
            continue
    
    # If name matches found, return the first match
    if all_name_matches:
        print(f"\nFound name match across all entries: {all_name_matches[0]}")
        return all_name_matches[0]
    
    # If no name matches, check alias matches across all entries
    print("\nChecking alias matches across all entries...")
    all_alias_batched_prompts = create_alias_batched_prompt(lookup_entries, batch_size)
    all_alias_matches = []
    
    for batch_entries in all_alias_batched_prompts:
        try:
            alias_prompt = f"""
            Find EXACT matching aliases from the list. Return ONLY matching account numbers in list format ["000001"] or ["N"] if no match.
            Return ["N"] unless you are COMPLETELY CERTAIN it is the same company.

            Vendor: {vendor_info}

            Potential matches:
            {batch_entries}

            Follow these strict matching rules:
            - Must match the alias or main company name exactly (ignoring spaces, hyphens, dots)
            - If one name contains additional divisions/DBAs after slash, the main name must still match exactly
            - Legal suffixes (Inc, Corp, LLC) and location indicators (USA, America) can be ignored
            - If there's ANY doubt about the match, return ["N"]
            - DO NOT return matches unless you are 100% certain it's the same company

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
                all_alias_matches.extend(result)
                print(f"Found alias matches across all entries: {result}")
            
            time.sleep(1.0)
            
        except Exception as e:
            print(f"Error processing all-entries alias match batch: {e}")
            continue
    
    # If alias matches found, return the first match
    if all_alias_matches:
        print(f"\nFound alias match across all entries: {all_alias_matches[0]}")
        return all_alias_matches[0]
    
    print("\nNo matches found")
    return ""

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