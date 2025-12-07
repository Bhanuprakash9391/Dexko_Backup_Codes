import os
import base64
import json
import re
from datetime import datetime
import fitz  # PyMuPDF
from PIL import Image
import pandas as pd
from openai import OpenAI
from azure.core.credentials import AzureKeyCredential
from openai import AzureOpenAI
from docx2pdf import convert as docx2pdf_convert
import utils
import numpy as np
import log_file
import shutil
import io

logger=log_file.get_logger()

# def convert_doc_to_pdf(doc_path):
#     """Convert DOC/DOCX to PDF"""
#     if doc_path.lower().endswith(('.doc', '.docx')):
#         pdf_path = doc_path.rsplit('.', 1)[0] + '.pdf'
#         docx2pdf_convert(doc_path, pdf_path)
#         return pdf_path
#     return doc_path

# Set your API keys here
#os.environ["UNSTRUCTURED_API_KEY"] = "ca8YlBBZLL7WSyuXILra8sjwb8jXzV"
#os.environ["AZURE_OPENAI_KEY"] = "5694e71b4f024293a21c2759c335252e"
#os.environ["AZURE_OPENAI_ENDPOINT"] = "https://oai-dexko.openai.azure.com/openai/deployments/GPT_4o_Dexko_Test/chat/completions?api-version=2024-08-01-preview"  # e.g., "https://your-resource.openai.azure.com/"

def get_azure_openai_client(azure_openai_endpoint, azure_openai_api_key, deployment_name) -> AzureOpenAI:
    """Initialize Azure OpenAI client with proper configuration"""
    # api_base = "https://oai-dexko.openai.azure.com/openai/deployments/GPT_4o_Dexko_Test/chat/completions?api-version=2024-08-01-preview"  # e.g., "https://your-resource.openai.azure.com/"
    # api_key="5694e71b4f024293a21c2759c335252e"
    # deployment_name="GPT_4o_Dexko_Test"
    #api_base = "https://oai-dexko-dev.openai.azure.com/openai/deployments/gpt-4o/chat/completions?api-version=2024-08-01-preview"  # e.g., "https://your-resource.openai.azure.com/"
    #api_key="YOUR_AZURE_OPENAI_KEY"
    #deployment_name="gpt-4o"
    #api_version = '2024-02-15-preview' # this might change in the future
    client = AzureOpenAI(
        api_key=azure_openai_api_key,
        api_version="2024-08-01-preview",
        #azure_endpoint=api_base,
        base_url=f"{azure_openai_endpoint}openai/deployments/{deployment_name}",
    )
    return client


def convert_pdf_to_single_image(file_path):
    """Convert PDF to a single combined image"""
    if file_path.lower().endswith('.pdf'):
        try:
            pdf_document = fitz.open(file_path)
            images = []

            for page_number in range(pdf_document.page_count):
                page = pdf_document[page_number]
                pix = page.get_pixmap(matrix=fitz.Matrix(300/72, 300/72))  # 300 DPI
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                images.append(img)

            pdf_document.close()

            # Combine images vertically 
            total_height = sum(img.height for img in images)
            max_width = max(img.width for img in images)
            combined_image = Image.new('RGB', (max_width, total_height))

            y_offset = 0
            for img in images:
                combined_image.paste(img, (0, y_offset))
                y_offset += img.height

            # Save combined image
            combined_image_path = f"{file_path}_combined.jpg"
            combined_image.save(combined_image_path, 'JPEG', quality=95)
            return combined_image_path
        except Exception as e:
            print(f"Error processing PDF {file_path}: {str(e)}")
            return None
    return file_path

def convert_to_images(file_path,file_folder):
        """Convert PDF to images using PyMuPDF"""
        # split_content=file_path.split('/')[:-1]
        # file_folder='/'.join(split_content)
        # #print("file folder is",file_folder)
        file_name=file_path.split('/')[-1].lower().replace(".pdf","")
        if file_path.lower().endswith('.pdf'):
            image_paths = []
            pdf_document = fitz.open(file_path)
            #print("inside files")
            for page_number in range(pdf_document.page_count):
                page = pdf_document[page_number]
                pix = page.get_pixmap(matrix=fitz.Matrix(300/72, 300/72))  # 300 DPI
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                image_path = f"{file_folder}/Temp/{file_name}_{page_number + 1}.jpg"
                #print("Image path is",image_path)
                img.save(image_path, 'JPEG', quality=95)
                image_paths.append(image_path)

            pdf_document.close()
            return image_paths
        return [file_path]


