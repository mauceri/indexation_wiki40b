#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import os
import random
import re
import argparse

import dspy
from dspy.teleprompt import GEPA

# Configuration
EXAMPLES_PATH = "data/extraits_index_10_formatted.json"
OUTPUT_PROMPT_PATH = "gepa_prompt.txt"
DEFAULT_PROMPT_INIT_PATH = "prompt_init.txt"

K_MIN = 6
K_MAX = 10
SEED = 7

# Set up DSPy with DeepSeek
def setup_dspy():
    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        raise ValueError("DEEPSEEK_API_KEY environment variable not set")
    # Désactive caches DSPy (disque + mémoire)
    dspy.configure_cache(enable_disk_cache=False, enable_memory_cache=False)

    # Désactive aussi le cache au niveau du LM (recommandé)
    try:
        lm = dspy.LM(
            model="deepseek/deepseek-chat",
            api_key=api_key,
            api_base="https://api.deepseek.com",
            cache=False,
        )
    except TypeError:
        lm = dspy.LM(
            model="deepseek/deepseek-chat",
            api_key=api_key,
            base_url="https://api.deepseek.com",
            cache=False,
        )

    # Try alternate base URL if needed, mirroring notebook logic
    try:
        lm = dspy.LM(model="deepseek/deepseek-chat", api_key=api_key, api_base="https://api.deepseek.com")
    except TypeError:
        lm = dspy.LM(model="deepseek/deepseek-chat", api_key=api_key, base_url="https://api.deepseek.com")

    dspy.settings.configure(lm=lm)
    return lm


