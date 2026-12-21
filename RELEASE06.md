# Release 06 baseline
Both desktop archives passed ZIP CRC tests. SHA-256 values are local fingerprints.
- Optimized-LineageOS-15.1-Version6.zip 515b4c05b616d078396154c05ab37495534041dea4e2740c39a0a757d3229741
- Aroma-OptLineageOS-v1.zip 9af0d4387379337d6d136d31fd199273fa9cb7ef68f997fe44657b3925c07f77
- builds/release06/boot.img 86c3ed2c75b09357c85e9ba9315d7828b6f42072d32df27984fce577a8f1199a

ROM accepts jflte, jfltexx and i9505. AROMA Magisk 16.0 matches repository payload byte for byte.
Kernel 3.4.112-SIDEcore_2.17-only_for_BUFF+JDC-g621f014 built Sep 11 2018 with GCC 4.9.4. Matches pinned short ID. Embedded config retains 573/575 explicit side_jf_defconfig assignments. CONFIG_ANDROID_INTF_ALARM_DEV and CONFIG_SDFAT_SUPPORT_STLOG absent. Use extracted config as baseline. Android image page 2048, kernel 7407480 bytes, ramdisk 1260308. Command line requests permissive SELinux.

## Required behavior
Keep all stock operating points and default caps at boot and during normal use. OC requires explicit runtime opt-in via terminal or kernel manager, independently for CPU and GPU. Reset on reboot. Enforce caps before governor startup (performance default), across hotplug, policy changes and resume. Test before release. Never auto-enable OC.
Approved optional CPU targets are 1971, 2133, 2268 and 2349 MHz on the 27 MHz integer PLL grid.
GPU targets undecided. clock-8960.c has local fmax and PLL constraints. set_vdd_dig_8960 votes PM8921 S3 through RPM. No independent RPM frequency ceiling established.

