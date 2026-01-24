#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Union


def main(path: str) -> None:
    p = Path(path)
    if not p.exists():
        print(f"Fichier introuvable: {p}", file=sys.stderr)
        sys.exit(1)

    n_docs = 0
    n_chunks = 0
    n_chunks_non_empty = 0
    n_chunks_str = 0
    n_chunks_obj = 0
    n_bad_chunks = 0

    with p.open(encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue

            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue

            n_docs += 1
            chunks = rec.get("chunks", []) or []
            if not isinstance(chunks, list):
                n_bad_chunks += 1
                continue

            n_chunks += len(chunks)

            for ch in chunks:
                if isinstance(ch, str):
                    n_chunks_str += 1
                    # pas d'expressions associées dans ce format
                    continue
                if isinstance(ch, dict):
                    n_chunks_obj += 1
                    exprs = ch.get("expressions_caracteristiques") or ch.get("expressions_clefs")
                    if exprs:
                        n_chunks_non_empty += 1
                    continue
                n_bad_chunks += 1

    print(f"documents                   : {n_docs}")
    print(f"chunks total                : {n_chunks}")
    print(f"chunks format str           : {n_chunks_str}")
    print(f"chunks format objet         : {n_chunks_obj}")
    print(f"chunks non vides (expr.)    : {n_chunks_non_empty}")
    print(f"lignes/chunks inattendus    : {n_bad_chunks}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python count_chunks.py <fichier.jsonl>", file=sys.stderr)
        sys.exit(1)
    main(sys.argv[1])
