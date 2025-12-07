import pandas as pd
import openai
import time
from typing import List, Dict
import time
from datetime import datetime, timedelta


def combine_address_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Combines address-related columns into a single address column
    """
    result_df = df.copy()
    # Convert accountnum to string to preserve leading zeros
    result_df['BR LOC'] = result_df['BR LOC'].astype(str) 
    
    address_columns = ['Name', 'Street Address']
    result_df['combined_address'] = result_df[address_columns].fillna('').apply(
        lambda x: ', '.join(str(val) for val in x if val != ''), axis=1
    )
    return result_df[['BR LOC', 'combined_address']]

def chunk_dataframe(df: pd.DataFrame, chunk_size: int) -> List[pd.DataFrame]:
    """
    Splits a dataframe into smaller chunks
    """
    return [df[i:i + chunk_size] for i in range(0, len(df), chunk_size)]

# def find_address_match(address: str, lookup_entries: List[Dict], client: openai.Client, batch_size: int = 20) -> str:
#     """
#     Uses GPT to find matching addresses by processing lookup entries in batches
#     Returns batch number if match found, None otherwise
#     """
#     # Split lookup entries into smaller batches
#     lookup_batches = [lookup_entries[i:i + batch_size] for i in range(0, len(lookup_entries), batch_size)]
    
#     for batch in lookup_batches:
#         try:
#             prompt = f"""
#             Find if the addresses matches any entry from the list below. Return ONLY the branch number if there's a match, 
#             or 'NO_MATCH' if there isn't one. Don't include any other text, scores, or explanations.

#             addresses to match: {address}

#             Potential matches:
#             {[f"Branch: {entry['BR LOC']}  - Address: {entry['combined_address']}" for entry in batch]}

#             Consider these when matching:
#             - Different spellings and abbreviations
#             - Address similarities
#             """
            
#             response = client.chat.completions.create(
#                 model="gpt-4o",
#                 messages=[{"role": "user", "content": prompt}],
#                 temperature=0,
#                 max_tokens=50
#             )
            
#             result = response.choices[0].message.content.strip()
            
#             if result != 'NO_MATCH':
#                 return result
            
#             # Add small delay between batch requests
#             time.sleep(0.1)
                
#         except Exception as e:
#             print(f"Error processing batch for address {address}: {e}")
#             continue
    
#     return None


# def process_address_matching(
#     #main_file_path: str,
#     all_docs_output,
#     lookup_file_path: str,
#     output_path: str,
#     azure_endpoint: str,
#     azure_key: str,
#     chunk_size: int = 100,
#     lookup_batch_size: int = 20
# ) -> None:
#     """
#     Main function to process address matching and update branch numbers
#     """
#     # Read files with account numbers as strings to preserve leading zeros
#     #all_df = pd.read_csv(main_file_path)
#     all_df = all_docs_output.copy()
#     lookup_df = pd.read_excel(lookup_file_path, dtype={'BR LOC': str})
    
#     # Process vendor lookup file
#     processed_lookup = combine_address_columns(lookup_df)
#     lookup_entries = processed_lookup.to_dict('records')
    
#     # Initialize Azure OpenAI client
#     client = openai.AzureOpenAI(
#         api_key=azure_key,
#         api_version="2024-08-01-preview",
#         azure_endpoint=azure_endpoint
#     )
    
#     print("all shape is: ",all_df.shape)
#     # Add account_number column
#     main_df=all_df[['Street address']].copy()
#     main_df.drop_duplicates(keep='first',inplace=True)
#     print("size after removing duplicates is")
    
#     # Add account_number column
#     main_df['branch_number'] = None
    
#     #main_df_only=main_df[0:10].copy()
#     print("main shape is: ",main_df.shape)
    
#     # Process in chunks
#     chunks = chunk_dataframe(main_df, chunk_size)
    
#     print("chunk size are: ",len(chunks))
    
#     #exit()
#     all_branch_nos=[]
#     for i, chunk in enumerate(chunks):
#         print(f"Processing chunk {i+1}/{len(chunks)}")
        
#         for idx, row in chunk.iterrows():
#             vendor_name = row['Street address']
#             branch_num = find_address_match(
#                 vendor_name, 
#                 lookup_entries, 
#                 client,
#                 batch_size=lookup_batch_size
#             )
            
#             # Update account number if match found
#             if branch_num:
#                 all_branch_nos.append(branch_num)
#             else:
#                 all_branch_nos.append("")
#             # Update account number if match found
#             if branch_num:
#                 main_df.at[idx, 'branch_number'] = branch_num

#     print("all branch details are",all_branch_nos)
    
#     #exit()
#     main_df['branch_number']=all_branch_nos
#     print("main df only cols are",main_df.shape,main_df.columns)
#     # final_chunk=pd.concat(all_chunks,axis=0)
#     # final_chunk['account_number']=np.where(final_chunk['account_number']=="N","",final_chunk['account_number'])
#     sub_set=main_df[['Street address','branch_number']].copy()
#     print("subset is",sub_set)
#     final_data=pd.merge(all_df,sub_set,on=['Street address'],how='left')
#     print("final data shape is:",final_data.columns, final_data.shape)
#     print("look up shape is: ",lookup_df.shape,lookup_df.columns)
#     final_data_add_accnt=pd.merge(final_data,lookup_df,left_on=["branch_number"],right_on=["BR LOC"],how='left')
#     final_data.to_excel(output_path,index=False)
#     #final_data_add_accnt.to_excel("/home/azureuser/Eliyaz/LookupResults/test3_12_11_validation_small_sample_branch_lookup.xlsx",index=False)
#     return final_data
#     # Save final results, preserving the account number format
#     # with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
#     #     main_df.to_excel(writer, index=False)
#     #     # Format the account_number column as text in Excel
#     #     workbook = writer.book
#     #     worksheet = writer.sheets['Sheet1']
#     #     for idx, col in enumerate(main_df.columns):
#     #         if col == 'branch_number':
#     #             for row in range(len(main_df) + 1):  # +1 for header
#     #                 cell = worksheet.cell(row=row+1, column=idx+1)
#     #                 cell.number_format = '@'  # Format as text

