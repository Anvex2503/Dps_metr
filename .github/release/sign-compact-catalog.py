"""Write a signed release pointer. The private key remains on the release computer."""
from pathlib import Path
import argparse, base64, hashlib, json, re, subprocess, tempfile
p=argparse.ArgumentParser()
p.add_argument('archive',type=Path)
p.add_argument('output',type=Path)
p.add_argument('key',type=Path)
p.add_argument('--public-key',type=Path,required=True)
p.add_argument('--version',required=True)
source=p.add_mutually_exclusive_group(required=True)
source.add_argument('--drive-id')
source.add_argument('--github-repo')
a=p.parse_args()
if a.github_repo:
    assert re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?/[A-Za-z0-9_.-]{1,100}',a.github_repo)
    assert a.github_repo.split('/')[1] not in {'.','..'}
    locator={'githubRepo':a.github_repo}
else:
    assert re.fullmatch(r'[A-Za-z0-9_-]{12,100}',a.drive_id)
    locator={'driveId':a.drive_id}
blob=a.archive.read_bytes()
payload=json.dumps(dict(product='AION2-Compact-DPS',version=a.version,
                        sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob), **locator),
                   separators=(',',':'),sort_keys=True).encode()
with tempfile.TemporaryDirectory() as work:
    src=Path(work)/'payload.json'
    sig=Path(work)/'signature'
    src.write_bytes(payload)
    subprocess.run(['openssl','dgst','-sha256','-sign',str(a.key),'-out',str(sig),str(src)],check=True)
    subprocess.run(['openssl','dgst','-sha256','-verify',str(a.public_key),'-signature',str(sig),str(src)],check=True)
    a.output.write_text(json.dumps(dict(payload=base64.b64encode(payload).decode(),
                                        signature=base64.b64encode(sig.read_bytes()).decode()),
                                   separators=(',',':')))
