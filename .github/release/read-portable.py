"""Extract only files accepted by the portable updater from a verified full ZIP."""
import re
import sys
import zipfile
from pathlib import Path

archive, destination, version = sys.argv[1:]
if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
    raise SystemExit("Invalid version")
required = {
    "AION2-Compact-DPS.exe", "AION2-Compact-DPS.dll",
    "AION2-Compact-DPS.deps.json", "AION2-Compact-DPS.runtimeconfig.json",
    "AionMeter.Core.dll",
}
optional = {"Source-GPL.zip", "START.txt", "LICENSE.txt", "DEMO.cmd"}
limit = 32 * 1024 * 1024
out = Path(destination)
out.mkdir(exist_ok=False)
with zipfile.ZipFile(archive) as source:
    accepted = set()
    total = 0
    for item in source.infolist():
        name = item.filename
        if name not in required | optional:
            continue
        if name in accepted or not 0 < item.file_size <= limit:
            raise SystemExit("Duplicate or oversized update entry")
        total += item.file_size
        if total > limit - 16_384:
            raise SystemExit("Update entries exceed the patch size limit")
        (out / name).write_bytes(source.read(item))
        accepted.add(name)
    if not required <= accepted:
        raise SystemExit("Portable archive lacks necessary files")
