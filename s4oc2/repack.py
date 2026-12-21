#!/usr/bin/env python3
"""Put a new zImage into the owner's own TWRP boot backup.

Usage: repack.py BOOT_BACKUP ZIMAGE OUT.img

Everything except the kernel is copied byte for byte from the backup: the
header fields and command line, the Magisk-patched ramdisk and the Samsung
SEANDROIDENFORCE footer. Only kernel_size and the SHA-1 ID are recomputed,
the same way mkbootimg does it.
"""
import hashlib, struct, sys

def pad(n, page):
    return (n + page - 1) // page * page

def main(src, zimage, out):
    d = open(src, 'rb').read()
    if d[:8] != b'ANDROID!':
        sys.exit('not an Android boot image')
    ks, ka, rs, ra, ss, sa, ta, ps, dt, osv = struct.unpack('<10I', d[8:48])
    if ss or dt:
        sys.exit('second stage / DT images are not expected on the GT-I9505')
    ramdisk = d[ps + pad(ks, ps): ps + pad(ks, ps) + rs]
    trailer = d[ps + pad(ks, ps) + pad(rs, ps):].rstrip(b'\0')
    kernel = open(zimage, 'rb').read()
    sha = hashlib.sha1()
    for blob in (kernel, ramdisk, b''):
        sha.update(blob); sha.update(struct.pack('<I', len(blob)))
    hdr = bytearray(d[:ps])
    struct.pack_into('<I', hdr, 8, len(kernel))
    hdr[576:608] = sha.digest() + b'\0' * 12
    img = bytes(hdr) + kernel.ljust(pad(len(kernel), ps), b'\0') \
        + ramdisk.ljust(pad(rs, ps), b'\0') + trailer
    if len(img) > len(d):
        sys.exit('image larger than the boot partition backup (%d > %d)' % (len(img), len(d)))
    open(out, 'wb').write(img)
    print('%s: %d bytes, kernel %d, ramdisk %d (unchanged), id %s'
          % (out, len(img), len(kernel), rs, sha.hexdigest()))

if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
