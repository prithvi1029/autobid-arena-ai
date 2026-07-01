import ast
from pathlib import Path

def test_python_files_parse_successfully():
    repo = Path(__file__).resolve().parents[1]
    for p in repo.rglob('*.py'):
        if any(part in {'venv','.venv','.git','__pycache__'} for part in p.parts):
            continue
        ast.parse(p.read_text(encoding='utf-8', errors='ignore'))
