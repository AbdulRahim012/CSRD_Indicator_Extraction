# CSRD Sustainability Indicator Extraction Pipeline

An AI-powered extraction engine that automatically extracts 20 specific CSRD/ESRS sustainability indicators from bank sustainability reports using GPT-3.5, PyMuPDF, pdfplumber, and semantic search.

## Features

- **Automated Extraction**: Extracts 20 sustainability indicators from PDF reports
- **Memory Efficient**: Processes indicators one at a time, only loading relevant pages
- **Table Extraction**: Uses pdfplumber for accurate table detection and extraction
- **Semantic Search**: Uses OpenAI embeddings for intelligent document retrieval
- **Multi-Report Support**: Processes multiple bank reports (AIB, BBVA, BPCE)
- **Structured Output**: Exports to CSV and SQLite with confidence scores and source citations

## Requirements

- Python 3.10 or higher
- OpenAI API key
- PDF reports in the project directory

## Installation

1. **Clone or download this repository**

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

   This will install:
   - `openai` - For GPT-3.5 API and embeddings
   - `pydantic` - For data validation
   - `PyMuPDF` (fitz) - For PDF text extraction
   - `pdfplumber` - For table extraction
   - `pandas` - For data manipulation
   - `python-dotenv` - For environment variables
   - `numpy` - For numerical operations

3. **Set up environment variables:**

   Create a `.env` file in the project root:
   ```bash
   touch .env
   ```

   Add your OpenAI API key:
   ```
   OPENAI_API_KEY=your_api_key_here
   ```

   Optionally, specify the model (defaults to `gpt-3.5-turbo-0125`):
   ```
   OPENAI_MODEL=gpt-3.5-turbo-0125
   ```

4. **Ensure PDF reports are in the project directory:**

   The following PDF files should be present:
   - `aib-group-plc-afr-report-2024.pdf` (AIB report)
   - `5_2_ENG_2024_Consolidated_Annual_Accounts_and_Management_Report.pdf` (BBVA report)
   - `bpce-urd-2024.pdf` (BPCE report)

## Usage

### Process All Reports

To extract indicators from all three reports:
```bash
python run.py
```

### Process a Single Report

To process only one report:
```bash
python run.py --report aib    # Process AIB only
python run.py --report bbva   # Process BBVA only
python run.py --report bpce   # Process BPCE only
```

## Output Structure

All results are saved in the `output/` directory:

```
output/
├── aib_indicators.csv      # AIB individual results (20 indicators)
├── bbva_indicators.csv     # BBVA individual results (20 indicators)
├── bpce_indicators.csv     # BPCE individual results (20 indicators)
├── all_indicators.csv      # Combined results (60 indicators total)
└── extractions.sqlite      # SQLite database with all extractions
```

### CSV Format

Each CSV file contains the following columns:
- `indicator_id` - Unique identifier for the indicator
- `company` - Company name (AIB, BBVA, or BPCE)
- `report_year` - Year of the report (2024)
- `value` - Extracted value (or "Not Disclosed" if not found)
- `unit` - Unit of measurement (tCO2e, %, FTE, etc.)
- `confidence` - Confidence score (0.0 to 1.0)
- `source_page` - Page number where value was found
- `source_section` - Section or table name
- `notes` - Additional notes about the extraction

## Extracted Indicators

The pipeline extracts 20 sustainability indicators across three categories:

### Environmental Indicators (ESRS E1)
1. Total Scope 1 GHG Emissions (tCO2e)
2. Total Scope 2 GHG Emissions (tCO2e)
3. Total Scope 3 GHG Emissions (tCO2e)
4. GHG Emissions Intensity (tCO2e per €M revenue)
5. Total Energy Consumption (MWh or GJ)
6. Renewable Energy Percentage (%)
7. Net Zero Target Year (year)
8. Green Financing Volume (€ millions)

### Social Indicators (ESRS S1)
9. Total Employees (FTE)
10. Female Employees (%)
11. Gender Pay Gap (%)
12. Training Hours per Employee (hours)
13. Employee Turnover Rate (%)
14. Work-Related Accidents (count)
15. Collective Bargaining Coverage (%)

### Governance Indicators (ESRS G1 & ESRS 2)
16. Board Female Representation (%)
17. Board Meetings (count/year)
18. Corruption Incidents (count)
19. Avg Payment Period to Suppliers (days)
20. Suppliers Screened for ESG (%)

## Project Structure

```
.
├── README.md                    # This file
├── requirements.txt             # Python dependencies
├── run.py                       # Main execution script
├── .env                         # Environment variables (create this)
├── src/                         # Source code modules
│   ├── chunker.py              # PDF page extraction and table processing
│   ├── embeddings.py           # Semantic search with OpenAI embeddings
│   ├── extract.py              # Core extraction logic
│   ├── indicators.py           # Indicator definitions
│   ├── models.py               # Pydantic data models
│   ├── parser.py               # PDF parsing utilities
│   ├── prompts.py              # LLM prompts and guidance
│   ├── selector.py             # Page selection logic
│   └── verification.py        # Value verification and confidence scoring
├── output/                      # Output directory (created automatically)
│   ├── aib_indicators.csv
│   ├── bbva_indicators.csv
│   ├── bpce_indicators.csv
│   ├── all_indicators.csv
│   └── extractions.sqlite
└── [PDF files]                  # Bank sustainability reports
```

## How It Works

1. **Page Discovery**: For each indicator, the system scans the PDF to find pages containing relevant keywords
2. **Content Extraction**: Extracts text and tables from candidate pages using PyMuPDF and pdfplumber
3. **Semantic Search**: Builds embeddings for extracted content and uses semantic search to find the most relevant sections
4. **LLM Extraction**: Uses GPT-3.5 to extract structured data from the retrieved content
5. **Verification**: Validates extracted values against source text and computes confidence scores
6. **Output**: Saves results to CSV and SQLite with full metadata

## Troubleshooting

### API Key Issues
- Ensure `.env` file exists and contains `OPENAI_API_KEY`
- Verify the API key is valid and has sufficient credits

### PDF Not Found
- Ensure PDF files are in the project root directory
- Check that filenames match exactly (case-sensitive)

### Memory Issues
- The pipeline is designed to be memory-efficient, processing one indicator at a time
- If issues persist, try processing reports individually using `--report` flag

### Low Accuracy
- Check that PDFs are properly formatted and readable
- Review `output/*.csv` files to see confidence scores and notes
- Some indicators may genuinely not be disclosed in the reports

## Notes

- Processing time: ~10-15 minutes per report (depends on API response times)
- API costs: Uses GPT-3.5-turbo and OpenAI embeddings (check OpenAI pricing)
- The pipeline processes indicators sequentially to minimize memory usage
- Results include confidence scores to help identify uncertain extractions

## License

This project is for internal use only.