def load_prompt_init(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        txt = f.read().strip()
    if not txt:
        raise ValueError(f"Prompt init vide: {path}")
    return txt


# --- Helper Functions from Notebook ---

def _strip_json_fence(s):
    s = (s or "").strip()
    m = re.match(r"^```(?:json)?\s*(.*?)\s*```$", s, flags=re.DOTALL | re.IGNORECASE)
    return m.group(1).strip() if m else s


def _extract_first_json_list(s):
    s = _strip_json_fence(s)
    start = s.find("[")
    end = s.rfind("]")
    if start != -1 and end != -1 and end > start:
        return s[start:end + 1]
    return s


def parse_exprs(value):
    """
    Return a list of strings parsed from model output. Accepts raw list or JSON list.
    The goal is to extract the list of expressions from the JSON output.
    The notebook expected: [{"id":..., "expressions": [...]}]
    """
    try:
        if isinstance(value, list):
            out = value
        elif isinstance(value, str):
            txt = value.strip()
            txt = _strip_json_fence(txt)
            out = json.loads(txt)
        else:
            out = []
    except Exception:
        out = []

    cleaned = []
    seen = set()

    if isinstance(out, list):
        for item in out:
            if isinstance(item, dict):
                exprs = item.get("expressions", [])
                for e in exprs:
                    if isinstance(e, str):
                        s = e.strip()
                        if s and s not in seen:
                            cleaned.append(s)
                            seen.add(s)

    return cleaned


def expr_metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    chunk = gold.chunk
    gold_set = set(gold.expressions)

    pred_raw = getattr(pred, "expressions_json", "")
    pred_list = [p for p in parse_exprs(pred_raw) if p in chunk]  # strict substring check
    pred_set = set(pred_list)

    if not gold_set and not pred_set:
        return 1.0
    if not gold_set or not pred_set:
        return 0.0

    precision = len(pred_set & gold_set) / max(len(pred_set), 1)
    recall = len(pred_set & gold_set) / max(len(gold_set), 1)

    if precision + recall == 0:
        f1 = 0.0
    else:
        f1 = (2 * precision * recall) / (precision + recall)

    if len(pred_list) < K_MIN or len(pred_list) > K_MAX:
        f1 *= 0.7

    return f1


def load_examples(path):
    data = json.load(open(path, "r", encoding="utf-8"))
    rows = []
    for doc in data:
        for ch in doc.get("chunks", []):
            chunk_text = ch.get("chunk", "")
            # Handle variation in field key
            exprs = ch.get("expressions_caracteristiques") or ch.get("expressions_caractéristiques") or []
            rows.append({"chunk": chunk_text, "expressions": exprs})
    return rows


def make_signature(k_min, k_max, instructions: str):
    # Si votre prompt-init ne mentionne pas la quantité, ce rappel aide à garder la cohérence.
    # Si vous voulez un contrôle 100% par le fichier, supprimez ces deux lignes.
    if "QUANTIT" not in instructions.upper():
        instructions = instructions.rstrip() + f"\n\nQUANTITE: Fournir entre {k_min} et {k_max} expressions."

    class ExtractExpressions(dspy.Signature):
        chunk = dspy.InputField(desc="Text chunk to index")
        expressions_json = dspy.OutputField(desc="JSON list of characteristic expressions")

    ExtractExpressions.__doc__ = instructions
    ExtractExpressions.instructions = instructions
    return ExtractExpressions


class ExprExtractor(dspy.Module):
    def __init__(self, signature):
        super().__init__()
        self.predict = dspy.Predict(signature)

    def forward(self, chunk):
        return self.predict(chunk=chunk)


def get_signature_instructions(module):
    predictor = getattr(module, "predict", None)
    if predictor is not None and hasattr(predictor, "signature"):
        sig = predictor.signature
        return getattr(sig, "instructions", sig.__doc__)
    for name in dir(module):
        obj = getattr(module, name)
        if hasattr(obj, "signature"):
            sig = obj.signature
            return getattr(sig, "instructions", sig.__doc__)
    return None


def main():
    parser = argparse.ArgumentParser(description="GEPA: optimiser un prompt d’indexation à partir d’exemples.")
    parser.add_argument("--prompt-init", default=DEFAULT_PROMPT_INIT_PATH,
                        help="Fichier texte contenant le prompt initial à optimiser (défaut: prompt_init.txt)")
    parser.add_argument("--examples", default=EXAMPLES_PATH,
                        help=f"Fichier JSON d’exemples (défaut: {EXAMPLES_PATH})")
    parser.add_argument("--output", default=OUTPUT_PROMPT_PATH,
                        help=f"Fichier de sortie du prompt optimisé (défaut: {OUTPUT_PROMPT_PATH})")
    parser.add_argument("--metric-calls", type=int, default=50,
                        help="Budget d’appels métrique pour GEPA (défaut: 50)")
    parser.add_argument("--seed", type=int, default=SEED,
                        help=f"Graine aléatoire (défaut: {SEED})")
    args = parser.parse_args()

    random.seed(args.seed)
    lm = setup_dspy()

    try:
        prompt_init = load_prompt_init(args.prompt_init)
    except Exception as e:
        print(f"Error: cannot read prompt init file {args.prompt_init}: {e}")
        return

    print(f"Loading examples from {args.examples}...")
    try:
        raw_rows = load_examples(args.examples)
    except FileNotFoundError:
        print(f"Error: {args.examples} not found. Please ensure data is copied correctly.")
        return

    random.shuffle(raw_rows)
    split_idx = int(len(raw_rows) * 0.8)
    train_rows = raw_rows[:split_idx]
    test_rows = raw_rows[split_idx:]

    trainset = [dspy.Example(chunk=r["chunk"], expressions=r["expressions"]).with_inputs("chunk") for r in train_rows]
    testset = [dspy.Example(chunk=r["chunk"], expressions=r["expressions"]).with_inputs("chunk") for r in test_rows]

    print(f"Train size: {len(trainset)}, Test size: {len(testset)}")

    signature = make_signature(K_MIN, K_MAX, instructions=prompt_init)
    program = ExprExtractor(signature)

    print("Starting GEPA optimization (limited budget for quick setup).")
    teleprompter = GEPA(metric=expr_metric, max_metric_calls=args.metric_calls, reflection_lm=lm)

    try:
        optimized_program = teleprompter.compile(program, trainset=trainset, valset=testset)
    except Exception as e:
        print(f"Optimization failed: {e}")
        optimized_program = program

    print("Optimization complete.")

    instructions = get_signature_instructions(optimized_program)
    if instructions:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(instructions.strip() + "\n")
        print(f"Saved optimized prompt to {args.output}")
    else:
        print("Could not extract instructions from optimized program.")


if __name__ == "__main__":
    main()
