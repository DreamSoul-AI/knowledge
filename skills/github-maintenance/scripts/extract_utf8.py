"""Extract Git-generated snapshots with Windows long-path and UTF-8 support."""
import os
from pathlib import Path
import shutil
import sys
import tarfile

destination = os.path.abspath(sys.argv[2])
with tarfile.open(sys.argv[1], encoding="utf-8") as archive:
    for member in archive:
        target = os.path.abspath(os.path.join(destination, member.name))
        if os.path.commonpath([destination, target]) != destination:
            raise ValueError(f"Archive path escapes snapshot: {member.name}")
        if member.issym() or member.islnk():
            continue
        extended = (chr(92) * 2 + "?" + chr(92) + target) if os.name == "nt" else target
        if member.isdir():
            os.makedirs(extended, exist_ok=True)
        elif member.isfile():
            os.makedirs(os.path.dirname(extended), exist_ok=True)
            with archive.extractfile(member) as source, open(extended, "wb") as output:
                shutil.copyfileobj(source, output)
