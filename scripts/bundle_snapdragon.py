"""Create a minimal, code-only bundle; excludes historical data, local config and models."""
from pathlib import Path
import hashlib
import json
import zipfile
ROOT=Path(__file__).resolve().parents[1]

def main():
    base=ROOT/'platforms/qualcomm/snapdragon-x-elite'
    files=[p for p in base.rglob('*') if p.is_file() and p.suffix in ['.py','.ps1','.json','.md','.sh','.patch']
           and 'results' not in p.relative_to(base).parts and 'artifacts' not in p.parts
           and '.local.' not in p.name and '__pycache__' not in p.parts]
    files += [ROOT/'common/benchmarks/statistics.py', ROOT/'common/workloads/synthetic-decode.json', ROOT/'common/reporting/result.schema.json']
    out=ROOT/'artifacts/snapdragon-session1.zip';out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files:z.write(p,p.relative_to(ROOT))
        # Preserve repository layout for imports; user starts in bundle root.
        z.writestr('START-HERE.txt','Use platforms/qualcomm/snapdragon-x-elite/session1-checklist.md. Run commands from this bundle root.\n')
    print(out.relative_to(ROOT),out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())

if __name__=='__main__':main()
