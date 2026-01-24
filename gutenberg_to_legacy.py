#!/usr/bin/env python3
import json
import sys
from pathlib import Path

def main(input_path: str, output_path: str):
    text = Path(input_path).read_text(encoding="utf-8").strip()

    obj = {
        "source": "legacy",
        "titre": None,
        "contenu": text,
        "meta": {
            "dataset": "legacy",
            "lang": "fr",
            "format": "legacy_messages"
        }
    }

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: gutenberg_to_legacy.py <input.txt> <output.jsonl>")
        sys.exit(1)

    main(sys.argv[1], sys.argv[2])
