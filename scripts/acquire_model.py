"""Hash-verified explicit model acquisition. No downloads until --download is given."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser();p.add_argument('model');p.add_argument('--download',action='store_true');p.add_argument('--output',type=Path,default=Path('artifacts/models'));a=p.parse_args()
    entries=json.loads((ROOT/'platforms/qualcomm/snapdragon-x-elite/models.json').read_text())['models']
    m=next(x for x in entries if x['id']==a.model)
    if not m.get('files'):raise SystemExit('No pinned acquisition files for this candidate; inspect provenance documentation')
    for f in m['files']:
        dest=a.output/f['name'];print(f['url'],f['sha256'],f['size_bytes'])
        if not a.download:continue
        a.output.mkdir(parents=True,exist_ok=True)
        if dest.exists():
            with dest.open('rb') as stream:actual=hashlib.file_digest(stream,'sha256').hexdigest()
            if actual!=f['sha256']:raise SystemExit('Existing file hash mismatch: '+str(dest))
            continue
        temp=dest.with_suffix('.partial');h=hashlib.sha256()
        with urllib.request.urlopen(f['url'],timeout=60) as response,temp.open('wb') as out:
            while chunk:=response.read(1024*1024):out.write(chunk);h.update(chunk)
        if temp.stat().st_size!=f['size_bytes'] or h.hexdigest()!=f['sha256']:raise SystemExit('Downloaded artifact failed integrity validation')
        temp.replace(dest)

if __name__=='__main__':main()