def encode_image(image_path):
    """Encode image to base64"""
    with open(image_path, "rb") as image_file:
        #print("inside encode")
        return base64.b64encode(image_file.read()).decode('utf-8')

def analyze_image(client, image_path,deployment_name="gpt-4o"):
    """Analyze image using GPT-4 Vision"""
    try:
        # Ensure the image is in a supported format
        #print("inside analyze image")
        with Image.open(image_path) as img:
            # Convert to RGB if it's not
            if img.mode != 'RGB':
                #print("inside not rgb")
                img = img.convert('RGB')
            # Save as JPEG
            temp_path = f"{image_path}_temp.jpg"
            #print("temporary path is",temp_path)
            img.save(temp_path, 'JPEG', quality=95)

        base64_image = encode_image(temp_path)
        #print("base64 image is",base64_image)
        response = client.chat.completions.create(
            #model="gpt-4-vision-preview",
            model=deployment_name,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "Classify whether this is a Statement or Invoice or Other? Please provide a confidence score between 0 and 1, where 1 means you're absolutely certain about the class. If document is Invoice return shipping cost value and freight cost value, return cost values which are numbers only, strictly check for shipping and freight cost values only and don't consider other field values like surcharges or additional charges as shipping or freight, don't assume 0 if cost values not present and only return empty string for shipping and freight if you don't see any corresponding values. Respond in JSON format with four fields: 'class_type' (string) with values as Invoice, Statement or Other, 'confidence' (float), 'Shipping' (float), 'Freight' (float)."
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url":f"data:image/jpeg;base64,{base64_image}"
                                }
                        }
                    ]
                }
            ],
            max_tokens=500
        )
        return response.choices[0].message.content
    
    except Exception as e:
        print(f"Error analyzing image {image_path}: {str(e)}")
        return json.dumps({'class_type': False, 'confidence': 0.0, 'error': str(e)})
    finally:
        # Clean up the temporary file
        if 'temp_path' in locals() and os.path.exists(temp_path):
            os.remove(temp_path)

def parse_analysis_result(analysis_text):
    """Parse the JSON response from GPT-4 Vision"""
    try:
        start_idx = analysis_text.find('{')
        end_idx = analysis_text.rfind('}') + 1
        if start_idx != -1 and end_idx != -1:
            json_str = analysis_text[start_idx:end_idx]
            result = json.loads(json_str)
            return result
        return {'class_type': False, 'confidence': 0.0, 'Shipping': "", "Freight": "", "Error":""}
    except json.JSONDecodeError:
        return {'class_type': False, 'confidence': 0.0, 'Shipping': "", "Freight": "", "Error":""}


