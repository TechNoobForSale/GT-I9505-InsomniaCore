#!/usr/bin/env python3
"""Offline GFX3D divider study. No register or voltage writes."""
from fractions import Fraction
from math import gcd
# APQ8064AB initialization programs PLL15 to 27*(33+1/3), despite its static rate.
sources={'pll8':384,'pll2':800,'pll15':900}
def candidates(parents):
    for name,mhz in parents.items():
        for n in range(2,16):
            for m in range(1,n):
                if gcd(m,n)!=1:
                    continue
                freq=Fraction(mhz*m,n)
                if 450 < freq <= 525:
                    yield freq,name,m,n
if __name__=='__main__':
    assert sources['pll15']/2==450 and sources['pll2']*2/5==320
    for f,s,m,n in sorted(candidates(sources)):
        print(f'{float(f):7.3f} MHz {s} {m}/{n}', 'above existing fraction range' if 2*m>n else '')
    # Alternative MM_PLL3 rate which also admits an exact 450 MHz setting.
    print('Offline example only: 990 * 5/11 = 450, 990 / 2 = 495 MHz')
    assert 990*Fraction(5,11)==450 and 990*Fraction(1,2)==495
