
import json
import os
import argparse
import time
import re
from tqdm import tqdm
from openai import OpenAI
from typing import List, Dict, Any

# Configuration
API_KEY = os.environ.get("DEEPSEEK_API_KEY")
MODEL = "deepseek-chat"
API_BASE = "https://api.deepseek.com"

def _extract_json(text: str) -> str:
    """
    Extracts the first JSON object or array from the text.
    Handles markdown code blocks.
    """
    text = text.strip()
    # Remove markdown code blocks if present
    match = re.search(r'```(?:json)?\s*(.*?)```', text, re.DOTALL | re.IGNORECASE)
    if match:
        text = match.group(1).strip()
    
    # Try to find the start and end of the JSON structure
    # We expect a list of objects usually, based on the prompt
    # But sometimes it might be a single object if prompt says so.
    # The GEPA prompt likely asks for a list `[{id:..., expressions:...}]`
    
    search_start = text.find('[')
    if search_start != -1:
        search_end = text.rfind(']')
        if search_end != -1 and search_end > search_start:
            return text[search_start:search_end+1]
            
    search_start_obj = text.find('{')
    if search_start_obj != -1:
         search_end_obj = text.rfind('}')
         if search_end_obj != -1 and search_end_obj > search_start_obj:
             return text[search_start_obj:search_end_obj+1]
             
    return text

def index_chunks(client, chunks_data: List[Dict], prompt_template: str):
    """
    Index a batch of chunks.
    chunks_data: List of dicts with 'id' (optional) and 'chunk' content.
    """
    # Prepare the user prompt content
    # For efficiency and matching the notebook logic, we might send one chunk at a time
    # or a batch. The prompt in `indexeur_DeepSeek.ipynb` seemed to handle a list of chunks
    # or at least the signature implies one chunk but the function `extract_expressions_for_chunks`
    # took a list. Let's look at `indexeur_DeepSeek.ipynb` snippet again.
    # It constructed a payload: `payload = [{"id": i, "chunk": c} for i, c in enumerate(chunks)]`
    # And sent it all at once to DeepSeek.
    # So we should do batch processing.
    
    payload = []
    for item in chunks_data:
        # User internal ID if available, else standard enumeration
        # We'll use the enumeration provided by the caller to map back results
        payload.append({"id": item['id'], "chunk": item['chunk']})
        
    user_content = (
        f"Consignes par chunk: {prompt_template}\n\n"
        f"Input Data:\n" + json.dumps(payload, ensure_ascii=False)
    )

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": "You are a helpful assistant that follows instructions strictly."}, # System prompt can be simple if instructions are in user prompt
                {"role": "user", "content": user_content},
            ],
            stream=False,
            temperature=0.2,
        )
        content = response.choices[0].message.content
        extracted_json_str = _extract_json(content)
        parsed = json.loads(extracted_json_str)
        return parsed
    except Exception as e:
        print(f"Error indexing batch: {e}")
        return []

def process_file(input_path, output_path, prompt_path, batch_size=5):
    if not API_KEY:
        print("Error: DEEPSEEK_API_KEY not found.")
        return

    client = OpenAI(api_key=API_KEY, base_url=API_BASE)
    
    try:
        with open(prompt_path, 'r', encoding='utf-8') as f:
            prompt_template = f.read().strip()
    except FileNotFoundError:
        print(f"Prompt file {prompt_path} not found.")
        return

    print(f"Indexing {input_path} -> {output_path} with batch size {batch_size}")
    
    # Read all lines first? Or stream? Streaming is better for large files.
    # But for batching we need to collect `batch_size` items.
    
    with open(input_path, 'r', encoding='utf-8') as f_in, \
         open(output_path, 'w', encoding='utf-8') as f_out:
         
        batch_buffer = [] # Holds the raw records
        chunk_buffer = [] # Holds the chunks to send [{id, chunk}]
        
        # We need to handle that one line in input has MULTIPLE chunks.
        # But the GEPA prompt expects chunks.
        # So we iterate through the file, extract chunks, flatten them into a work queue?
        # Or we process document by document?
        # If we want to maintain document structure in output, we should probably:
        # Read doc -> get chunks -> index chunks -> add expressions to doc -> write doc.
        
        for line_idx, line in tqdm(enumerate(f_in), desc="Indexing Docs"):
            line = line.strip()
            if not line:
                continue
            
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
                
            original_chunks = record.get('chunks', [])
            if not original_chunks:
                f_out.write(line + "\n") # No chunks, write as is
                continue
            
            # Prepare chunks for this document
            doc_chunks_payload = []
            for i, c in enumerate(original_chunks):
                doc_chunks_payload.append({'id': i, 'chunk': c})
            
            # Process in sub-batches if document has many chunks, or all at once?
            # 5-10 chunks max per prompt is a good rule of thumb for these LLMs.
            
            indexed_expressions = {} # Map id -> expressions list
            
            for i in range(0, len(doc_chunks_payload), batch_size):
                batch = doc_chunks_payload[i : i+batch_size]
                results = index_chunks(client, batch, prompt_template)
                
                # results should be list of {id, expressions}
                if isinstance(results, list):
                    for res in results:
                        if isinstance(res, dict):
                            cid = res.get('id')
                            exprs = res.get('expressions', [])
                            if cid is not None:
                                indexed_expressions[cid] = exprs
                                
                # Be nice to the API
                time.sleep(0.5) 
            
            # Reconstruct document with expressions
            # We can modify the 'chunks' field to be a list of objects {text:..., expressions:...}
            # OR add a parallel field 'expressions'.
            # Let's check `extraits_index_10_formatted.json` structure for consistency.
            # In `load_examples`: `doc.get("chunks")` -> `ch.get("chunk")` and `ch.get("expressions_...")`.
            # So `chunks` is a list of objects!
            # But my `chunk_data.py` outputted `chunks` as a list of strings!
            # I must fix `chunk_data.py` or `clean_data.py` OR `index_data.py` to match format.
            
            # If `chunk_data.py` outputted list of strings:
            new_chunks_structure = []
            for i, c_text in enumerate(original_chunks):
                exprs = indexed_expressions.get(i, [])
                new_chunks_structure.append({
                    "chunk": c_text,
                    "expressions_caracteristiques": exprs
                })
            
            record['chunks'] = new_chunks_structure
            
            f_out.write(json.dumps(record, ensure_ascii=False) + "\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/corpus_wiki40b_fr_chunks.jsonl")
    parser.add_argument("--output", default="data/corpus_wiki40b_fr_indexed.jsonl")
    parser.add_argument("--prompt", default="gepa_prompt.txt")
    parser.add_argument("--batch-size", type=int, default=5)
    args = parser.parse_args()
    
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    process_file(args.input, args.output, args.prompt, args.batch_size)
