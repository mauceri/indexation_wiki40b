import json
import ast
import argparse
from tqdm import tqdm
import os
import codecs

def clean_content(content_str):
    """
    Cleans the content string which is a string representation of bytes or double-escaped string.
    E.g. "b'\\n\\nTitle\\n\\nText...'" -> "Title\n\nText..."
         "\\xc3\\xa9" -> "é"
    """
    if not content_str:
        return ""
    
    try:
        # If it looks like a byte literal string representation
        if content_str.startswith("b'") or content_str.startswith('b"'):
            # safe evaluation of the literal
            byte_content = ast.literal_eval(content_str)
            if isinstance(byte_content, bytes):
                return byte_content.decode('utf-8', errors='replace')
    except Exception as e:
        pass

    # Try to fix double-escaped utf-8 characters (e.g. \xc3\xa9)
    if "\\x" in content_str:
        try:
            # unicode_escape decodes \xNN to the corresponding character (0-255)
            # This turns the string \xc3\xa9 into two characters: Ã (0xC3) and © (0xA9)
            # which is essentially Latin-1 decoding of the UTF-8 bytes.
            temp = codecs.decode(content_str, 'unicode_escape')
            
            # Now we encode back to latin-1 single bytes, then decode as utf-8
            return temp.encode('latin-1').decode('utf-8')
        except Exception:
            # If any step fails (e.g. not valid latin-1 or not valid utf-8 after), return original
            pass

    # Fallback: maybe it's just a normal string?
    return content_str

def process_file(input_path, output_path):
    print(f"Processing {input_path} -> {output_path}")
    
    with open(input_path, 'r', encoding='utf-8') as f_in, \
         open(output_path, 'w', encoding='utf-8') as f_out:
        
        # Count lines for tqdm (optional but nice)
        # un-commenting the following line might be slow for huge files
        # total_lines = sum(1 for _ in open(input_path, 'r', encoding='utf-8'))
        
        for line in tqdm(f_in, desc="Cleaning"):
            line = line.strip()
            if not line:
                continue
            
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                print(f"Skipping invalid JSON line: {line[:50]}...")
                continue
            
            raw_content = record.get('contenu', '')
            clean_text = clean_content(raw_content)
            
            # Update the record
            record['contenu'] = clean_text
            
            # Write to output
            f_out.write(json.dumps(record, ensure_ascii=False) + "\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean corpus_wiki40b_fr data")
    parser.add_argument("--input", default="data/corpus_wiki40b_fr.jsonl", help="Input JSONL file")
    parser.add_argument("--output", default="data/corpus_wiki40b_fr_clean.jsonl", help="Output JSONL file")
    
    args = parser.parse_args()
    
    # Ensure output directory exists (though it should already)
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    
    process_file(args.input, args.output)
