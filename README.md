# pdf-to-excel

Extract tables from PDFs via MinerU OCR and export to Excel.  
Supports **token pool** (多号轮询), **batch processing** (批量并行).

## Setup

```bash
uv sync
```

### 配置 Token

方式一：`config.json`

```json
{
    "tokens": ["tok1", "tok2", "tok3"],
    "delay": 1.5
}
```

方式二：环境变量

```bash
# 单个 token
export MINERU_TOKEN=your_token

# 多个 token（逗号或换行分隔）
export MINERU_TOKENS="tok1,tok2,tok3"
```

## Usage

```bash
# 单文件
uv run python main.py input.pdf -o output.xlsx

# 批量（glob）
uv run python main.py "*.pdf" -o ./output/

# 批量（目录）
uv run python main.py ./pdfs/ -o ./output/

# 批量（多个文件）
uv run python main.py a.pdf b.pdf c.pdf -o ./output/

# 自定义配置文件
uv run python main.py input.pdf --config my.json
```

## Options

| Flag | Description |
|------|-------------|
| `-o, --output` | Output path（单文件 → xlsx；批量 → 目录） |
| `--config` | 配置文件路径（默认 `config.json`） |
| `--no-ocr` | 禁用 OCR |
| `--pages` | 页码范围，如 `1-5,10` |
| `--delay` | 每 token 请求间隔秒数（默认 1.0） |

## Token Pool

- 多个 token 轮询分配（round-robin）
- 每个 token 用完冷却 `delay` 秒再复用，避免过快耗尽免费额度
- 批量模式下并行 worker 数 = `min(token数, 文件数)`

多个表格的 PDF 自动分多个 sheet 输出（`Table 1`, `Table 2`, ...）。

## Requirements

- Python 3.12
- 至少一个 MinerU API token
