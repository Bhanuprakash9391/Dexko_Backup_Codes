# DexKo_Support_Experiments

This folder contains experimental scripts, tests, and utilities supporting the main AI pipeline. It includes prototype implementations, validation scripts, and auxiliary tools for Azure Blob Storage, document processing, and vendor lookup.

## Key Components

### Core Utilities
- `utils.py` / `utils_test.py` - Helper functions for Azure Blob Storage operations (upload, download, copy, delete) and file management.
- `test_code.py` - Test script for blob storage operations and file transfers between containers.
- `log_file.py` - Logging configuration.

### Document Processing Experiments
- `documentclassification.py` - Experimental document classification using Azure OpenAI GPT-4 Vision (similar to main pipeline).
- `doc_intelligence_entity_extraction.py` - Information extraction from invoices/statements using Azure Document Intelligence and GPT-4.
- `Statement_entity_extraction.py` - Specialized extraction for statement documents (vendor name, statement date).
- `gpt_doc_intelligence_entity_extraction.py` - GPT‑based extraction variant.
- `postprocessing.py` / `postprocessing_test.py` - Post‑processing of extracted entities.

### Vendor Lookup Experiments
- `vendorlookup.py` / `vendorlookup_old.py` / `vendorlookup_test.py` - Different approaches to vendor matching using Azure OpenAI.
- `branch_lookup.py` - Branch number mapping from addresses.

### Supporting Scripts
- `blobtest.py` - Azure Blob Storage connectivity tests.
- `main.py` / `main_test.py` - Entry points for experimental runs.
- `schedule.sh` - Scheduling script (Linux).

### Folders
- `Activity_Log_Files/` - Execution logs.
- `Exceptions/` - Error logs.
- `Results/` - Output files from experiments.
- `Stats/` - Performance statistics.

## Purpose
This directory is used for prototyping, testing, and validating new features before they are integrated into the main pipeline (`DexKoAI_Code`). It allows rapid iteration without affecting production code.

## Dependencies
Same as main pipeline: Azure services (Blob Storage, Document Intelligence, OpenAI) and Python libraries (`azure-storage-blob`, `openai`, `pandas`, etc.).

## Usage
Individual scripts can be run independently for testing. Refer to each script’s docstring for specific arguments.

## Note
All secrets have been redacted. Replace placeholders with your own credentials before execution.