def process_folder(container,folder_path, azure_openai_endpoint, azure_openai_api_key, deployment_name, logger):
    """Process all documents in a folder"""
    try:
    #client = OpenAI(api_key=api_key)
        client = get_azure_openai_client(azure_openai_endpoint, azure_openai_api_key, deployment_name)
    except Exception as e:
        logger.error("Please provide correct azure open ai credentials, make sure all the details are provided correctly")
    try:
        print("inside classification")
        results = []
        not_processed_files=[]
        error_str=[]
        error_data=pd.DataFrame()
        downloads_dir=os.getcwd()+'/Downloads/'
        print("downloads dir is: ",downloads_dir)
        #os.makedirs(os.path.dirname(downloads_dir), exist_ok=True)
        #os.makedirs(os.path.dirname(folder_path+'/Temp/'), exist_ok=True)
        #os.makedirs(os.path.dirname(downloads_dir+'Temp/'), exist_ok=True)
        invoice_folder,statement_folder,other_folder="","",""
    except Exception as e:
        print("exception is: ",str(e))
        logger.error("Please make sure program has access to create temp directory in the source directory path provided where raw files are present")
    # for file in os.listdir(folder_path):
    #     file_path = os.path.join(folder_path, file)
    #     print("file name is",file_path)
    file_count=0
    #print("blob list is",folder_path)
    for filename in folder_path:
        if filename.name=="Data":
                continue
        else:
            file=re.sub("Data"+'/',"",filename.name)
        #file=filename.name
        #print("inside files")
        os.makedirs(os.path.dirname(downloads_dir), exist_ok=True)
        download_file_path = os.path.join(downloads_dir, file)
        with open(file=download_file_path, mode="wb") as download_file:
            download_file.write(container.download_blob(filename.name).readall())
        file_count+=1
        # if(file_count==20):
        #     file_count=file_count-1 
        #     break
        print("file name is: ",file)
        #file_path = os.path.join(folder_path, file)
        #print("file name is",file_path)
        #if file.lower().endswith(('.pdf', '.doc', '.docx', '.jpg', '.jpeg', '.png')):
        #split_content=file_path.split('/')[:-1]
        #split_for_parent=file_path.split('/')[:-2]
        #file_folder='/'.join(split_content)
        #parent_folder='/'.join(split_for_parent)
        #print("file folder is",file_folder)
        #file_name=file_path.split('/')[-1].lower().replace(".pdf","")
        if file.lower().endswith(('.pdf')):
            try:
                #pdf_path = convert_doc_to_pdf(file_path)
                #print("convert pdf to image",file_path)
                #logger.info("Converting pdf document to images")
                os.makedirs(os.path.dirname(downloads_dir+'Temp/'), exist_ok=True)
                image_paths = convert_to_images(download_file_path,downloads_dir)
                #print("image paths are",image_paths)
                #break
                check_page_count=0
                for page_no,img_path in enumerate(image_paths):
                    if img_path:
                        page_no+=1
                        analysis = analyze_image(client, img_path)
                        print("analysis results are",analysis)
                        parsed_result = parse_analysis_result(analysis)
                        if(parsed_result.get('class_type', False) in ["Statement","Invoice"]):
                            if parsed_result.get('class_type', False)=="Statement" and check_page_count==0:
                                #utils.copy_images_to_directory(parent_folder,"Statement",image_paths)
                                results.append({
                                'Timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                'File Name': file,
                                'Page No': page_no,
                                'Class Type': parsed_result.get('class_type', False),
                                'Confidence Score': parsed_result.get('confidence', 0.0),
                                'Shipping':"",
                                'Freight':"",
                                'Error': ""
                            })
                                #statement_folder=utils.copy_file_to_directory(parent_folder,"Statement",file_path)
                                statement_folder=utils.copy_file_to_container_directory("bronze","silver","Statement",filename.name,file)
                                #statement_folder=utils.copy_file_to_container_directory("bronze","bronze","Archive/"+start_time+"/ProcessedFiles/",file)
                                break 
                            elif parsed_result.get('class_type', False)=="Invoice":
                                #utils.copy_images_to_directory(parent_folder,"Invoice",image_paths)
                                #current_page=page_no
                                #if page_no<=:
                                results.append({
                                'Timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                'File Name': file,
                                'Page No': page_no,
                                'Class Type': parsed_result.get('class_type', False),
                                'Confidence Score': parsed_result.get('confidence', 0.0),
                                'Shipping':parsed_result.get('Shipping', ""),
                                'Freight':parsed_result.get('Freight', ""),
                                'Error': ""
                            })
                                if check_page_count==0:
                                    #invoice_folder=utils.copy_file_to_directory(parent_folder,"Invoice",file_path)
                                    invoice_folder=utils.copy_file_to_container_directory("bronze","silver","Invoice",filename.name,file)
                                    check_page_count=1
                    
                        if parsed_result.get('class_type', False)=="Other" and page_no==len(image_paths) and check_page_count==0:
                            results.append({
                                'Timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                'File Name': file,
                                'Page No': page_no,
                                'Class Type': parsed_result.get('class_type', False),
                                'Confidence Score': parsed_result.get('confidence', 0.0),
                                'Shipping':"",
                                'Freight':"",
                                'Error': ""
                            })
                            
                            #utils.copy_images_to_directory(parent_folder,"Other",image_paths)
                            #other_folder=utils.copy_file_to_directory(parent_folder,"Other",file_path)
                            other_folder=utils.copy_file_to_container_directory("bronze","silver","Other",filename.name,file)
                            #other_folder=utils.copy_file_to_container_directory("bronze","bronze","Other",file)
                # for img_path in image_paths:
                #     # Clean up temporary image files
                #     if img_path != file_path:
                #         os.remove(img_path)
                shutil.rmtree(downloads_dir)
                
                # Clean up temporary PDF if converted from DOC
                # if pdf_path != file_path:
                #     os.remove(pdf_path)
                
            except Exception as e:
                results.append({
                    'Timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    'File Name': file,
                    'Page No': "",
                    'Class Type': False,
                    'Confidence Score': 0.0,
                    'Shipping':"",
                    'Freight':"",
                    'Error': str(e)
                })
                not_processed_files.append(file)
                error_str.append(str(e))
                logger.error("Not able to process file:{0} during classification due to error: {1}".format(file,str(e)))
                print("Not able to process file during classification due to error: {0}".format(str(e)))
                #error_data["File Name"]=not_processed_files
                #error_data["Error"]=error_str
        else:
            if file=="Temp":
                continue
            else:
                not_processed_files.append(file)
                error_str.append("only pdf file format is supported")
                logger.error("File: {0} is not processed as its not a pdf".format(file))
        #shutil.rmtree(downloads_dir)
    
    print("file count is",file_count)
    logger.info("Total File count is: {0}".format(file_count))
    error_data["File Name"]=not_processed_files
    error_data["Error"]=error_str
    return file_count,results, invoice_folder, statement_folder, other_folder, error_data

