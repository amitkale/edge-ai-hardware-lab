"""Conservative tracked-candidate audit; prints filenames/rule names, never matching secrets."""
from pathlib import Path
import json
import re
import subprocess
ROOT=Path(__file__).resolve().parents[1]
RULES={
 'private-key':rb'-----BEGIN (?:OPENSSH |RSA |EC |DSA |ENCRYPTED )?PRIVATE KEY-----',
 'openai-token':rb'sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{30,}',
 'github-token':rb'gh[pousr]_[A-Za-z0-9]{25,}',
 'aws-key':rb'AKIA[A-Z0-9]{16}',
 'bearer':rb'Bearer\s+[A-Za-z0-9_\-\.]{30,}',
 'personal-path':rb'/home/amitkale|amitkale-B860',
}

def main():
    names=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0')
    findings=[];total=0;count=0
    for n in filter(None,names):
        p=ROOT/n
        if not p.is_file():continue
        b=p.read_bytes();total+=len(b);count+=1
        if len(b)>10*1024*1024:findings.append({'file':n,'rule':'over-10MiB'})
        for rule,rx in RULES.items():
            if n==str(Path(__file__).relative_to(ROOT)):continue
            if re.search(rx,b):findings.append({'file':n,'rule':rule})
        if p.suffix.lower() in ['.gguf','.pte','.safetensors','.exe','.dll','.so','.ckpt','.pem','.key']:
            findings.append({'file':n,'rule':'binary-or-key-artifact'})
    report={'candidate_files':count,'candidate_bytes':total,'findings':findings,'limitations':'Pattern scan is not a guarantee; manually review unknown secrets and logs. Empty host-projected directories excluded.'}
    print(json.dumps(report,indent=2));return bool(findings)

if __name__=='__main__':raise SystemExit(main())
