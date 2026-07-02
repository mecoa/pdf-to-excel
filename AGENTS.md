# pdf-to-excel

Extracts HTML `<table>` tags from MinerU OCR markdown output and exports to Excel.

## Commands

| Action | Command |
|--------|---------|
| Run a single file | `uv run python main.py <file.pdf>` |
| Run installed CLI | `uv run pdf-to-excel <file.pdf>` |
| Sync dependencies | `uv sync` |

## Requirements

- Python 3.12 (`.python-version`)
- `MINERU_TOKEN` env var must be set at runtime
- Dependencies: `mineru-open-sdk`, `pandas`, `openpyxl`, `lxml`

## Architecture

- `main.py` — single-file CLI app; entry point `main()`
- Uses `MinerU.extract()` → reads `result.markdown` (markdown with embedded HTML tables)
- Custom `TableParser` (stdlib `html.parser`) extracts `<table>` tags from markdown
- Each HTML table → one `pandas.DataFrame` → one Excel sheet
- Multi-table PDFs produce multiple sheets (`Table 1`, `Table 2`, ...)
- CLI script `pdf-to-excel` registered in `pyproject.toml` pointing at `main:main`

## CLI

```
uv run python main.py input.pdf -o output.xlsx [--no-ocr] [--pages 1-5,10]
```

## Notes

- No CI, lint, typecheck, or test framework configured.
- No git history (uncommitted repo).
- Use `uv` exclusively (no pip).
