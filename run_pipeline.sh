#!/bin/bash
set -e

# Configuration
VENV_PYTHON="/home/cmauceri/mnt_sanroque/secretarius_venv/bin/python"
DATA_DIR="data"

echo "=== Starting Indexation Pipeline ==="

# 1. Clean Data
echo "[1/4] Cleaning data..."
$VENV_PYTHON clean_data.py

# 2. Chunk Data
echo "[2/4] Chunking data..."
$VENV_PYTHON chunk_data.py

# 3. Generate GEPA Prompt
echo "[3/4] Generating GEPA prompt..."
if [ -f "gepa_prompt.txt" ]; then
    echo "gepa_prompt.txt already exists. Skipping generation to save time/cost. Delete file to force regeneration."
else
    $VENV_PYTHON generate_gepa_prompt.py
fi

# 4. Index Data
echo "[4/4] Indexing data..."
if [ -z "$DEEPSEEK_API_KEY" ]; then
    echo "Error: DEEPSEEK_API_KEY is not set."
    exit 1
fi
$VENV_PYTHON index_data.py

echo "=== Pipeline Complete ==="
echo "Output available at $DATA_DIR/corpus_wiki40b_fr_indexed.jsonl"
