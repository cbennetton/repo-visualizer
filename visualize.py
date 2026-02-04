#!/usr/bin/env python3
"""
Repo Visualizer - Generate architecture diagrams from code using self-hosted LLMs
"""
import os
import sys
import json
import argparse
import requests
from pathlib import Path

# Config via environment variables
LLM_URL = os.getenv("LLM_API_URL", "http://localhost:11434/v1/chat/completions")
LLM_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "codellama")

IGNORE_DIRS = {'.git', 'node_modules', '__pycache__', 'venv', '.venv', 'dist', 'build', 
               'target', '.idea', '.vscode', 'coverage', '.pytest_cache', 'eggs', '*.egg-info'}
CODE_EXTENSIONS = {'.py', '.java', '.ts', '.tsx', '.js', '.jsx', '.cpp', '.c', '.h', 
                   '.hpp', '.go', '.rs', '.cs', '.kt', '.swift', '.rb', '.php'}

def collect_structure(repo_path: str, max_files: int = 150) -> tuple[list, dict]:
    """Collect file structure and key file contents."""
    files = []
    contents = {}
    repo = Path(repo_path)
    
    for path in sorted(repo.rglob('*')):
        if any(ignored in path.parts for ignored in IGNORE_DIRS):
            continue
        if path.is_file() and path.suffix in CODE_EXTENSIONS:
            rel_path = str(path.relative_to(repo))
            files.append(rel_path)
            
            # Read first 50 lines of important files
            if len(contents) < 20 and path.stat().st_size < 50000:
                try:
                    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                        lines = f.readlines()[:50]
                        contents[rel_path] = ''.join(lines)
                except:
                    pass
            
            if len(files) >= max_files:
                break
    
    return files[:max_files], contents

def build_prompt(files: list, contents: dict, repo_name: str) -> str:
    """Build the LLM prompt."""
    structure = '\n'.join(f"  {f}" for f in files)
    
    content_section = ""
    if contents:
        content_section = "\n\nKey file snippets:\n"
        for path, content in list(contents.items())[:10]:
            content_section += f"\n--- {path} ---\n{content[:500]}\n"
    
    return f"""Analyze this codebase and create a Mermaid flowchart diagram showing the architecture.

Repository: {repo_name}

File structure:
{structure}
{content_section}

Requirements:
- Output ONLY valid Mermaid code (flowchart TD or graph TD)
- Show main components/modules and their relationships
- Use descriptive node labels
- Keep it clean and readable (max 15-20 nodes)
- Start with ```mermaid and end with ```

Example format:
```mermaid
flowchart TD
    A[Component A] --> B[Component B]
    B --> C[Database]
```"""

def call_llm(prompt: str) -> str:
    """Call the LLM API."""
    headers = {"Content-Type": "application/json"}
    if LLM_KEY:
        headers["Authorization"] = f"Bearer {LLM_KEY}"
    
    payload = {
        "model": LLM_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
        "max_tokens": 2000
    }
    
    try:
        resp = requests.post(LLM_URL, headers=headers, json=payload, timeout=120)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    except requests.exceptions.ConnectionError:
        print(f"❌ Cannot connect to LLM at {LLM_URL}", file=sys.stderr)
        print("   Set LLM_API_URL environment variable", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"❌ LLM API error: {e}", file=sys.stderr)
        sys.exit(1)

def extract_mermaid(response: str) -> str:
    """Extract Mermaid code from LLM response."""
    if "```mermaid" in response:
        start = response.find("```mermaid") + 10
        end = response.find("```", start)
        return response[start:end].strip()
    elif "```" in response:
        start = response.find("```") + 3
        end = response.find("```", start)
        return response[start:end].strip()
    return response.strip()

def main():
    parser = argparse.ArgumentParser(description="Generate architecture diagrams from code")
    parser.add_argument("repo_path", nargs="?", default=".", help="Path to repository")
    parser.add_argument("-o", "--output", help="Output file (default: stdout)")
    parser.add_argument("--raw", action="store_true", help="Output raw LLM response")
    args = parser.parse_args()
    
    repo_path = Path(args.repo_path).resolve()
    if not repo_path.exists():
        print(f"❌ Path not found: {repo_path}", file=sys.stderr)
        sys.exit(1)
    
    repo_name = repo_path.name
    print(f"🔍 Analyzing {repo_name}...", file=sys.stderr)
    
    files, contents = collect_structure(str(repo_path))
    if not files:
        print("❌ No code files found", file=sys.stderr)
        sys.exit(1)
    
    print(f"📁 Found {len(files)} files", file=sys.stderr)
    
    prompt = build_prompt(files, contents, repo_name)
    print(f"🤖 Calling LLM ({LLM_MODEL})...", file=sys.stderr)
    
    response = call_llm(prompt)
    
    if args.raw:
        output = response
    else:
        output = extract_mermaid(response)
    
    if args.output:
        with open(args.output, 'w') as f:
            f.write(output)
        print(f"✅ Saved to {args.output}", file=sys.stderr)
    else:
        print(output)

if __name__ == "__main__":
    main()
