#!/bin/bash
export PATH=/tc/bin:/usr/bin:/bin:/sbin:/usr/sbin
/bin/busybox --install -s /bin
mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t devtmpfs devtmpfs /dev
export ARCH=arm CROSS_COMPILE=arm-linux-androideabi- LD_LIBRARY_PATH=/lib/x86_64-linux-gnu:/usr/lib/x86_64-linux-gnu
cd /src
gcc -v
arm-linux-androideabi-gcc -v
echo -g621f014 > .scmversion
yes '' | make LD=arm-linux-androideabi-ld.bfd HOSTCFLAGS="-O2 -fcommon" oldconfig > /tmp/configlog
make LD=arm-linux-androideabi-ld.bfd HOSTCFLAGS="-O2 -fcommon" -j6 zImage > /tmp/log 2>&1 &
job=$!
while kill -0 $job 2>/dev/null; do tail -3 /tmp/log; sleep 60; done
grep -iE "error:|failed|not found|undefined reference" /tmp/log | head -40; tail -45 /tmp/log
if test -s arch/arm/boot/zImage; then echo STARTIMAGE; base64 arch/arm/boot/zImage; echo ENDIMAGE; fi
echo DONE
poweroff -f



