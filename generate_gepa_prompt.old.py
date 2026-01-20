
import json
import os
import random
import re
import dspy
from dspy.teleprompt import GEPA

# Configuration
EXAMPLES_PATH = "data/extraits_index_10_formatted.json"
OUTPUT_PROMPT_PATH = "gepa_prompt.txt"
K_MIN = 6
K_MAX = 10
SEED = 7

# Set up DSPy with DeepSeek
def setup_dspy():
    api_key = os.environ.get("DEEPSEEK_API_KEY")
    if not api_key:
        raise ValueError("DEEPSEEK_API_KEY environment variable not set")
    
    # Try alternate base URL if needed, mirroring notebook logic
    try:
        lm = dspy.LM(model="deepseek/deepseek-chat", api_key=api_key, api_base="https://api.deepseek.com")
    except TypeError:
        lm = dspy.LM(model="deepseek/deepseek-chat", api_key=api_key, base_url="https://api.deepseek.com")
        
    dspy.settings.configure(lm=lm)
    return lm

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
    # Fallback: maybe it's a dict with a list inside? The prompt asks for a list of objects.
    # But let's stick to the notebook logic mostly.
    # Notebook regex logic seemed specific to finding the list.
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
            # Try to find JSON structure
            txt = _strip_json_fence(txt)
            out = json.loads(txt)
        else:
            out = []
    except Exception:
        out = []

    # Flatten/Cleanup: we want the list of expressions from the object(s)
    cleaned = []
    seen = set()
    
    # 'out' should be a list of dicts like [{'id':..., 'expressions': [...]}]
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
    
    # Accessed via field name in DSPy prediction
    pred_raw = getattr(pred, "expressions_json", "")
    pred_list = [p for p in parse_exprs(pred_raw) if p in chunk] # strict substring check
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

def make_signature(k_min, k_max):
    instructions = (
    "ROLE: Indexeur professionnel.\n"
    "TACHE: À partir du chunk fourni, extraire des expressions caractéristiques strictement présentes dans le chunk.\n"
    f"QUANTITE: Fournir entre {k_min} et {k_max} expressions.\n"
    "CONTRAINTE TEXTE: Chaque expression doit être une sous-chaîne exacte du chunk (copie exacte).\n"
    "CONTRAINTE GRAMMAIRE: Interdiction d'expressions verbales (aucun verbe conjugué). "
    "Privilégier: entités nommées, syntagmes nominaux complets, termes techniques.\n"
    "Les syntagmes nominaux ne peuvent débuter par un article : 'soldats fr l'An II' et non pas les soldats de l'an II'" 
    "\n"
    "INTERDICTIONS (PROMPT):\n"
    "- Ne jamais inclure d'exemple de sortie sous forme JSON.\n"
    "- Ne jamais inclure de crochets [ ] ou d'objet JSON dans les instructions ou exemples.\n"
    "- Les exemples, si mentionnés, doivent être décrits uniquement en langage naturel.\n"
    "\n"
    "CONTRAT DE SORTIE QUI NE DOIT ÊTRE MODIFIÉ EN AUCUN ET APPARAÎTRE À L'IDENTIQUE DANS LES PROMPTS INTERMÉDIARES:"
    " -La réponse doit être EXACTEMENT un seul JSON, qui est une liste d’objets {id:int, expressions:list[str]} (un objet par chunk)."
    )
    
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
    # Helper to extract the optimized instructions
    predictor = getattr(module, "predict", None)
    if predictor is not None and hasattr(predictor, "signature"):
        sig = predictor.signature
        return getattr(sig, "instructions", sig.__doc__)
    # Fallback search
    for name in dir(module):
        obj = getattr(module, name)
        if hasattr(obj, "signature"):
             sig = obj.signature
             return getattr(sig, "instructions", sig.__doc__)
    return None

def main():
    random.seed(SEED)
    lm = setup_dspy()
    
    print(f"Loading examples from {EXAMPLES_PATH}...")
    try:
        raw_rows = load_examples(EXAMPLES_PATH)
    except FileNotFoundError:
        print(f"Error: {EXAMPLES_PATH} not found. Please ensure data is copied correctly.")
        return

    random.shuffle(raw_rows)
    split_idx = int(len(raw_rows) * 0.8)
    train_rows = raw_rows[:split_idx]
    test_rows = raw_rows[split_idx:]
    
    trainset = [dspy.Example(chunk=r["chunk"], expressions=r["expressions"]).with_inputs("chunk") for r in train_rows]
    testset = [dspy.Example(chunk=r["chunk"], expressions=r["expressions"]).with_inputs("chunk") for r in test_rows]
    
    print(f"Train size: {len(trainset)}, Test size: {len(testset)}")
    
    signature = make_signature(K_MIN, K_MAX)
    program = ExprExtractor(signature)
    
    # Optimization
    print("Starting GEPA optimization (limited budget for quick setup)...")
    # Reduced budget compared to notebook to ensure it finishes reasonably quickly
    metric_calls = 50 
    
    teleprompter = GEPA(metric=expr_metric, max_metric_calls=metric_calls, reflection_lm=lm)
    
    # Wrap in try-except in case of compilation issues
    try:
        optimized_program = teleprompter.compile(program, trainset=trainset, valset=testset)
    except Exception as e:
        print(f"Optimization failed: {e}")
        # Fallback to saving original prompt
        optimized_program = program
    
    print("Optimization complete.")
    
    instructions = get_signature_instructions(optimized_program)
    if instructions:
        with open(OUTPUT_PROMPT_PATH, "w", encoding="utf-8") as f:
            f.write(instructions.strip() + "\n")
        print(f"Saved optimized prompt to {OUTPUT_PROMPT_PATH}")
    else:
        print("Could not extract instructions from optimized program.")

if __name__ == "__main__":
    main()
