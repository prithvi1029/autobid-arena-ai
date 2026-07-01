# Auto-refactored by Agentic AI Code Refactoring Agent
import ast
from pathlib import Path

def test_python_files_parse_successfully():
    """Auto-generated docstring: test_python_files_parse_successfully performs project-specific logic."""
    repo = Path(__file__).resolve().parents[1]
    for p in repo.rglob('*.py'):
        if any(part in {'venv','.venv','.git','__pycache__'} for part in p.parts):
            continue
        ast.parse(p.read_text(encoding='utf-8', errors='ignore'))
