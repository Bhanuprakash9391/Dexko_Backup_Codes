# DexKoAI_Code

This folder contains the primary AI-powered document processing pipeline for DexKo. It includes modules for document classification, information extraction, vendor/branch lookup, and integration with Azure Dataverse.

## Key Components

### Main Scripts
- `main.py` - Orchestrates the entire pipeline: document classification, invoice/statement extraction, branch/vendor lookup, and Dataverse push.
- `documentclassification.py` - Classifies documents (PDFs) as Invoice, Statement, or Other using Azure OpenAI GPT-4 Vision.
- `doc_intelligence_entity_extraction.py` - Extracts structured information from invoices and statements using Azure Document Intelligence and GPT-4.
- `branch_lookup.py` - Maps extracted addresses to branch numbers using Azure OpenAI.
- `vendorlookup.py` - Maps vendor names and addresses to vendor accounts using Azure OpenAI.
- `dataverse_util.py` - Utilities for interacting with Microsoft Dataverse (Dynamics 365) for data upload.
- `utils.py` - Helper functions for Azure Blob Storage operations.

### Configuration
- `dataverse_env.json` - Configuration for Dataverse authentication (secrets redacted).
- `log_file.py` - Logging setup.

### Input/Output
- `Input/` - Placeholder for lookup files (branch/vendor lists).
- `Results/` - Output files from classification and extraction.
- `Activity_Log_Files/`, `Exceptions/`, `Stats/` - Logs and statistics.

## Dependencies
- Azure services: Document Intelligence, OpenAI, Blob Storage, Dataverse
- Python libraries: `azure-ai-formrecognizer`, `openai`, `azure-storage-blob`, `pandas`, `requests`, `msal`

## Usage
Run `python main.py` after setting up environment variables and Azure credentials (see `.env.example`).

## Note
All secrets (API keys, connection strings) have been redacted and replaced with placeholders. Ensure you configure your own credentials before running.
