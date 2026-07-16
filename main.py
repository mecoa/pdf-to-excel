import argparse
import glob
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from io import StringIO
from pathlib import Path
from threading import Lock

import pandas as pd
from mineru import MinerU


@dataclass
class TokenPool:
    tokens: list[str]
    delay: float = 1.0
    _index: int = 0
    _lock: Lock = field(default_factory=Lock)
    _last_used: dict[str, float] = field(default_factory=dict)

    def acquire(self) -> str:
        with self._lock:
            now = time.time()
            for _ in range(len(self.tokens)):
                token = self.tokens[self._index % len(self.tokens)]
                if now - self._last_used.get(token, -self.delay) >= self.delay:
                    self._last_used[token] = now
                    self._index += 1
                    return token
                self._index += 1
            remaining = min(
                self._last_used[t] + self.delay - now for t in self.tokens
            )
        if remaining > 0:
            time.sleep(remaining)
        return self.acquire()


USER_CONFIG_DIR = Path.home() / ".config" / "pdf-to-excel"
USER_CONFIG_PATH = USER_CONFIG_DIR / "config.json"


def load_config(path: str | None) -> dict:
    if path:
        with open(path) as f:
            return json.load(f)
    # Project-local config.json (add to .gitignore!)
    cfg = Path("config.json")
    if cfg.exists():
        return json.loads(cfg.read_text())
    # User-level config (~/.config/pdf-to-excel/config.json)
    if USER_CONFIG_PATH.exists():
        return json.loads(USER_CONFIG_PATH.read_text())
    # Environment variables (fallback)
    raw = os.environ.get("MINERU_TOKENS") or os.environ.get("MINERU_TOKEN", "")
    tokens = [t.strip() for t in raw.replace(",", "\n").split("\n") if t.strip()]
    return {"tokens": tokens, "delay": 1.0}


def build_token_pool(config: dict) -> TokenPool:
    tokens = config.get("tokens", [])
    if not tokens:
        print(f"Error: No tokens configured.", file=sys.stderr)
        print(f"  Run:  pdf-to-excel --set-token YOUR_TOKEN", file=sys.stderr)
        print(f"  Or:   set MINERU_TOKEN env var", file=sys.stderr)
        print(f"  Or:   create ~/.config/pdf-to-excel/config.json", file=sys.stderr)
        sys.exit(1)
    return TokenPool(tokens=tokens, delay=config.get("delay", 1.0))


def extract_tables_from_markdown(markdown: str) -> list[pd.DataFrame]:
    table_re = re.compile(r"<table[^>]*>.*?</table>", re.DOTALL | re.IGNORECASE)
    return [df for m in table_re.finditer(markdown) for df in pd.read_html(StringIO(m.group(0)))]


def extract_pdf(pdf_path: str, token: str, ocr: bool = True, pages: str | None = None) -> str:
    with MinerU(token=token) as client:
        result = client.extract(pdf_path, ocr=ocr, pages=pages)
    if result.state != "done":
        raise RuntimeError(f"Extraction failed: {result.error}")
    if result.markdown is None:
        raise RuntimeError("No markdown content in result")
    return result.markdown


def process_single(pdf_path: str, token_pool: TokenPool, ocr: bool, pages: str | None) -> tuple[str, list[pd.DataFrame]]:
    token = token_pool.acquire()
    print(f"Processing {pdf_path} (token: ...{token[-4:]})")
    t0 = time.time()
    markdown = extract_pdf(pdf_path, token, ocr=ocr, pages=pages)
    tables = extract_tables_from_markdown(markdown)
    print(f"  done in {time.time() - t0:.1f}s, {len(tables)} table(s)")
    return pdf_path, tables


