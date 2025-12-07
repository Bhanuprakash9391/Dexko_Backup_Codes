# DexKoAI_IE_07_01_25

This folder appears to be a snapshot or version of the AI pipeline from January 7, 2025. It contains similar components to `DexKoAI_Code` and `DexKo_Support_Experiments`, possibly representing a specific deployment or experimental branch.

## Contents

### Scripts
- `main.py` - Pipeline entry point (similar to main pipeline).
- `documentclassification.py` - Document classification module.
- `doc_intelligence_entity_extraction.py` - Information extraction for invoices/statements.
- `gpt_doc_intelligence_entity_extraction.py` - GPT‑based extraction variant.
- `Statement_entity_extraction.py` - Statement‑specific extraction.
- `branch_lookup.py` - Branch mapping.
- `vendorlookup.py` / `vendorlookup_old.py` - Vendor matching.
- `utils.py` - Blob storage utilities.
- `log_file.py` - Logging.
- `postprocessing.py` - Post‑processing.
- `blobtest.py`, `test_code.py`, `test_file.py` - Test scripts.

### Folders
- `Activity_Log_Files/` - Logs.
- `Exceptions/` - Error logs.
- `Results/` - Outputs.
- `Stats/` - Statistics.

## Purpose
Likely used for:
- A frozen version of the pipeline for reproducibility.
- Testing specific changes isolated from the main codebase.
- A backup of the state as of January 7, 2025.

## Relationship to Other Folders
The code here closely mirrors `DexKoAI_Code` and `DexKo_Support_Experiments`. It may contain earlier implementations or variations that were later merged or deprecated.

## Usage
If you need to run this specific version, follow the same setup as the main pipeline (configure Azure credentials, etc.). Note that secrets have been redacted.

## Note
All secrets (API keys, connection strings) have been replaced with placeholders. Update with valid credentials before use.
