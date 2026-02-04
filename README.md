# 🔍 Repo Visualizer

Generate architecture diagrams from your codebase using self-hosted LLMs. **No data leaves your network.**

## Setup

```bash
pip install requests
```

## Usage

```bash
# Set your LLM endpoint (OpenAI-compatible API)
export LLM_API_URL="https://your-llm.company.internal/v1/chat/completions"
export LLM_API_KEY="your-api-key"        # optional
export LLM_MODEL="codellama"              # or your model name

# Run
python visualize.py /path/to/repo

# Save to file
python visualize.py /path/to/repo -o diagram.md
```

## Example Output

```mermaid
flowchart TD
    subgraph API["API Layer"]
        REST[REST Controllers]
        GQL[GraphQL Resolvers]
    end
    
    subgraph Core["Business Logic"]
        SVC[Services]
        VAL[Validators]
    end
    
    subgraph Data["Data Layer"]
        REPO[Repositories]
        DB[(Database)]
    end
    
    REST --> SVC
    GQL --> SVC
    SVC --> VAL
    SVC --> REPO
    REPO --> DB
```

## With Ollama (Local)

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh
ollama pull codellama

# Use default localhost endpoint
export LLM_API_URL="http://localhost:11434/v1/chat/completions"
python visualize.py ./my-project
```

## Render Diagram

Paste output into:
- GitLab/GitHub README (native Mermaid support)
- [Mermaid Live Editor](https://mermaid.live)
- VS Code with Mermaid extension
