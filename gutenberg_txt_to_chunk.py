#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import json
import re
from pathlib import Path
from typing import List, Dict, Any

_MULTI_NL = re.compile(r"\n{3,}")
_MULTI_SP = re.compile(r"[ \t]{2,}")

def clean_text(s: str) -> str:
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    s = _MULTI_NL.sub("\n\n", s)
    s = _MULTI_SP.sub(" ", s)
    return s.strip()

def first_words_title(text: str, n_words: int = 20) -> str:
    words = re.findall(r"\S+", text)
    return " ".join(words[:n_words])

def split_into_chunks(text: str, max_chars: int, min_chars: int) -> List[str]:
    """
    Chunking simple par paragraphes, avec fusion/split pour respecter [min_chars, max_chars] grossièrement.
    """
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: List[str] = []
    cur: List[str] = []
    cur_len = 0

    def flush():
        nonlocal cur, cur_len
        if not cur:
            return
        chunk = "\n\n".join(cur).strip()
        if chunk:
            chunks.append(chunk)
        cur = []
        cur_len = 0

    for p in paras:
        # paragraphe trop gros -> découpe grossière en morceaux
        if len(p) > max_chars:
            flush()
            start = 0
            while start < len(p):
                part = p[start:start + max_chars].strip()
                if part:
                    chunks.append(part)
                start += max_chars
            continue

        # sinon on accumule
        if cur_len + len(p) + (2 if cur else 0) <= max_chars:
            cur.append(p)
            cur_len += len(p) + (2 if cur_len else 0)
        else:
            # si le chunk courant est trop petit, on force quand même la coupure
            flush()
            cur.append(p)
            cur_len = len(p)

        # si on a déjà un chunk raisonnable, on peut flusher sur un paragraphe
        if cur_len >= min_chars:
            flush()

    flush()
    return chunks

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="Fichier texte Gutenberg (.txt)")
    ap.add_argument("--output", required=True, help="Fichier JSONL de sortie (1 doc = 1 chunk)")
    ap.add_argument("--max_chars", type=int, default=1400, help="Taille max d'un chunk (approx)")
    ap.add_argument("--min_chars", type=int, default=600, help="Taille min d'un chunk (approx)")
    ap.add_argument("--dataset", default="gutenberg", help="meta.dataset")
    ap.add_argument("--lang", default="fr", help="meta.lang")
    args = ap.parse_args()

    raw = Path(args.input).read_text(encoding="utf-8", errors="replace")
    text = clean_text(raw)

    chunks = split_into_chunks(text, max_chars=args.max_chars, min_chars=args.min_chars)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    n = 0
    with out_path.open("w", encoding="utf-8") as f:
        for i, ch in enumerate(chunks, start=1):
            rec: Dict[str, Any] = {
                "source": "legacy",
                "titre": first_words_title(ch, 20),
                "chunks": [ch],  # IMPORTANT: un seul chunk par doc, sous forme de string
                "meta": {
                    "dataset": args.dataset,
                    "lang": args.lang,
                    "format": "legacy_1chunk_per_doc"
                }
            }
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1

    print(f"OK: {n} documents écrits (1 chunk/doc).")

if __name__ == "__main__":
    main()
