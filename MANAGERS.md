# Kernel manager compatibility
SmartPack Kernel Manager is the sole supported target. Keep apply-on-boot off during testing.
 
Source review of SmartPack/SmartPack-Kernel-Manager c886fc8eae90e74fcc6784813be28feca5b54080 identified these interfaces.

- /sys/devices/system/cpu/cpu%d/cpufreq/scaling_max_freq (kHz)
- /sys/devices/system/cpu/cpufreq/vdd_table/vdd_levels (frequency in kHz, voltage in microvolts, colon separated)
- /sys/class/kgsl/kgsl-3d0/gpu_available_frequencies (Hz)
- /sys/class/kgsl/kgsl-3d0/max_gpuclk (Hz)

Test actual app detection, readback and stock defaults after reboot, suspend and CPU hotplug before release. Path matches alone do not demonstrate functional compatibility. Avoid changes to existing units, semantics and formatting.
