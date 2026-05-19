from __future__ import annotations

import argparse
import os
import time
from pathlib import Path
from typing import Optional

import requests

from typhoon_ocr_pdfs_to_txt import load_dotenv_simple, safe_mkdir


TYPHOON_CHAT_URL = "https://api.opentyphoon.ai/v1/chat/completions"
DEFAULT_MODEL = "typhoon-v2.5-30b-a3b-instruct"
DEFAULT_SYSTEM_PROMPT = """You are a professional translator for chemical, laboratory, safety, regulatory, and technical documents.
Translate the input from English into formal Thai.
Rules:
- Preserve all content. Do not summarize, simplify away, or omit details.
- Preserve technical meaning, units, concentrations, hazard statements, chemical names, CAS numbers, formulas, standards, and numeric values exactly.
- Preserve headings, numbering, table-like line order, bullets, spacing, and line breaks as much as possible.
- Preserve XML-like tags such as <page_number>1</page_number> exactly.
- Use formal Thai suitable for academic, laboratory, compliance, and safety documentation.
- When a technical term is standard in English, keep the English term in parentheses after the Thai term on first occurrence when helpful.
- If a term should remain in English for accuracy, keep it unchanged.
- Return only the translated text."""


def iter_txt_files(root: Path) -> list[Path]:
    return sorted([p for p in root.rglob("*.txt") if p.is_file()])


def output_path_for(txt_path: Path, root: Path, out_dir: Path) -> Path:
    rel = txt_path.relative_to(root)
    return out_dir / rel


def chunk_text(text: str, max_chars: int) -> list[str]:
    stripped = text.strip()
    if not stripped:
        return []
    if len(stripped) <= max_chars:
        return [stripped]

    paragraphs = stripped.split("\n\n")
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    def flush() -> None:
        nonlocal current, current_len
        if current:
            chunks.append("\n\n".join(current).strip())
            current = []
            current_len = 0

    for paragraph in paragraphs:
        para = paragraph.strip()
        if not para:
            continue

        if len(para) > max_chars:
            flush()
            lines = para.splitlines()
            line_buf: list[str] = []
            line_len = 0
            for line in lines:
                candidate_len = line_len + len(line) + (1 if line_buf else 0)
                if candidate_len <= max_chars:
                    line_buf.append(line)
                    line_len = candidate_len
                    continue
                if line_buf:
                    chunks.append("\n".join(line_buf).strip())
                    line_buf = []
                    line_len = 0
                if len(line) <= max_chars:
                    line_buf = [line]
                    line_len = len(line)
                    continue
                start = 0
                while start < len(line):
                    end = min(start + max_chars, len(line))
                    chunks.append(line[start:end].strip())
                    start = end
            if line_buf:
                chunks.append("\n".join(line_buf).strip())
            continue

        candidate_len = current_len + len(para) + (2 if current else 0)
        if candidate_len > max_chars:
            flush()
        current.append(para)
        current_len += len(para) + (2 if len(current) > 1 else 0)

    flush()
    return [chunk for chunk in chunks if chunk]


def translate_chunk(
    session: requests.Session,
    text: str,
    api_key: str,
    model: str,
    system_prompt: str,
    max_tokens: int,
    temperature: float,
    top_p: float,
    repetition_penalty: float,
    timeout_s: int,
    max_retries: int,
) -> str:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text},
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "top_p": top_p,
        "repetition_penalty": repetition_penalty,
    }

    last_error: Optional[str] = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = session.post(TYPHOON_CHAT_URL, headers=headers, json=payload, timeout=timeout_s)
            if resp.status_code == 200:
                result = resp.json()
                choices = result.get("choices") or []
                if not choices:
                    raise RuntimeError("No choices returned from Typhoon chat completions")
                content = choices[0].get("message", {}).get("content", "")
                if not isinstance(content, str) or not content.strip():
                    raise RuntimeError("Empty content returned from Typhoon chat completions")
                return content.strip()

            if resp.status_code in (429, 500, 502, 503, 504):
                retry_after = resp.headers.get("Retry-After")
                sleep_s = float(retry_after) if retry_after and retry_after.isdigit() else min(2**attempt, 30)
                last_error = f"HTTP {resp.status_code}: retry in {sleep_s}s"
                time.sleep(sleep_s)
                continue

            last_error = f"HTTP {resp.status_code}: {resp.text[:5000]}"
            break
        except requests.RequestException as e:
            last_error = f"Request error: {e}"
            time.sleep(min(2**attempt, 30))

    raise RuntimeError(last_error or "Typhoon translation failed")


