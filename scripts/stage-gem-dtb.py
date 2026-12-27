#!/usr/bin/env python3
"""Stage the verified gem DTB (stock CapeP SoC + splash_region) into the build tree for bootimg."""
import os, shutil
from pathlib import Path
device = Path(os.environ.get('UNIXNU_DEVICE', Path(__file__).resolve().parents[1]))
tree = Path.cwd()
src = device / 'dts/gem.dtb'
dst = tree / 'build/gem/gem.dtb'
dst.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(src, dst)
print(f'staged {src} -> {dst} ({dst.stat().st_size} bytes)')