def export_to_excel(results, results_folder, output_path, start_time):
    """Export results to Excel file"""
    df_dict={'Timestamp': [datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
                    'File Name': ["No File"],
                    'Page No': [""],
                    'Class Type': [False],
                    'Confidence Score': [0.0],
                    'Shipping':[""],
                    'Freight':[""],
                    'Error': ["Not able to perform Classification on provided documents, Please check logs for more information"]}
    df_excel_dict=pd.DataFrame()
    try:    
        if not results:
            print("No results to export")
            logger.error("Not able to perform classification on the files")
            df=pd.DataFrame(df_dict)
            return df,df_excel_dict

        df = pd.DataFrame(results)
        df['Shipping_Freight']=np.where(df['Freight']!="",df['Freight'],df['Shipping'])
        df_excel=df.copy()
        df_excel["Priority"]=np.where(df_excel["Class Type"]=="Invoice",1,np.where(df_excel["Class Type"]=="Statement",2,3))
        df_excel.sort_values(by=['File Name',"Priority"],ascending=True,inplace=True)
        df_excel.drop_duplicates(subset=["File Name"],inplace=True)
        #df_excel=df_excel[["Timestamp",	"File Name", "Class Type", "Confidence Score"]].copy()
        df_excel=df_excel[["Timestamp",	"File Name", "Class Type"]].copy()
        print("classification shape after remove dups is",df_excel.shape)
        # Create output directory if it doesn't exist
        #os.makedirs(os.path.dirname(output_path), exist_ok=True)
        # Export to Excel
        utils.upload_excel_to_blob(df_excel,start_time,"gold",results_folder,output_path)
        #df_excel.to_excel(output_path, index=False, engine='openpyxl')
        print(f"Results exported to: {output_path}")
        print("classification shape with dups is",df.shape)
        return df, df_excel
    except Exception as e:
        df=pd.DataFrame(df_dict)
        logger.error("Not able to save classification results into file, error is: {0}".format(str(e)))
        return df, df_excel_dict
        
# Example usage
# if __name__ == "__main__":
#     #api_key = "YOUR_OPENAI_API_KEY_WnioaqDg20xEVJMe7uSaL6lAyLy7wRC2Q6XnT3BlbkFJ7AM_TajBIHcWLcmhxNO7ofPxbbfD41WxkU4iBV-wS6HZlNHjSH8g1hAm-XVjt2SpLjV_QoFd8A"
#     api_key = "YOUR_OPENAI_API_KEY_e4T0Si2dNtXfcr2CneH47KoNwOdtpVgSWRyo3UCtQYvT3BlbkFJQCzmUkFduE0e9qrFzr2bD17dgeOZnzQ0cTp4Z3KZ5TBSLdWMe_gqeCBqHiSppnwQP0QkEFYuIA"
#     folder_path = "/home/azureuser/Eliyaz/TestSample"
#     output_path = "/home/azureuser/Eliyaz/Results/30Samples_multi_classification_results.xlsx"

#     results = process_folder(folder_path, api_key)
#     export_to_excel(results, output_path)