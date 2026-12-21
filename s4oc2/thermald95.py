#!/usr/bin/env python3
"""Make the S4OC2 thermald profile: no CPU throttling below 95 degC.

Input: the ROM's /system/vendor/etc/thermald.conf (Release 06, identical to
thermald-8064ab.conf) or ChatGPT's derived s4oc-thermal95.conf. Only the four
CPU sensor sections (tsens_tz_sensor7..10) are rewritten; every other section
(PA, other TSENS, PMIC) is kept byte for byte.

Stock ladder (sensors 7-10): 70->1890, 85->1674, 90->1350, 95->1026,
100->810, 105->594, 110->384 MHz, 120 degC shutdown.
S4OC2 ladder:                95->1674, 100->1350, 105->1026, 110->594,
115->384 MHz (sensors 8-10), 120 degC shutdown.
Sensor 7 keeps its stock battery (charging) actions at 70/85/90 degC.
"""
import hashlib, sys

KNOWN = {
    'f44722e478180ac0380e547bb1af7bd3df1d8da18169a93aba72d42e9f59318b': 'Release 06 original',
    'd4202bc0636fa06bf5d288bbd6fa959c7f4bd44534f577d8961f8e62960d2152': 'ChatGPT s4oc-thermal95',
}

def row(name, values):
    return name.ljust(17) + '  '.join(values)

SENSOR7 = [
    row('sampling', ['2000']),
    row('thresholds', ['70', '85', '90', '95', '100', '105', '110', '120']),
    row('thresholds_clr', ['67', '80', '85', '90', '95', '100', '105', '115']),
    row('actions', ['battery'] * 3 + ['cpu+battery'] * 4 + ['shutdown']),
    row('action_info', ['0', '0', '1', '1674000+1', '1350000+2', '1026000+2',
                        '594000+3', '5000']),
]
SENSOR8_10 = [
    row('sampling', ['2000']),
    row('thresholds', ['95', '100', '105', '110', '115', '120']),
    row('thresholds_clr', ['90', '95', '100', '105', '110', '115']),
    row('actions', ['cpu'] * 5 + ['shutdown']),
    row('action_info', ['1674000', '1350000', '1026000', '594000', '384000', '5000']),
]

def convert(raw):
    h = hashlib.sha256(raw).hexdigest()
    if h not in KNOWN:
        sys.exit('unexpected input thermald.conf (sha256 %s)' % h)
    lines = raw.decode('ascii').split('\n')
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        out.append(line)
        i += 1
        if line in ('[tsens_tz_sensor%d]' % n for n in range(7, 11)):
            # skip the old section body up to the blank separator
            while i < len(lines) and lines[i].strip():
                i += 1
            out.extend(SENSOR7 if line == '[tsens_tz_sensor7]' else SENSOR8_10)
    return '\n'.join(out).encode('ascii'), KNOWN[h]

if __name__ == '__main__':
    data, origin = convert(open(sys.argv[1], 'rb').read())
    open(sys.argv[2], 'wb').write(data)
    print('%s -> %s (%s), sha256 %s' % (sys.argv[1], sys.argv[2], origin,
          hashlib.sha256(data).hexdigest()))
