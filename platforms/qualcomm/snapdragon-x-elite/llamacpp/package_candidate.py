"""Package only the patched ARM64 bench and hash-matched signed release libraries."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import zipfile


def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--output',type=Path,default=Path('artifacts/snapdragon-capacity-runtime.zip'))
    a=p.parse_args()
    metadata=json.loads((Path(__file__).parents[1]/'setup/experiment1-preparation.json').read_text())
    files=[]
    for row in metadata['llamacpp_runtime_files']:
        file=a.candidate/'bin'/row['name']
        if digest(file)!=row['sha256']:p.error('Release library changed: '+row['name'])
        files.append(file)
    exe=a.candidate/'bin/llama-bench.exe';data=exe.read_bytes()
    offset=struct.unpack_from('<I',data,0x3c)[0]
    if data[:2]!=b'MZ' or data[offset:offset+4]!=b'PE\0\0' or struct.unpack_from('<H',data,offset+4)[0]!=0xaa64:
        p.error('Benchmark must be an ARM64 Windows PE executable')
    files.append(exe)
    manifest=json.loads((a.candidate/'build-manifest.json').read_text(encoding='utf-8-sig'))
    expected=next(r['sha256'] for r in manifest['files'] if r['path']=='llama-bench.exe')
    if digest(exe)!=expected:p.error('Benchmark build manifest hash mismatch')
    actual_names={f.name for f in files}
    if {r['path'] for r in manifest['files']}!=actual_names:p.error('Build manifest coverage mismatch')
    for row in manifest['files']:
        file=a.candidate/'bin'/row['path']
        if file.stat().st_size!=row['bytes'] or digest(file)!=row['sha256']:p.error('Build manifest mismatch: '+row['path'])
    if a.output.exists():p.error('Output already exists; preserve the prior package')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(a.output,'w',zipfile.ZIP_DEFLATED) as z:
        for file in files:z.write(file,'bin/'+file.name)
        z.write(a.candidate/'build-manifest.json','build-manifest.json')
        for row in manifest.get('provenance_files',[]):
            name=row['path']
            if Path(name).name!=name or '\\' in name:p.error('Unsafe provenance filename')
            file=a.candidate/'provenance'/name
            if digest(file)!=row['sha256']:p.error('Provenance hash mismatch')
            z.write(file,'provenance/'+name)
    print(json.dumps(dict(bytes=a.output.stat().st_size,sha256=digest(a.output),
                         uncompressed_bytes=sum(f.stat().st_size for f in files),
                         status='Candidate; native loader/ABI/capacity/device placement remain to be validated'),indent=2))


if __name__=='__main__':main()
