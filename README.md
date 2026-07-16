# pdf-to-excel

从 PDF 中提取表格（通过 MinerU OCR），导出到 Excel。
支持 **多 token 轮询**、**批量并行处理**。

## 安装

```bash
uv tool install .
```

安装后直接使用 `pdf-to-excel` 命令。

## 快速开始

**第一次使用：** 执行一次 `--set-token`，之后就不需要再传了

```bash
# 保存 token（存到 ~/.config/pdf-to-excel/config.json）
pdf-to-excel --set-token your_mineru_token

# 之后直接使用
pdf-to-excel input.pdf -o output.xlsx
```

## Token 配置方式

优先级：`--set-token` / `-t` > `~/.config/pdf-to-excel/config.json` > 环境变量

### 方式一：`--set-token`（推荐，永久保存）

保存到 `~/.config/pdf-to-excel/config.json`，后续不用再传。可多次追加：

```bash
# 第一次
pdf-to-excel --set-token token1

# 追加更多 token
pdf-to-excel --set-token token2 --set-token token3

# 同时设置 delay
pdf-to-excel --set-token token1 --set-delay 2.0
```

生成的配置：

```json
{
    "tokens": ["token1", "token2", "token3"],
    "delay": 2.0
}
```

### 方式二：`-t` 临时覆盖（单次使用，不保存）

```bash
pdf-to-excel input.pdf -t token1 -t token2 -t token3
```

### 方式三：手动创建用户配置

```bash
mkdir -p ~/.config/pdf-to-excel
cat > ~/.config/pdf-to-excel/config.json << 'EOF'
{
    "tokens": ["tok1", "tok2"],
    "delay": 1.5
}
EOF
```

### 方式四：环境变量

```bash
export MINERU_TOKEN=your_token
```

## 用法

```bash
# 单文件
pdf-to-excel input.pdf -o output.xlsx

# 批量（glob 模式）
pdf-to-excel "*.pdf" -o ./output/

# 批量（目录）
pdf-to-excel ./pdfs/ -o ./output/

# 批量（多个文件）
pdf-to-excel a.pdf b.pdf c.pdf -o ./output/

# 关闭 OCR + 指定页码
pdf-to-excel input.pdf --no-ocr --pages 1-5,10
```

## 选项

| Flag | 说明 |
|------|------|
| `-o, --output` | 输出路径（单文件 → xlsx；批量 → 目录） |
| `--set-token TOKEN` | 保存 token 到用户配置，可重复使用以添加多个 |
| `--set-delay SECONDS` | 设置请求间隔（配合 `--set-token`） |
| `-t, --token` | 临时指定 token，可重复（覆盖所有配置） |
| `--config` | 配置文件路径 |
| `--no-ocr` | 禁用 OCR |
| `--pages` | 页码范围，如 `1-5,10` |
| `--delay` | 每 token 请求间隔秒数（默认 1.0） |

## Token Pool 多号轮询

- 多个 token 轮询分配（round-robin）
- 每个 token 用完冷却 `delay` 秒再复用，避免过快耗尽免费额度
- 批量模式下并行 worker 数 = `min(token 数, 文件数)`

多个表格的 PDF 自动分多个 sheet 输出（`Table 1`, `Table 2`, ...）。

## 要求

- Python 3.12+
- 至少一个 MinerU API token
