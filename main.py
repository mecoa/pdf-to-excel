import argparse
import os
import re
import sys
from io import StringIO

import pandas as pd
from mineru import MinerU


def extract_tables_from_markdown(markdown: str) -> list[pd.DataFrame]:
    table_re = re.compile(r"<table[^>]*>.*?</table>", re.DOTALL | re.IGNORECASE)
    return [df for m in table_re.finditer(markdown) for df in pd.read_html(StringIO(m.group(0)))]


def extract_pdf(pdf_path: str, ocr: bool = True, pages: str | None = None) -> str:
    token = os.environ.get("MINERU_TOKEN")
    if not token:
        print("Error: MINERU_TOKEN environment variable is required", file=sys.stderr)
        sys.exit(1)

    with MinerU(token=token) as client:
        result = client.extract(pdf_path, ocr=ocr, pages=pages)

    if result.state != "done":
        print(f"Error: Extraction failed: {result.error}", file=sys.stderr)
        sys.exit(1)

    if result.markdown is None:
        print("Error: No markdown content in result", file=sys.stderr)
        sys.exit(1)

    return result.markdown


def save_tables_to_excel(tables: list[pd.DataFrame], output_path: str):
    if not tables:
        print("No tables found in document")
        sys.exit(1)

    if len(tables) == 1:
        tables[0].to_excel(output_path, index=False, engine="openpyxl")
        print(f"Saved 1 table to {output_path}")
    else:
        with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
            for i, df in enumerate(tables, start=1):
                df.to_excel(writer, sheet_name=f"Table {i}", index=False)
        print(f"Saved {len(tables)} tables to {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Extract tables from PDF via MinerU OCR and export to Excel"
    )
    parser.add_argument("input", help="Path to input PDF file")
    parser.add_argument("-o", "--output", help="Output Excel file path (default: <input>.xlsx)")
    parser.add_argument("--no-ocr", action="store_true", help="Disable OCR")
    parser.add_argument("--pages", help="Page range, e.g. '1-5,10'")
    args = parser.parse_args()

    output = args.output or args.input.rsplit(".", 1)[0] + ".xlsx"

    markdown = extract_pdf(args.input, ocr=not args.no_ocr, pages=args.pages)
    tables = extract_tables_from_markdown(markdown)
    save_tables_to_excel(tables, output)


if __name__ == "__main__":
    main()
