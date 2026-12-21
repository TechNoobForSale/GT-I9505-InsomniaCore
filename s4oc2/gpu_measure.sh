#!/system/bin/sh
# S4OC3: sample the real Adreno 320 core clock. Run as root while a GPU benchmark runs.
mount -t debugfs none /sys/kernel/debug 2>/dev/null
echo "gpu_oc step: $(cat /sys/class/kgsl/kgsl-3d0/gpu_oc)"
echo "levels: $(cat /sys/class/kgsl/kgsl-3d0/gpu_available_frequencies)"
i=0
while [ $i -lt 30 ]; do
  echo "requested $(cat /sys/class/kgsl/kgsl-3d0/gpuclk)  measured $(cat /sys/kernel/debug/clk/gfx3d_clk/measure)"
  sleep 1
  i=$((i+1))
done
