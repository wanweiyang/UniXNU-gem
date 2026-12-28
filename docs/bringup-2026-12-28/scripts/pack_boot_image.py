#!/usr/bin/env python3
"""Repack the original gem macOS boot.img with a freshly built SILICIUM_UEFI.fd.

The original boot.img is the 4K-page UniXNU-gem artifact (SHA256 8b95c0a4...bc87).
This script only replaces the uncompressed FD inside the gzip kernel payload:
new kernel = gzip(original 0xc0-byte BootShim + new FD) + original appended DTB.
Original ramdisk (UNXNFAT1 payload, 40,221,392 bytes), zero AVB signature and the
Android v4 header are retained; only kernel_size in the header changes.

Usage:
  python3 pack_boot_image.py --original boot.img --fd SILICIUM_UEFI.fd --out boot.img
"""
from pathlib import Path
import argparse, gzip, hashlib, json, struct, zlib


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--original', required=True, type=Path)
    ap.add_argument('--fd', required=True, type=Path)
    ap.add_argument('--out', required=True, type=Path)
    a = ap.parse_args()

    b = a.original.read_bytes()
    if hashlib.sha256(b).hexdigest() != '8b95c0a48e97bb8b6fe42c9ca8902b414278d75b29f321013431bdc14319bc87':
        raise SystemExit('not the verified original UniXNU-gem 4k boot.img')
    if b[:8] != b'ANDROID!' or struct.unpack_from('<I', b, 40)[0] != 4:
        raise SystemExit('not Android boot v4')
    k, r = struct.unpack_from('<II', b, 8)
    kernel = b[4096:4096 + k]
    fd_end = struct.unpack_from('<Q', kernel, 16)[0]
    if fd_end != 0x3000c0:
        raise SystemExit('unexpected original kernel layout (FD end not 0x3000c0)')
    shim, dtb = kernel[:0xc0], kernel[fd_end:]
    if shim[56:60] != b'ARM\x64':
        raise SystemExit('original BootShim ARM64 header missing')
    fd = a.fd.read_bytes()
    if len(fd) != 0x300000:
        raise SystemExit(f'FD must be 0x300000 bytes, got {len(fd):#x}')
    combined = shim + fd
    new_kernel = gzip.compress(combined, mtime=0) + dtb
    z = zlib.decompressobj(16 + zlib.MAX_WBITS)
    if z.decompress(new_kernel) != combined or z.unused_data != dtb:
        raise SystemExit('gzip round-trip failed')
    h = bytearray(b[:4096])
    struct.pack_into('<I', h, 8, len(new_kernel))
    ram_off = 4096 + (k + 4095) // 4096 * 4096
    ram = b[ram_off:ram_off + r]
    sig = b[ram_off + (r + 4095) // 4096 * 4096:]
    if ram[:8] != b'UNXNFAT1' or any(sig):
        raise SystemExit('unexpected original ramdisk/signature layout')
    out = bytes(h) + new_kernel + bytes((-len(new_kernel)) % 4096) + ram + bytes((-len(ram)) % 4096) + sig
    a.out.write_bytes(out)
    print(json.dumps({'out': str(a.out), 'bytes': len(out),
                      'sha256': hashlib.sha256(out).hexdigest(),
                      'fd_sha256': hashlib.sha256(fd).hexdigest(),
                      'kernel_bytes': len(new_kernel)}, indent=2))


if __name__ == '__main__':
    main()
