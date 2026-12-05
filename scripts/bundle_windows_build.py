"""Prepare an offline Windows build kit; no models, environment or Git history."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[1]
COMMIT='93cf736a8d1d46aa922e27eb64aa712bcd5ebc30'


def sha(data):return hashlib.sha256(data).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,default=ROOT/'artifacts/llama-snapdragon')
    p.add_argument('--output',type=Path,default=ROOT/'artifacts/snapdragon-windows-build.zip')
    a=p.parse_args();source=a.source.resolve()
    if subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()!=COMMIT:
        p.error('Source revision mismatch')
    lab=ROOT/'platforms/qualcomm/snapdragon-x-elite/llamacpp'
    subprocess.run(['git','-C',str(source),'apply','--reverse','--check',str(lab/'context-capacity.patch')],check=True)
    changed=subprocess.check_output(['git','-C',str(source),'diff','--name-only'],text=True).splitlines()
    if changed!=['tools/llama-bench/llama-bench.cpp']:p.error('Unexpected source changes')
    tracked=subprocess.check_output(['git','-C',str(source),'ls-files','-z']).decode().split('\0')
    selected=[name for name in tracked if name and (
        (name.endswith('.h') and name.startswith(('common/','include/','ggml/include/'))) or
        name in ['LICENSE','tools/llama-bench/main.cpp','tools/llama-bench/llama-bench.cpp'])]
    files={name:(source/name).read_bytes() for name in selected}
    manifest=dict(source_commit=COMMIT,capacity_patch_sha256=sha((lab/'context-capacity.patch').read_bytes()),
                  purpose='Minimal headers and benchmark sources; not a full source checkout',
                  files=[dict(path=name,sha256=sha(data),bytes=len(data)) for name,data in sorted(files.items())])
    archive=ROOT/'artifacts/downloads/geniex-bench-windows-arm64-v0.12.0.zip'
    with archive.open('rb') as stream:archive_hash=hashlib.file_digest(stream,'sha256').hexdigest()
    if archive_hash!='c1326c1d220fa7a04ca95876513146d5bef34477ab04c247dd32ef437dc7ab4c':
        p.error('Vendor archive hash mismatch')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(a.output,'w',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr('snapdragon-windows-build/source/'+name,data)
        z.writestr('snapdragon-windows-build/source/source-manifest.json',json.dumps(manifest,indent=2)+'\n')
        for name in ['build_with_release.ps1','context-capacity.patch','build-windows.ps1','WINDOWS-BUILD.md']:
            z.write(lab/name,'snapdragon-windows-build/'+name)
        # Already compressed vendor package is kept byte-for-byte for its pinned hash.
        z.write(archive,'snapdragon-windows-build/'+archive.name,compress_type=zipfile.ZIP_STORED)
        z.write(ROOT/'LICENSE','snapdragon-windows-build/PROJECT-LICENSE')
    with a.output.open('rb') as stream:result_hash=hashlib.file_digest(stream,'sha256').hexdigest()
    print(json.dumps(dict(file=str(a.output.relative_to(ROOT)) if a.output.is_relative_to(ROOT) else a.output.name,
                         bytes=a.output.stat().st_size,sha256=result_hash,source_files=len(files)),indent=2))


if __name__=='__main__':main()
