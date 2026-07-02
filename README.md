# pdf-to-excel

Extract tables from PDFs via MinerU OCR and export to Excel.

## Usage

```bash
# Set your MinerU API token
export MINERU_TOKEN=your_token_here

# Run directly
uv run python main.py input.pdf -o output.xlsx

# Run via installed CLI
uv run pdf-to-excel input.pdf -o output.xlsx

# With options
uv run python main.py input.pdf --no-ocr --pages 1-5,10
```

## Options

| Flag | Description |
|------|-------------|
| `-o, --output` | Output Excel path (default: `<input>.xlsx`) |
| `--no-ocr` | Disable OCR |
| `--pages` | Page range, e.g. `1-5,10` |

When the PDF contains multiple tables, each table is written to a separate sheet.

## Requirements

- Python 3.12
- `MINERU_TOKEN` environment variable
