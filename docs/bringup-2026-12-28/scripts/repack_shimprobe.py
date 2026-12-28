"""Build boot-gem-shim-probe.img: iPhone? no — TB610FU diagnostic BootShim image.

Uses the project's own BootShimProbe.S (Mu-Silicium diagnostic), compiled with:
  FD_BASE=0xA7100000, FD_SIZE=0x300000, REQUIRES_KERNEL_HEADER=1
  PROBE_RESET=0, PROBE_HOLD_S=20, FB_BASE=0xB8000000, FB_FILL=0x400000.
Top 4 MiB of Display Reserved is filled white, held 20s, then FD is copied
and entered exactly like BootShim.S.  A visible white band proves BootShim ran;
loss of the band after 20s means SEC ran and cleared Display Reserved.
"""
from pathlib import Path
import gzip, hashlib, json, struct, zlib

ROOT = Path(__file__).resolve().parents[2]
BRING = Path(__file__).resolve().parent
SRC = ROOT / 'images/gem-macos-4k/boot.img'
SHIM = Path('/tmp/gem-boot-build/probe/shim20.bin')
OUT = BRING / 'boot-gem-shim-probe.img'

b = SRC.read_bytes()
assert hashlib.sha256(b).hexdigest() == '8b95c0a48e97bb8b6fe42c9ca8902b414278d75b29f321013431bdc14319bc87'
assert b[:8] == b'ANDROID!' and struct.unpack_from('<I', b, 40)[0] == 4
k, r = struct.unpack_from('<II', b, 8)
kernel = b[4096:4096 + k]
fd_end = struct.unpack_from('<Q', kernel, 16)[0]
assert fd_end == 0x3000c0
fd = kernel[0xc0:fd_end]
dtb = kernel[fd_end:]
shim = SHIM.read_bytes()
assert len(shim) == 0x110 and shim[56:60] == b'ARM\x64'
assert struct.unpack_from('<Q', shim, 8)[0] == 0xA7100000
assert struct.unpack_from('<Q', shim, 16)[0] == 0x300110
# From disassembly, the shim writes white at 0xB8000000 for 0x400000 bytes,
# then after 20s copies exactly 0x300000 bytes to 0xA7100000 and branches there.
new_combined = shim + fd
assert len(new_combined) == 0x300110
new_kernel = gzip.compress(new_combined, mtime=0) + dtb
z = zlib.decompressobj(16 + zlib.MAX_WBITS)
assert z.decompress(new_kernel) == new_combined
assert z.unused_data == dtb
h = bytearray(b[:4096])
struct.pack_into('<I', h, 8, len(new_kernel))
ram_off = 4096 + (k + 4095) // 4096 * 4096
ram = b[ram_off:ram_off + r]
sig = b[ram_off + (r + 4095) // 4096 * 4096:]
assert ram[:8] == b'UNXNFAT1' and not any(sig)
result = bytes(h) + new_kernel + bytes((-len(new_kernel)) % 4096) + ram + bytes((-len(ram)) % 4096) + sig
OUT.write_bytes(result)
report = dict(image='boot-gem-shim-probe.img', bytes=len(result), sha256=hashlib.sha256(result).hexdigest(),
              kernel_bytes=len(new_kernel), shim_bytes=len(shim), fd_bytes=len(fd),
              fd_base='0xA7100000', fb_base='0xB8000000', fb_fill='0x400000', hold_seconds=20,
              source_sha256=hashlib.sha256(b).hexdigest(),
              change='BootShim.S -> BootShimProbe.S (PROBE_RESET=0, HOLD=20s): 先涂白屏幕顶部4MiB并等20秒，再复制FD到0xA7100000进入SEC。保留原FD/DTB/ramdisk/签名。')
Path(str(OUT).replace('.img', '.json')).write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(report, ensure_ascii=False, indent=2))
