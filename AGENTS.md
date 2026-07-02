# pdf-to-excel

Extracts HTML `<table>` tags from MinerU OCR markdown output and exports to Excel.

## Commands

| Action | Command |
|--------|---------|
| Single file | `uv run python main.py input.pdf` |
| Batch (glob) | `uv run python main.py "*.pdf"` |
| Batch (dir) | `uv run python main.py ./pdfs/` |
| Custom config | `uv run python main.py input.pdf --config my.json` |
| Sync deps | `uv sync` |

## Requirements

- Python 3.12 (`.python-version`)
- `MINERU_TOKEN` or `MINERU_TOKENS` env var, or `config.json`
- Dependencies: `mineru-open-sdk`, `pandas`, `openpyxl`, `lxml`

## Architecture

- `main.py` — single-file CLI app; entry point `main()`
- `MinerU.extract()` sends PDF → gets `result.markdown` with embedded HTML tables
- `extract_tables_from_markdown()` uses regex + `pd.read_html()` to extract `<table>` → `DataFrame`
- Each HTML table → one `pandas.DataFrame` → one Excel sheet
- Multi-table PDFs produce multiple sheets (`Table 1`, `Table 2`, ...)
- CLI script `pdf-to-excel` registered in `pyproject.toml` pointing at `main:main`
- Test fixtures in `test/pdf/`

## Token Pool

Multiple API tokens rotate automatically to avoid exhausting free tier:

| Source | Format |
|--------|--------|
| `config.json` | `{"tokens": ["tok1", "tok2"], "delay": 1.5}` |
| `MINERU_TOKENS` | comma/newline-separated string |
| `MINERU_TOKEN` | single token (fallback) |

`TokenPool.acquire()` provides round-robin distribution with per-token cooldown (`delay` seconds).

## Batch Processing

Pass multiple PDFs as positional args, glob patterns, or a directory. Thread pool worker count = `min(tokens, files)`. Each file gets its own `.xlsx` output.

```
uv run python main.py pdfs/*.pdf --delay 2 --no-ocr
uv run python main.py doc1.pdf doc2.pdf doc3.pdf -o ./output/
```

## CLI

```
uv run python main.py input.pdf -o output.xlsx [--no-ocr] [--pages 1-5,10] [--delay 1.5] [--config path/to/config.json]
```

## Notes

- No CI, lint, typecheck, or test framework configured.
- Use `uv` exclusively (no pip).
