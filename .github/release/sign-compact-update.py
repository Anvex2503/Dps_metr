"""Pack a signed Compact DPS ZIP. Keep the private key local; never package it."""
from pathlib import Path
import argparse, hashlib, json, subprocess, tempfile, zipfile

app = 'AION2-Compact-DPS'
required = [app + x for x in ('.exe','.dll','.deps.json','.runtimeconfig.json')] + ['AionMeter.Core.dll']
optional = [app + '.pdb','AionMeter.Core.pdb','Source-GPL.zip','START.txt','LICENSE.txt','DEMO.cmd']
parser=argparse.ArgumentParser()
parser.add_argument('publish',type=Path)
parser.add_argument('output',type=Path)
parser.add_argument('key',type=Path)
parser.add_argument('--public-key',type=Path,required=True)
parser.add_argument('--version',required=True)
parser.add_argument('--min-base',default='0.2.19')
args=parser.parse_args()
files={name:(args.publish/name).read_bytes() for name in required+optional if (args.publish/name).is_file()}
assert all(name in files for name in required)
manifest=json.dumps(dict(product=app,version=args.version,minBase=args.min_base,
                         files={name:hashlib.sha256(data).hexdigest().upper() for name,data in files.items()}),
                    separators=(',',':'),sort_keys=True).encode()
with tempfile.TemporaryDirectory() as work:
    pathlib=Path(work)
    j=pathlib/'release.json'
    sig=pathlib/'release.sig'
    j.write_bytes(manifest)
    subprocess.run(['openssl','dgst','-sha256','-sign',str(args.key),'-out',str(sig),str(j)],check=True)
    subprocess.run(['openssl','dgst','-sha256','-verify',str(args.public_key),'-signature',str(sig),str(j)],check=True)
    with zipfile.ZipFile(args.output,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('release.json',manifest)
        z.writestr('release.sig',sig.read_bytes())
        for name,data in files.items():
            z.writestr(name,data)
with zipfile.ZipFile(args.output) as z:
    assert z.testzip() is None
    assert all(hashlib.sha256(z.read(name)).digest()==hashlib.sha256(data).digest()
               for name,data in files.items())
assert args.output.stat().st_size <= 32*1024*1024
