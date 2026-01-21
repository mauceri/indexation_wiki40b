
import json
import random
import argparse
import os

def extract_random_subcorpus(input_file, output_file, num_lines):
    """
    Extracts a random selection of lines from a JSONL file.
    
    Args:
        input_file (str): Path to the input JSONL file.
        output_file (str): Path to the output JSONL file.
        num_lines (int): Number of lines to extract.
    """
    print(f"Reading from {input_file}...")
    
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        total_lines = len(lines)
        print(f"Total lines in corpus: {total_lines}")
        
        if num_lines > total_lines:
            print(f"Warning: Requested {num_lines} lines, but file only has {total_lines}. Extracting all lines.")
            selected_lines = lines
        else:
            print(f"Selecting {num_lines} random lines...")
            selected_lines = random.sample(lines, num_lines)
            
        print(f"Writing to {output_file}...")
        with open(output_file, 'w', encoding='utf-8') as f:
            f.writelines(selected_lines)
            
        print("Done.")
        
    except FileNotFoundError:
        print(f"Error: File {input_file} not found.")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract a random sub-corpus from a JSONL file.")
    parser.add_argument("--input", default="data/corpus_wiki40b_fr_clean.jsonl", help="Input JSONL file path")
    parser.add_argument("--output", default="data/corpus_wiki40b_fr_clean_.jsonl", help="Output JSONL file path (default: data/subcorpus_<N>.jsonl)")
    parser.add_argument("num_lines", type=int, help="Number of lines to extract")
    
    args = parser.parse_args()
    
    input_path = args.input
    n = args.num_lines
    
    if args.output:
        output_path = args.output
    else:
        # Default output name based on number of lines
        output_path = f"data/subcorpus_{n}.jsonl"
        
    extract_random_subcorpus(input_path, output_path, n)
