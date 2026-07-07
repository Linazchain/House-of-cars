#!/usr/bin/env bash
# Installer for coding-agent (cagent).
# Works on: local Linux/macOS/WSL, and GitHub Codespaces.
set -e

echo "== Coding Agent installer =="

# 1. Install Ollama if it's not already present.
if ! command -v ollama &> /dev/null; then
    echo "-> Ollama not found. Installing (free, local, open-source)..."
    if [[ "$OSTYPE" == "darwin"* ]]; then
        echo "   On macOS, install via: brew install ollama"
        echo "   or download from https://ollama.com/download"
        echo "   Then re-run this script."
        exit 1
    else
        curl -fsSL https://ollama.com/install.sh | sh
    fi
else
    echo "-> Ollama already installed."
fi

# 2. Start the Ollama server in the background if it's not running.
if ! curl -s http://localhost:11434/api/tags &> /dev/null; then
    echo "-> Starting Ollama server..."
    nohup ollama serve > /tmp/ollama.log 2>&1 &
    sleep 3
fi

# 3. Pull a solid free coding model (~4.7GB). Swap for a smaller/larger one as needed.
MODEL="${CODING_AGENT_MODEL:-qwen2.5-coder:7b}"
echo "-> Pulling model: $MODEL (this can take a few minutes the first time)"
ollama pull "$MODEL"

# 3b. Optionally pull the free embedding model for semantic code search.
echo "-> Pulling nomic-embed-text (small, ~274MB, powers semantic code search)"
ollama pull nomic-embed-text || echo "   (skipped — you can run this later: ollama pull nomic-embed-text)"

# 4. Install the CLI itself in editable mode.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "-> Installing cagent CLI..."
python3 -m pip install --user -e "$SCRIPT_DIR"

echo ""
echo "✅ Installed. Try:"
echo "   cd your-project/"
echo "   cagent init"
echo "   cagent run \"add a health-check endpoint\""
echo "   cagent chat"
echo ""
echo "If 'cagent' isn't found, add ~/.local/bin to your PATH:"
echo "   export PATH=\"\$HOME/.local/bin:\$PATH\""
