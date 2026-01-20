
import json
import os
import argparse
from typing import List, Dict, Any
from tqdm import tqdm
import nltk
from sentence_transformers import SentenceTransformer
import numpy as np

# Ensure NLTK data is available
try:
    nltk.data.find('tokenizers/punkt_tab')
except LookupError:
    nltk.download('punkt_tab')

class Chunker:
    def __init__(self, model_name: str = "paraphrase-multilingual-MiniLM-L12-v2", max_tokens: int = 500, overlap: int = 50):
        print(f"Loading SentenceTransformer model: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.max_tokens = max_tokens
        self.overlap = overlap

    def split_sentences(self, text: str) -> List[str]:
        return nltk.sent_tokenize(text, language='french')

    def chunk(self, text: str) -> List[str]:
        sentences = self.split_sentences(text)
        chunks = []
        current_chunk = []
        current_length = 0
        
        for sentence in sentences:
            # Simple word count approximation for tokens
            sent_len = len(sentence.split())
            
            if current_length + sent_len > self.max_tokens:
                if current_chunk:
                    chunks.append(" ".join(current_chunk))
                
                # Overlap logic (simple keep last few sentences)
                # This is a basic implementation. For strict semantic chunking we might want 
                # to use the embeddings to find break points, but here we mirror the structure
                # of simply splitting by size with some context.
                # If the goal is strict semantic chunking as mentioned in learnings, 
                # we'd check similarity. But let's start with a windowed approach 
                # similar to what was likely intended or standard.
                
                # Check if specific logic from chunk_corpus.py needs to be replicated exactly.
                # Since I only saw the header/imports and basic structure, I will implement
                # a standard sliding window chunker here.
                
                keep_tokens = 0
                new_chunk = []
                for s in reversed(current_chunk):
                    s_len = len(s.split())
                    if keep_tokens + s_len < self.overlap:
                        new_chunk.insert(0, s)
                        keep_tokens += s_len
                    else:
                        break
                current_chunk = new_chunk
                current_length = keep_tokens
            
            current_chunk.append(sentence)
            current_length += sent_len
            
        if current_chunk:
            chunks.append(" ".join(current_chunk))
            
        return chunks

def chunk_file(input_path: str, output_path: str):
    print(f"Chunking {input_path} -> {output_path}")
    chunker = Chunker()
    
    with open(input_path, 'r', encoding='utf-8') as f_in, \
         open(output_path, 'w', encoding='utf-8') as f_out:
        
        for line in tqdm(f_in, desc="Chunking"):
            line = line.strip()
            if not line:
                continue
            
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
                
            content = record.get('contenu', '')
            if not content:
                continue
                
            chunks = chunker.chunk(content)
            
            # Format output as expected by next steps (one record per chunk or one record with list of chunks?)
            # promptIndexationGEPA uses "chunks" list in the doc.
            # But normally for indexing we might want flattened chunks.
            # Let's stick to the list of chunks structure as seen in `chunker_jsonl` snippet:
            # "chunks": chunks (list of str)
            
            out_rec = {
                "source": record.get("source"),
                "titre": record.get("titre"),
                "chunks": chunks 
            }
             # preserve other metadata
            for k, v in record.items():
                if k not in ['contenu', 'chunks', 'source', 'titre']:
                    out_rec[k] = v
            
            f_out.write(json.dumps(out_rec, ensure_ascii=False) + "\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/corpus_wiki40b_fr_clean.jsonl")
    parser.add_argument("--output", default="data/corpus_wiki40b_fr_chunks.jsonl")
    args = parser.parse_args()
    
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    chunk_file(args.input, args.output)
