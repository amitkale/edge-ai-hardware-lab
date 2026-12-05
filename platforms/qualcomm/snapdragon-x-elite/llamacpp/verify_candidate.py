"""Offline PE/import, manifest and unchanged-runtime checks; never executes binaries."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import struct
import zipfile


def sha(data):return hashlib.sha256(data).hexdigest()


def pe(data):
    """Read PE32+ headers/imports/exports using RVA-to-file section mapping."""
    if data[:2]!=b'MZ':raise ValueError('Not a PE image')
    nt=struct.unpack_from('<I',data,0x3c)[0]
    if data[nt:nt+4]!=b'PE\0\0':raise ValueError('Missing PE signature')
    machine,nsections=struct.unpack_from('<HH',data,nt+4)
    opt_size=struct.unpack_from('<H',data,nt+20)[0];opt=nt+24
    if struct.unpack_from('<H',data,opt)[0]!=0x20b:raise ValueError('Expected PE32+')
    imagebase=struct.unpack_from('<Q',data,opt+24)[0]
    sections=[]
    for n in range(nsections):
        off=opt+opt_size+40*n
        virtual_size,rva,size,raw=struct.unpack_from('<IIII',data,off+8)
        sections.append((rva,max(virtual_size,size),raw,size))
    def offset(rva):
        for start,size,raw,raw_size in sections:
            if start<=rva<start+size:
                if rva-start>=raw_size:raise ValueError('RVA has no file-backed data')
                return raw+rva-start
        if rva<struct.unpack_from('<I',data,opt+60)[0]:return rva
        raise ValueError(f'Unmapped RVA {rva:x}')
    def string(rva):
        off=offset(rva);end=data.index(b'\0',off)
        return data[off:end].decode('ascii')
    def directory(index):return struct.unpack_from('<II',data,opt+112+index*8)
    def thunks(rva):
        result=[]
        for i in range(100000):
            value=struct.unpack_from('<Q',data,offset(rva)+8*i)[0]
            if not value:return result
            result.append('#'+str(value&0xffff) if value>>63 else string(value+2))
        raise ValueError('Unterminated import thunk table')
    imports={};delayed={}
    rva,size=directory(1)
    if rva:
        for off in range(offset(rva),offset(rva)+size,20):
            lookup,_,_,name,address=struct.unpack_from('<IIIII',data,off)
            if not any((lookup,name,address)):break
            imports[string(name).lower()]=thunks(lookup or address)
    rva,size=directory(13)
    if rva:
        for off in range(offset(rva),offset(rva)+size,32):
            attrs,name,_,address,lookup,_,_,_=struct.unpack_from('<IIIIIIII',data,off)
            if not name:break
            convert=lambda value:value if attrs&1 else value-imagebase
            delayed[string(convert(name)).lower()]=thunks(convert(lookup or address))
    exports=set();ordinals=set();rva,size=directory(0)
    if rva:
        off=offset(rva);base,nfunc,nnames,funcs,names,name_ordinals=struct.unpack_from('<IIIIII',data,off+16)
        ordinals={base+i for i in range(nfunc) if struct.unpack_from('<I',data,offset(funcs)+4*i)[0]}
        for i in range(nnames):exports.add(string(struct.unpack_from('<I',data,offset(names)+4*i)[0]))
    return dict(machine=hex(machine),imports=imports,delay_imports=delayed,exports=exports,ordinals=ordinals)


def safe_name(name):
    name=name.replace('\\','/');p=PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts or ':' in name:raise ValueError('Unsafe archive path')
    return str(p)


def verify(candidate, release, source):
    with zipfile.ZipFile(candidate) as z:
        if z.testzip():raise ValueError('ZIP CRC failure')
        files={safe_name(i.filename):z.read(i) for i in z.infolist() if not i.is_dir()}
        if len(files)!=len([i for i in z.infolist() if not i.is_dir()]):raise ValueError('Duplicate normalized paths')
    manifest=json.loads(files['build-manifest.json'].decode('utf-8-sig'))
    checks=[]
    for row in manifest['files']:
        name='bin/'+safe_name(row['path']);data=files[name]
        if sha(data)!=row['sha256'] or len(data)!=row['bytes']:raise ValueError('Manifest mismatch: '+name)
        checks.append(name)
    actual={n for n in files if n.startswith('bin/')}
    if actual!=set(checks) or len(checks)!=len(set(checks)):raise ValueError('Manifest coverage mismatch')
    provenance=[]
    for row in manifest.get('provenance_files',[]):
        name='provenance/'+safe_name(row['path'])
        if sha(files[name])!=row['sha256']:raise ValueError('Provenance hash mismatch')
        provenance.append(name)
    unexpected=set(files)-actual-set(provenance)-{'build-manifest.json'}
    if unexpected:raise ValueError('Uncovered archive files: '+str(sorted(unexpected)))
    with zipfile.ZipFile(release) as z:
        release_files={Path(i.filename).name:z.read(i) for i in z.infolist() if '/lib/llama_cpp/' in i.filename and not i.is_dir()}
    if sha(release.read_bytes())!='c1326c1d220fa7a04ca95876513146d5bef34477ab04c247dd32ef437dc7ab4c':raise ValueError('Release archive mismatch')
    runtime={Path(n).name:data for n,data in files.items() if n.startswith('bin/') and not n.endswith('llama-bench.exe')}
    if set(runtime)!=set(release_files):raise ValueError('Missing/unexpected vendor components')
    for name,data in runtime.items():
        if data!=release_files[name]:raise ValueError('Vendor component changed: '+name)
    if manifest['source_commit']!='93cf736a8d1d46aa922e27eb64aa712bcd5ebc30':raise ValueError('Source revision mismatch')
    if sha(source.read_bytes())!=manifest['source_sha256']:raise ValueError('Patched source hash mismatch')
    images={Path(n).name.lower():pe(data) for n,data in files.items() if n.endswith(('.exe','.dll'))}
    if any(p['machine']!='0xaa64' for p in images.values()):raise ValueError('Non-ARM64 PE component')
    missing_exports=[];external={}
    for name,image in images.items():
        for dll,symbols in (image['imports']|image['delay_imports']).items():
            if dll not in images:
                external.setdefault(dll,[]).append(name);continue
            for symbol in symbols:
                valid=int(symbol[1:]) in images[dll]['ordinals'] if symbol.startswith('#') else symbol in images[dll]['exports']
                if not valid:missing_exports.append(dict(importer=name,dll=dll,symbol=symbol))
    if missing_exports:raise ValueError('Unresolved packaged exports: '+str(missing_exports))
    executable=files['bin/llama-bench.exe']
    markers=['AI_HARNESS_CONTEXT_CAPACITY','edge-lab: repetition=','custom patched ARM64 build',manifest['source_commit']]
    if not all(m.encode() in executable for m in markers):raise ValueError('Custom benchmark marker missing')
    closure=set();todo=['llama-bench.exe','ggml-cpu.dll','ggml-opencl.dll','ggml-hexagon.dll']
    while todo:
        name=todo.pop()
        if name in closure:continue
        closure.add(name)
        todo.extend(d for d in images[name]['imports']|images[name]['delay_imports'] if d in images)
    dependencies={n:dict(machine=image['machine'],imports=sorted(image['imports']),delay_imports=sorted(image['delay_imports']),export_count=len(image['exports'])) for n,image in images.items()}
    return dict(archive_sha256=sha(candidate.read_bytes()),archive_bytes=candidate.stat().st_size,
                executable_sha256=sha(executable),executable_bytes=len(executable),zip_crc='passed',
                manifest_covered_bin_files=len(checks),unchanged_vendor_files=len(runtime),
                source_commit=manifest['source_commit'],source_sha256=manifest['source_sha256'],
                msvc_version=manifest.get('msvc_version'),build_info_sha256=manifest.get('build_info_sha256'),
                upstream_build_number_known=manifest.get('upstream_build_number_known'),custom_executable_markers=markers,
                packaged_import_symbols='All named/ordinal imports resolve to exports of packaged DLLs where available; forwarded export targets and LoadLibrary/GetProcAddress calls require native checks',
                pe_images=dependencies,external_imports=external,required_runtime_closure=sorted(closure),
                status=dict(source_compilation=True,arm64_link=True,offline_artifact_verification=True,
                            native_startup=False,native_inference=False,backend_placement=False,
                            native_capacity_occupancy_patch=False,benchmark_measurements=False),
                gaps=['Generated build-info.cpp not present in returned ZIP; its hash is recorded, reconstruction checked separately',
                      'Original manifest omits release archive hash/identity and explicit separate build/native status',
                      'Transcript records final success and earlier failures but omits detailed compiler/linker diagnostics',
                      'System/VC runtime and driver-provided imports, signature trust, dynamic backend loading and ABI require native validation'])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate',type=Path,required=True);p.add_argument('--release',type=Path,required=True)
    p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();report=verify(a.candidate,a.release,a.source)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['archive_sha256','executable_sha256','manifest_covered_bin_files','unchanged_vendor_files','status']},indent=2))


if __name__=='__main__':main()
