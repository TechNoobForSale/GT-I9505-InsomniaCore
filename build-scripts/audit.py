#!/usr/bin/env python3
"""Read-only comparison for the archived Release 06 and failed OC1 images.

Uses only the Python standard library and local parsers. No ADB or build steps.
The kallsyms layout and ARM acpu_level stride are specific to these images.
"""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import re
import struct
import zlib

from repack import ROOT, ORIGINAL, check, split
from thermalboot import CONF, HOOK, RC, unpack


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inspect_kernel(zimage):
    start = zimage.index(b'\x1f\x8b\x08')
    kernel = zlib.decompress(zimage[start:], 31)
    config = zlib.decompress(kernel.split(b'IKCFG_ST', 1)[1], 31)
    version = re.search(rb'Linux version (\S+)', kernel).group(1).decode()
    print(version, 'zImage SHA-256', sha(zimage))
    return kernel, config


def align(n):
    return (n + 15) & ~15


def symbols(data):
    # scripts/kallsyms.c, 32-bit absolute addresses, 16-byte alignment.
    block = re.search(rb'(?:...\xc0){10000,}', data, re.S)
    check(block is not None, 'expected Release 06 symbol layout')
    start, end = block.span()
    count, = struct.unpack_from('<I', data, align(end))
    check(count * 4 == end - start, 'unexpected symbol count')
    addresses = struct.unpack_from('<%dI' % count, data, start)
    check(all(a <= b for a, b in zip(addresses, addresses[1:])), 'address order')
    pos = align(end) + 16
    codes = []
    for _ in addresses:
        length = data[pos]
        codes.append(data[pos + 1:pos + 1 + length])
        pos += 1 + length
    # Skip a marker for every block of 256 symbols.
    pos = align(align(pos) + ((count + 255) // 256) * 4)
    tokens = data[pos:pos + 8192].split(b'\0')[:256]
    indices = struct.unpack_from('<256H', data, align(pos + sum(len(t) + 1 for t in tokens)))
    offset = 0
    for i, token in enumerate(tokens):
        check(indices[i] == offset, 'bad token index')
        offset += len(token) + 1
    names = [b''.join(tokens[i] for i in code).decode('ascii') for code in codes]
    check('T_stext' in names and 'T_einittext' in names, 'symbol boundaries')
    # A span to the next symbol can include alignment or be zero for aliases.
    return [(nm, a, b - a) for nm, a, b in zip(names, addresses, (*addresses[1:], addresses[-1]))]


def compare_symbols(a, b):
    tables = [symbols(x) for x in (a, b)]
    counts = [Counter(s[1:] for s, _, _ in rows) for rows in tables]
    x, y = [{s[1:]: size for s, _, size in rows if s[0] in 'tT'
             and counts[0][s[1:]] == counts[1][s[1:]] == 1} for rows in tables]
    changed = [name for name in x if name in y and x[name] != y[name]]
    print('kallsyms counts', *map(len, tables))
    print('Shared unique text symbols', len(x.keys() & y.keys()), 'different spans', len(changed))
    for name in changed:
        print(' ', name, x[name], '->', y[name])
    for rows in tables:
        print('  ', ' '.join('%s=%#x' % (s[1:], addr) for s, addr, _ in rows
                            if s[1:] in ('_stext', '_GLOBAL_OFFSET_TABLE_', 'asm_do_IRQ',
                                         'store_jf_max_freq', 'store_scaling_max_freq')))


def opps(kernel):
    # Unique PVS2 1890 entry, followed by any OC rows and a zero terminator.
    row = struct.Struct('<9I')
    anchor = row.pack(1, 1890000, 1, 1, 70, 14, 1212500, 0, 0)
    check(kernel.count(anchor) == 1, 'ambiguous PVS2 anchor')
    pos = kernel.index(anchor) - 14 * row.size
    result = []
    for i in range(35):
        fields = row.unpack_from(kernel, pos + i * row.size)
        if not any(fields):
            return result
        check(fields[0] == 1 and (not result or fields[1] > result[-1][1]), 'unexpected OPP')
        result.append(fields)
    raise ValueError('missing terminator')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rooted_backup', type=Path)
    parser.add_argument('failed_boot', type=Path)
    args = parser.parse_args()
    stock_z, stock_ram = split(args.rooted_backup.read_bytes())
    oc_z, oc_ram = split(args.failed_boot.read_bytes())
    check(sha(stock_z) == ORIGINAL, 'wrong Release 06 kernel')
    stock, cfg = inspect_kernel(stock_z)
    oc, new_cfg = inspect_kernel(oc_z)
    check(cfg == new_cfg and cfg.splitlines() == (ROOT / 'release06.config').read_bytes().splitlines(),
          'kernel config mismatch')
    print('Matched embedded configs', sha(cfg))
    before, after = unpack(stock_ram), unpack(oc_ram)
    check(after.keys() == before.keys() | {CONF}, 'ramdisk file set')
    check(all(after[key] == before[key] for key in before if key != RC), 'other ramdisk change')
    check(after[RC][1].count(HOOK) == 1 and after[RC][1].replace(HOOK, b'') == before[RC][1],
          'unexpected init change')
    print('Ramdisk changes', RC, CONF, sha(after[CONF][1]))
    for name in ('init.qcom.power.rc', 'init.spectrum.rc'):
        values = {int(x) for x in re.findall(rb'/scaling_max_freq\s+(\d+)', after[name][1])}
        print(name, 'literal maximum requests (kHz)', sorted(values))
    a, b = opps(stock), opps(oc)
    check(len(a) == 15 and b[:15] == a and [r[1] for r in b[15:]] ==
          [1971000, 2133000, 2268000, 2349000], 'OPP mismatch')
    for rows in (a, b):
        print(len(rows), 'rows, first three hot-sample ceilings in kHz (step 2)',
              [rows[-1 - i * 2][1] for i in (1, 2, 3)])
    print('kHz, HFPLL L, L2 level, base uV, calculated uV with +25 mV and zero offset')
    for entry in b[14:]:
        print(entry[1], entry[4], entry[5], entry[6], entry[6] + 25000)
    compare_symbols(stock, oc)
    print('Static comparison only. No runtime clock or voltage measurements.')


if __name__ == '__main__':
    main()
