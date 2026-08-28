"""Dependency-free Phase 1 local contract checks; intentionally does not contact an API."""
from pathlib import Path
import subprocess, sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.runner import CONDITIONS, payload, tasks

def main():
    assert CONDITIONS['A'] == {'enable_thinking': False}
    assert CONDITIONS['B']['thinking_budget'] == 4096
    assert CONDITIONS['C']['thinking_budget'] == 16384
    task = next(t for t in tasks() if t['id'] == 'C1')
    assert payload(task,'A')['messages'] == payload(task,'B')['messages'] == payload(task,'C')['messages']
    result=subprocess.run([sys.executable,'-m','src.runner','--mock'],cwd=ROOT,capture_output=True,text=True,check=True)
    assert '"records": 6' in result.stdout and '"successes": 6' in result.stdout
    print('local contracts and six-record mock smoke: PASS')
if __name__ == '__main__': main()