def write_text(out_path: Path, text: str) -> None:
    safe_mkdir(out_path.parent)
    out_path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Translate English .txt files to formal Thai with Typhoon LLM.")
    parser.add_argument(
        "--root",
        default="translated_en",
        help="Root folder to scan for English .txt files (default: translated_en).",
    )
    parser.add_argument(
        "--out-dir",
        default="translated_th_formal",
        help="Output base directory for translated files (default: translated_th_formal).",
    )
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing translated files.")
    parser.add_argument("--dry-run", action="store_true", help="Only report what would happen; do not write files.")
    parser.add_argument("--api-key", default=None, help="Typhoon API key (or set env TYPHOON_API_KEY).")
    parser.add_argument("--debug-env", action="store_true", help="Print key-detection diagnostics.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Typhoon model ID (default: {DEFAULT_MODEL}).")
    parser.add_argument("--chunk-chars", type=int, default=12000, help="Approximate max characters per translation chunk.")
    parser.add_argument("--max-tokens", type=int, default=4096, help="Maximum generated tokens per chunk.")
    parser.add_argument("--temperature", type=float, default=0.1)
    parser.add_argument("--top-p", type=float, default=0.7)
    parser.add_argument("--repetition-penalty", type=float, default=1.05)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument(
        "--system-prompt",
        default=DEFAULT_SYSTEM_PROMPT,
        help="Custom system prompt for translation behavior.",
    )
    args = parser.parse_args()

    workspace_root = Path(".").resolve()
    load_dotenv_simple(workspace_root, debug=args.debug_env)

    root = Path(args.root).resolve() if Path(args.root).is_absolute() else (workspace_root / args.root).resolve()
    out_dir = (
        Path(args.out_dir).resolve()
        if Path(args.out_dir).is_absolute()
        else (workspace_root / args.out_dir).resolve()
    )

    txt_files = iter_txt_files(root)
    if not txt_files:
        print(f"No .txt files found under: {root}")
        return 0

    api_key = (
        args.api_key
        or os.environ.get("TYPHOON_API_KEY")
        or os.environ.get("api_key")
        or os.environ.get("API_KEY")
    )
    if not api_key and not args.dry_run:
        raise SystemExit(
            "Missing API key. Provide --api-key, set env TYPHOON_API_KEY, or add api_key=... in .env"
        )

    if args.debug_env:
        env_path = workspace_root / ".env"
        print(f"debug: workspace_root={workspace_root}")
        print(f"debug: .env exists={env_path.exists()}")
        print(f"debug: scan root={root}")
        print(f"debug: out_dir={out_dir}")
        for k in ("TYPHOON_API_KEY", "api_key", "API_KEY"):
            v = os.environ.get(k)
            print(f"debug: env[{k}] present={bool(v)} len={len(v) if v else 0}")
        print(f"debug: args.api_key present={bool(args.api_key)}")
        print(f"debug: selected api_key present={bool(api_key)} len={len(api_key) if api_key else 0}")

    stats = {"translated": 0, "skipped": 0, "errors": 0}
    session = requests.Session()

    for txt_path in txt_files:
        out_path = output_path_for(txt_path, root=root, out_dir=out_dir)
        if out_path.exists() and not args.overwrite:
            stats["skipped"] += 1
            print(f"SKIP  {txt_path} -> {out_path} (exists)")
            continue

        try:
            text = txt_path.read_text(encoding="utf-8")
            chunks = chunk_text(text, max_chars=args.chunk_chars)
            print(f"TRAN  {txt_path} -> {out_path} (chunks={len(chunks)})")
            if args.dry_run:
                continue

            translated_chunks: list[str] = []
            for index, chunk in enumerate(chunks, start=1):
                print(f"  chunk {index}/{len(chunks)}")
                translated = translate_chunk(
                    session=session,
                    text=chunk,
                    api_key=api_key,
                    model=args.model,
                    system_prompt=args.system_prompt,
                    max_tokens=args.max_tokens,
                    temperature=args.temperature,
                    top_p=args.top_p,
                    repetition_penalty=args.repetition_penalty,
                    timeout_s=args.timeout,
                    max_retries=args.retries,
                )
                translated_chunks.append(translated)

            write_text(out_path, "\n\n".join(translated_chunks).strip() + "\n")
            stats["translated"] += 1
        except Exception as e:
            stats["errors"] += 1
            print(f"ERROR {txt_path}: {e}")

    print(
        "Done. "
        + ", ".join(
            [
                f"translated={stats['translated']}",
                f"skipped={stats['skipped']}",
                f"errors={stats['errors']}",
            ]
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