#     print("Processing completed!")

def find_address_match(address: str, lookup_entries: List[Dict], client: openai.Client, batch_size: int = 20) -> str:
    """
    Uses GPT to find matching addresses by processing lookup entries in batches
    Returns batch number if match found, None otherwise
    """
    # Check if address is empty or None
    if not address or pd.isna(address) or str(address).strip() == '':
        return None
        
    # Split lookup entries into smaller batches
    lookup_batches = [lookup_entries[i:i + batch_size] for i in range(0, len(lookup_entries), batch_size)]
    
    for batch in lookup_batches:
        try:
            prompt = f"""
            Find if the address matches any entry from the list below. Return ONLY the branch number if there's a match, 
            or 'NO_MATCH' if there isn't one. Don't include any other text, scores, or explanations.
            If the input address is empty or invalid, return 'NO_MATCH'.

            Address to match: {address}

            Potential matches:
            {[f"Branch: {entry['BR LOC']}  - Address: {entry['combined_address']}" for entry in batch]}

            Rules for matching:
            1. If input address is empty or invalid, return 'NO_MATCH'
            2. Consider different spellings and abbreviations
            3. Address must have significant similarity to be considered a match
            4. Don't match partial addresses or single words
            """
            
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                temperature=0,
                max_tokens=50
            )
            
            result = response.choices[0].message.content.strip()
            
            # Additional validation of the result
            if result != 'NO_MATCH' and result in [entry['BR LOC'] for entry in batch]:
                return result
            
            time.sleep(0.1)
                
        except Exception as e:
            print(f"Error processing batch for address {address}: {e}")
            continue
    
    return None

def process_address_matching(
    all_docs_output,
    lookup_file_path: str,
    output_path: str,
    azure_endpoint: str,
    azure_key: str,
    chunk_size: int = 100,
    lookup_batch_size: int = 20
) -> None:
    """
    Main function to process address matching and update branch numbers
    """
    all_df = all_docs_output.copy()
    lookup_df = pd.read_excel(lookup_file_path, dtype={'BR LOC': str})
    
    # Process vendor lookup file
    processed_lookup = combine_address_columns(lookup_df)
    lookup_entries = processed_lookup.to_dict('records')
    
    # Initialize Azure OpenAI client
    client = openai.AzureOpenAI(
        api_key=azure_key,
        api_version="2024-08-01-preview",
        azure_endpoint=azure_endpoint
    )
    
    # Create main dataframe with only valid street addresses
    main_df = all_df[['Street address']].copy()
    main_df.drop_duplicates(keep='first', inplace=True)
    
    # Initialize branch_number column
    main_df['branch_number'] = None
    
    # Process in chunks
    chunks = chunk_dataframe(main_df, chunk_size)
    all_branch_nos = []
    
    for i, chunk in enumerate(chunks):
        print(f"Processing chunk {i+1}/{len(chunks)}")
        
        for idx, row in chunk.iterrows():
            street_address = row['Street address']
            # Skip empty or invalid addresses
            if pd.isna(street_address) or str(street_address).strip() == '':
                all_branch_nos.append('')
                continue
                
            branch_num = find_address_match(
                street_address, 
                lookup_entries, 
                client,
                batch_size=lookup_batch_size
            )
            
            all_branch_nos.append(branch_num if branch_num else '')
    
    main_df['branch_number'] = all_branch_nos
    
    # Merge results back to original dataframe
    sub_set = main_df[['Street address', 'branch_number']].copy()
    final_data = pd.merge(all_df, sub_set, on=['Street address'], how='left')
    
    # Save the results
    final_data.to_excel(output_path, index=False)
    return final_data

# Example usage
# if __name__ == "__main__":
#     config = {
#         #'main_file_path': '/home/azureuser/Eliyaz/Results/124Test_Small_Sample_filtered_Challengineg_Invoice_AI_DI_entityExtraction.csv',
#         'main_file_path': '/home/azureuser/Eliyaz/Results/12_06_Small_Sample_filtered_Challengineg_Invoice_AI_DI_entityExtraction.csv',
#         'lookup_file_path': '/home/azureuser/Eliyaz/Lookup_Input/Branchlookup.xlsx',
#         'output_path': '/home/azureuser/Eliyaz/LookupResults/12_11_675_samples_branchlookup_output_with_branch_numbers_pipeline.xlsx',
#         'azure_endpoint': 'https://oai-dexko-dev.openai.azure.com/openai/deployments/gpt-4o/chat/completions?api-version=2024-08-01-preview',
#         'azure_key': 'YOUR_AZURE_OPENAI_KEY',
#         'chunk_size': 100,
#         'lookup_batch_size': 200
#     }
    
#     start_time = datetime.now()
#     print(f"script start time is: {start_time}")
#     process_address_matching(**config)
#     end_time = datetime.now()
#     total_time = end_time - start_time
#     print(f"[INFO] Total script execution time for whole process is: {total_time}")