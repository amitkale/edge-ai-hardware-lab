"""Acquire exact source and apply capacity patch; never silently alter an existing tree."""
from pathlib import Path
import argparse
import subprocess
COMMIT='93cf736a8d1d46aa922e27eb64aa712bcd5ebc30'

def main():
    p=argparse.ArgumentParser();p.add_argument('--destination',type=Path,default=Path('artifacts/llama-snapdragon'));a=p.parse_args()
    dest=a.destination.resolve()
    if dest.exists():raise SystemExit('Destination exists; inspect/reuse manually or choose a new directory')
    dest.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run(['git','init',str(dest)],check=True)
    subprocess.run(['git','-C',str(dest),'fetch','--depth','1','https://github.com/ggml-org/llama.cpp.git',COMMIT],check=True)
    subprocess.run(['git','-C',str(dest),'checkout','--detach','FETCH_HEAD'],check=True)
    patch=Path(__file__).with_name('context-capacity.patch').resolve()
    subprocess.run(['git','-C',str(dest),'apply','--check',str(patch)],check=True)
    subprocess.run(['git','-C',str(dest),'apply',str(patch)],check=True)
    print('Source prepared. Native Windows toolchain and signed HTP integration require validation; see README.md.')

if __name__=='__main__':main()
