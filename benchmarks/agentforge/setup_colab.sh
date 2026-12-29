#!/usr/bin/env bash
set -euo pipefail

# Run only after selecting and connecting a Colab T4 GPU runtime.
if ! command -v nvidia-smi >/dev/null 2>&1; then
  echo "ERROR: nvidia-smi is unavailable. Connect a GPU runtime (T4) first." >&2
  exit 2
fi
nvidia-smi

AGENTFORGE_DIR="${AGENTFORGE_DIR:-/content/agentforge}"
EVAL_DIR="${EVAL_DIR:-/content/portfolio-evaluations}"

if [ ! -d "$AGENTFORGE_DIR/.git" ]; then
  git clone --depth 1 https://github.com/ShreyanshShakya/agentforge.git "$AGENTFORGE_DIR"
fi
if [ ! -d "$EVAL_DIR/.git" ]; then
  git clone --depth 1 https://github.com/ShreyanshShakya/Portfolio-evaluations.git "$EVAL_DIR"
fi

python -m pip install --upgrade pip
python -m pip install -r "$AGENTFORGE_DIR/requirements.txt"

if ! command -v ollama >/dev/null 2>&1; then
  curl -fsSL https://ollama.com/install.sh | sh
fi

if ! pgrep -x ollama >/dev/null 2>&1; then
  nohup ollama serve > /content/ollama.log 2>&1 &
fi

export OLLAMA_HOST="127.0.0.1:11434"
for attempt in $(seq 1 30); do
  if ollama list >/dev/null 2>&1; then
    break
  fi
  sleep 2
done

# AgentForge's repository defaults; pin exact tags in the run record.
ollama pull qwen2.5:3b
ollama pull qwen2.5-coder:7b
ollama list

echo "AgentForge evaluation environment is ready."
echo "Next: run benchmarks/agentforge/run_benchmark.py from the evaluation repository."
