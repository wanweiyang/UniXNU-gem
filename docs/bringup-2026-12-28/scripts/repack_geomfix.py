"""Pack the rebuilt gem UEFI FD (framebuffer geometry fix) into the verified boot.img layout.

New FD: built from local uefi-liuqin with:
  gem.dsc PcdFrameBufferWidth=2880, PcdFrameBufferHeight=1800
  Sec.c uses SEC_FB_WIDTH/SEC_FB_HEIGHT for band and hex coordinates
Input boot: original image/gem-macos-4k/boot.img (SHA 8b95...).
Unchanged: original BootShim (0xc0 bytes), DTB (586,518 bytes), UNXNFAT1 ramdisk,
all-zero AVB placeholder, Android boot header except kernel_size.
New kernel payload = gzip(original BootShim + new 0x300000 FD) + original DTB.
"""
from pathlib import Path
import struct, gzip, hashlib, json, zlib

ROOT = Path(__file__).resolve().parents[2]
BRING = Path(__file__).resolve().parent
SRC = ROOT / 'images/gem-macos-4k/boot.img'
FD = Path('/tmp/padmacos-research/uefi-liuqin/Build/gemPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd')
OUT = BRING / 'boot-gem-geomfix.img'

b = SRC.read_bytes()
assert hashlib.sha256(b).hexdigest() == '8b95c0a48e97bb8b6fe42c9ca8902b414278d75b29f321013431bdc14319bc87'
k, r = struct.unpack_from('<II', b, 8)
assert struct.unpack_from('<I', b, 40)[0] == 4
kernel = b[4096:4096 + k]
old_fd_end = struct.unpack_from('<Q', kernel, 16)[0]
assert old_fd_end == 0x3000c0
shim = kernel[:0xc0]
dtb = kernel[old_fd_end:]
fd = FD.read_bytes()
assert len(fd) == 0x300000
assert shim[56:60] == b'ARM\x64'
assert struct.unpack_from('<Q', shim, 8)[0] == 0xA7100000
assert struct.unpack_from('<Q', shim, 16)[0] == 0x3000c0
new_combined = shim + fd
assert len(new_combined) == 0x3000c0
new_kernel = gzip.compress(new_combined, mtime=0) + dtb
z = zlib.decompressobj(16 + zlib.MAX_WBITS)
assert z.decompress(new_kernel) == new_combined and z.unused_data == dtb

h = bytearray(b[:4096])
struct.pack_into('<I', h, 8, len(new_kernel))
ram_off = 4096 + (k + 4095) // 4096 * 4096
ram = b[ram_off:ram_off + r]
sig = b[ram_off + (r + 4095) // 4096 * 4096:]
assert ram[:8] == b'UNXNFAT1' and not any(sig)
result = bytes(h) + new_kernel + bytes((-len(new_kernel)) % 4096) + ram + bytes((-len(ram)) % 4096) + sig
OUT.write_bytes(result)
report = {
    'image': OUT.name, 'bytes': len(result), 'sha256': hashlib.sha256(result).hexdigest(),
    'new_fd_sha256': hashlib.sha256(fd).hexdigest(), 'new_fd_bytes': len(fd),
    'kernel_bytes': len(new_kernel), 'ramdisk_bytes': r, 'dtb_bytes': len(dtb),
    'fd_base': '0xA7100000', 'geometry': '2880x1800 (PCD + SEC stride)',
    'source_boot_sha256': hashlib.sha256(b).hexdigest(),
}
(BRING / 'boot-gem-geomfix.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(report, ensure_ascii=False, indent=2))
