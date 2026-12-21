#!/system/bin/sh
# S4OC3: measure the real Adreno 320 core clock from the hardware counter. Run as root.
# The gfx3d measure reads 0 while the clock is gated, so the GPU is held on its top
# level for the measurement and the previous settings are restored afterwards.
K=/sys/class/kgsl/kgsl-3d0
M=/sys/kernel/debug/clk/gfx3d_clk/measure
mount -t debugfs none /sys/kernel/debug 2>/dev/null
old_min=$(cat $K/min_pwrlevel); old_clk=$(cat $K/force_clk_on); old_rail=$(cat $K/force_rail_on)
echo "gpu_oc step: $(cat $K/gpu_oc)"
echo "levels: $(cat $K/gpu_available_frequencies)"
echo 1 > $K/force_rail_on
echo 1 > $K/force_clk_on
echo 0 > $K/min_pwrlevel
sleep 1
i=0
while [ $i -lt 5 ]; do
  echo "requested $(cat $K/gpuclk)  measured $(cat $M)"
  sleep 1
  i=$((i+1))
done
echo $old_min > $K/min_pwrlevel
echo $old_clk > $K/force_clk_on
echo $old_rail > $K/force_rail_on
echo "restored min_pwrlevel=$old_min force_clk_on=$old_clk force_rail_on=$old_rail"