def save_tables(tables: list[pd.DataFrame], output_path: str):
    if not tables:
        print(f"No tables found, skipping {output_path}")
        return
    if len(tables) == 1:
        tables[0].to_excel(output_path, index=False, engine="openpyxl")
        print(f"  -> {output_path} (1 table)")
    else:
        with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
            for i, df in enumerate(tables, start=1):
                df.to_excel(writer, sheet_name=f"Table {i}", index=False)
        print(f"  -> {output_path} ({len(tables)} tables)")


def collect_inputs(args: list[str]) -> list[str]:
    files = []
    for arg in args:
        if os.path.isdir(arg):
            files.extend(sorted(glob.glob(os.path.join(arg, "*.pdf"))))
        else:
            expanded = glob.glob(arg)
            files.extend(sorted(expanded if expanded else [arg]))
    return files


def main():
    parser = argparse.ArgumentParser(description="Extract tables from PDF via MinerU OCR")
    parser.add_argument("input", nargs="*", help="PDF file(s), glob pattern, or directory")
    parser.add_argument("-o", "--output", help="Output path (single PDF: xlsx path; batch: output directory)")
    parser.add_argument("--config", help="Path to config JSON file")
    parser.add_argument("--no-ocr", action="store_true", help="Disable OCR")
    parser.add_argument("--pages", help="Page range, e.g. '1-5,10'")
    parser.add_argument(
        "--delay", type=float,
        help="Seconds between requests per token (default: 1.0)",
    )
    parser.add_argument(
        "-t", "--token", action="append", dest="cli_tokens",
        help="MinerU API token (repeatable, overrides all config sources)",
    )
    parser.add_argument(
        "--set-token", action="append", dest="set_tokens",
        help="保存 token 到用户配置 (~/.config/pdf-to-excel/config.json)，"
             "可重复使用以添加多个 token",
    )
    parser.add_argument(
        "--set-delay", type=float, dest="set_delay",
        help="设置请求间隔秒数（配合 --set-token 使用）",
    )
    args = parser.parse_args()

    # --set-token 模式：保存/追加 token 到用户配置后退出
    if args.set_tokens:
        USER_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        cfg = {"tokens": [], "delay": 1.0}
        if USER_CONFIG_PATH.exists():
            cfg = json.loads(USER_CONFIG_PATH.read_text())
        # 去重追加新 token
        existing = set(cfg["tokens"])
        for t in args.set_tokens:
            if t not in existing:
                cfg["tokens"].append(t)
                existing.add(t)
        if args.set_delay is not None:
            cfg["delay"] = args.set_delay
        USER_CONFIG_PATH.write_text(json.dumps(cfg, indent=4, ensure_ascii=False))
        print(f"已保存到 {USER_CONFIG_PATH}")
        print(f"  tokens: {cfg['tokens']}")
        print(f"  delay:  {cfg['delay']}")
        return

    if args.cli_tokens:
        config = {"tokens": args.cli_tokens, "delay": args.delay or 1.0}
    else:
        config = load_config(args.config)
        if args.delay is not None:
            config["delay"] = args.delay

    pool = build_token_pool(config)
    inputs = collect_inputs(args.input)

    if not inputs:
        print("Error: No PDF files found", file=sys.stderr)
        sys.exit(1)

    max_workers = min(len(pool.tokens), len(inputs))

    if len(inputs) == 1:
        pdf_path = inputs[0]
        _, tables = process_single(pdf_path, pool, ocr=not args.no_ocr, pages=args.pages)
        output = args.output or pdf_path.rsplit(".", 1)[0] + ".xlsx"
        save_tables(tables, output)
    else:
        out_dir = args.output or "."
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(process_single, pdf, pool, not args.no_ocr, args.pages): pdf
                for pdf in inputs
            }
            for future in as_completed(futures):
                try:
                    pdf_path, tables = future.result()
                    base = os.path.splitext(os.path.basename(pdf_path))[0]
                    save_tables(tables, os.path.join(out_dir, f"{base}.xlsx"))
                except Exception as e:
                    print(f"Error processing {futures[future]}: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
