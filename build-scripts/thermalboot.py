#!/usr/bin/env python3
"""Single GT-I9505 Release 06 boot image with the CPU 95 C policy."""
import gzip
import hashlib
from pathlib import Path
import sys
from repack import ROOT, ORIGINAL, check, split, validate, repack
from thermal import profile

RC = 'init.qcom.rc'
CONF = 's4oc-thermal95.conf'
ANCHOR = b'    mount_all fstab.qcom\n'
TARGETS = ('thermald.conf', 'thermald-8064ab.conf')
HOOK = b'\n    # S4OC: use ramdisk thermal settings before class main starts.\n' + b''.join(
    f'    mount none /{CONF} /system/vendor/etc/{name} bind\n'.encode()
    for name in TARGETS)
NAME = 'S4OC1-CPU95-Magisk16.img'


def pad4(n):
    return (n + 3) & ~3


def unpack(raw):
    """Parse this ROM's single gzip/newc archive, preserving metadata and padding."""
    a = gzip.decompress(raw)
    offset = 0
    files = {}
    while True:
        check(a[offset:offset+6] == b'070701', 'unsupported ramdisk')
        header = [int(a[j:j+8], 16) for j in range(offset+6, offset+110, 8)]
        start = offset + 110
        end = start + header[11]
        check(1 < header[11] < 4096 and end <= len(a) and a[end-1] == 0, 'bad path')
        name = a[start:end-1].decode('ascii')
        check(name not in files and b'\0' not in a[start:end-1], 'ambiguous path')
        start = pad4(end)
        end = start + header[6]
        check(pad4(end) <= len(a) and header[12] == 0, 'bad entry')
        files[name] = (header, a[start:end], a[offset:pad4(end)])
        offset = pad4(end)
        if name == 'TRAILER!!!':
            check(not a[offset:].strip(b'\0'), 'extra ramdisk payload')
            return files


def entry(name, meta, payload):
    fields = meta.copy()
    fields[6] = len(payload)
    fields[11] = len(name)+1
    header = b'070701' + b''.join(f'{v:08x}'.encode() for v in fields)
    prefix = header + name.encode() + b'\0'
    return prefix.ljust(pad4(len(prefix)), b'\0') + payload.ljust(pad4(len(payload)), b'\0')


def patch_ramdisk(raw, cfg):
    f = unpack(raw)
    check(CONF not in f and f['vendor'][1] == b'/system/vendor', 'unexpected vendor layout')
    check(b'\0bind\0' in f['.backup/init'][1], 'bind flag absent from original init')
    check(b'import /init.$' + b'{ro.hardware}.rc' in f['init.rc'][1], 'qcom init not imported')
    check(b'service thermald /system/vendor/bin/thermald\n    class main\n' in f[RC][1],
          'unexpected thermal service')
    check(f['.backup/.magisk'][1] and f['.backup/.sha1'][1], 'missing Magisk backup')
    meta, text, _ = f[RC]
    check(text.count(ANCHOR) == 1 and text.index(ANCHOR) > text.index(b'\non fs\n'),
          'unexpected system mount order')
    replacement = text.replace(ANCHOR, ANCHOR+HOOK)
    ino = max(v[0][0] for v in f.values()) + 1
    conf_meta = [ino, 0o100444, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0]
    parts = []
    for name, (_, _, unchanged) in f.items():
        if name == 'TRAILER!!!':
            parts.append(entry(CONF, conf_meta, cfg))
        parts.append(entry(RC, meta, replacement) if name == RC else unchanged)
    packed = gzip.compress(b''.join(parts), compresslevel=9, mtime=0)
    out = unpack(packed)
    check(set(out) == set(f) | {CONF}, 'unexpected entry set')
    for name in f.keys() - {RC}:
        check(out[name] == f[name], 'changed '+name)
    check(out[RC][1].replace(HOOK, b'', 1) == text and out[CONF][1] == cfg,
          'ramdisk content mismatch')
    return packed


def build(backup, vendor):
    stock = backup.read_bytes()
    check(Path(str(backup)+'.sha2').read_text().split()[0] == hashlib.sha256(stock).hexdigest(),
          'TWRP checksum mismatch')
    original, raw = split(stock)
    check(hashlib.sha256(original).hexdigest() == ORIGINAL and repack(stock, original) == stock,
          'unexpected Release 06 boot')
    check(b'androidboot.hardware=qcom' in stock[64:576], 'wrong hardware')
    kernel = (ROOT/'builds/s4oc1.zImage').read_bytes()
    validate(kernel)
    configs = [profile((vendor/name).read_bytes()) for name in TARGETS]
    check(configs[0] == configs[1], 'wrong thermal source')
    ram = patch_ramdisk(raw, configs[0])
    image = repack(stock, kernel, ramdisk=ram)
    check(split(image) == (kernel,ram), 'integrated boot mismatch')
    check(repack(image, original, ramdisk=raw) == stock, 'rollback mismatch')
    return image


def main():
    if len(sys.argv) != 3:
        raise SystemExit('thermalboot.py /path/to/boot.emmc.win /path/to/vendor-config-directory')
    backup = Path(sys.argv[1])
    image = build(backup, Path(sys.argv[2]))
    for name, data in [(NAME, image), ('restore-sidecore-magisk16.img', backup.read_bytes())]:
        path = ROOT/'builds'/name
        path.write_bytes(data)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        check(hashlib.sha256(data).hexdigest() == digest, 'write failed')
        line = f'{digest}  {name}'
        path.with_suffix('.img.sha256').write_text(line+'\n')
        print(line)
    print('Embedded thermal profile SHA-256:',hashlib.sha256(unpack(split(image)[1])[CONF][1]).hexdigest())


if __name__ == '__main__':
    main()
