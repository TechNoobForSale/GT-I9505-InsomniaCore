# Adreno 320 overclock: findings and plan

**Status:** implemented in [S4OC3](S4OC3.md) (switch `gpu_oc`, steps 487.5/500/512.5/525 MHz). Nothing in S4OC2 changes the GPU. Line numbers refer to JDCTeam/platform_kernel_samsung_jf `621f0149`.

## What the source says

**Clock sources.** `gfx3d_clk` (clock-8960.c:3630) is an M/N banked RCG on the multimedia mux. Its usable sources are PXO 27 MHz, PLL8 384 MHz (mux 2), PLL2 800 MHz (mux 1) and PLL15 (mux 3). In this kernel **PLL15 feeds nothing but the GPU**: the only frequency-table rows that use it are the gfx3d 450 MHz row (8064) and 500 MHz row (8930AB).

**PLL15 is programmed per SoC** in `reg_init` (clock-8960.c:6729 to 6776):

| SoC | L / M / N | PLL15 | gfx3d at /2 |
|---|---|---|---|
| APQ8064, APQ8064AA | 0x24 / 1 / 9 (the `pll15_config` default) | 975 MHz | 487.5 MHz |
| **APQ8064AB (GT-I9505)** | 0x21 / 1 / 3 | **900 MHz** | **450 MHz** |
| MSM8930AB (Adreno 305) | 0x25 / 0x25 / 0x3E7 | 1000 MHz | 500 MHz |

The static `.rate = 975000000` on `pll15_clk` is only metadata and is wrong on AB.

**Stock GPU levels on AB** (board-8064-gpu.c:227 and 285): 450 (PLL15 / 2), 320 (PLL2 × 2/5), 200 (PLL2 / 4), 128 (PLL8 / 3) and 27 MHz. The 450 MHz level uses the top bus vote, 4264 MB/s per GPU port.

**Voltage.** On 8064, `vdd_dig` is a voltage vote to the RPM for PM8921 S3 (`set_vdd_dig_8960`, clock-8960.c:384): LOW 0.945 V, NOMINAL 1.05 V, HIGH 1.15 V, capped at 1.15 V. `fmax_gfx3d_8064ab` allows 128 MHz at LOW, 325 at NOMINAL and 450 at HIGH. HIGH is also what the Krait L2 votes at its top level, so 1.15 V is the highest voltage any stock client asks for on this rail.

**No RPM clock clamp here.** Unlike the S5's MSM8974, the kernel programs the gfx3d RCG and PLL15 registers directly. The RPM only sets the voltage. So the S5 problem (the RPM silently clamping the GPU clock) does not exist on this chip. The S5 trick of giving the new frequency the highest stock voltage maps directly to putting the OC rate under `VDD_DIG_HIGH`.

**Fractional dividers.** Every stock gfx3d row uses M = 1 or 2. In dual-edge mode, M of 1 or 2 gives evenly spaced clock edges. Ratios such as 3/5 (480 MHz from PLL2) or 8/15 (480 from PLL15) would not, so the GPU would see some cycles shorter than the average rate implies. That is my reading of the M/N hardware, not a documented limit, but it matches the stock table's choices. Several public APQ8064 kernels add 533 MHz as PLL2 × 2/3. That keeps M = 2 but has an uneven duty cycle and is +18.5% at the same voltage. I don't recommend it as a first step.

**Public precedent.** A GitHub code search finds 39 public APQ8064 kernels with `F_GFX3D(487500000, pll15, 1, 2)`, PLL15 at its 975 MHz 8064 setting. Examples are faux123/mako (Nexus 4), faux123/htc-m7 and faux123/flo_nexus7 behind `CONFIG_GPU_OVERCLOCK`, plus showp1984/bricked-mako and DooMLoRD/android_kernel_sony_apq8064. Those chips run PLL15 at 975 MHz anyway, so their change was only a table row. On the AB, PLL15 must actually be reprogrammed.

**What other S4 kernels did.** The AKLU kernel for the S4 (ttimz1313/kernel_samsung_jf) advertises "GPU overclocked to 487 MHz" with GPU voltage control. Its source adds a 487.5 MHz PLL15 row but keeps PLL15 at 900 MHz on APQ8064AB. On an I9505 that row therefore still runs at 450 MHz: a fake overclock, like the S5's 600/657. Its `gpu_vdd_levels` edits the vdd_dig voltage table, but the board S3 limit stays at 1.15 V. faux123's HTC One kernel does the same for AB parts: PLL15 stays at 900 MHz unless the separate `GPU_OVERCLOCK_450` option is set. I found no public report of an APQ8064AB GPU really running above 450 MHz, and no kernel that raised the GPU rail above 1.15 V.

## Plan (implemented as S4OC3)

1. **Boot exactly stock.** PLL15 stays at 900 MHz and the top level stays at 450 MHz.
2. **Separate opt-in.** Add a new file, `/sys/class/kgsl/kgsl-3d0/gpu_oc`, independent of the CPU `oc_unlock`. It defaults to 0 and resets on reboot.
3. **Safe switch-over.** Writing 1 does the following, all under the kgsl device mutex:
   * Move the GPU to the 320 MHz level, which runs from PLL2.
   * Confirm that PLL15 is unused (refcount 0).
   * Reprogram PLL15's L/M/N and wait for lock.
   * Change the level-0 frequency, its gfx3d table row and `fmax[VDD_DIG_HIGH]` together.
   * Restore the previous level.
   Writing 0 reverses the same steps back to 900 MHz and 450.
4. **Step 1: 487.5 MHz (+8.3%).** This uses PLL15 at 975 MHz, the exact configuration APQ8064 and APQ8064AA use in this same source. **Step 2: 500 MHz (+11%)**, with PLL15 at 1000 MHz.
5. **Voltage.** The OC level rides on `VDD_DIG_HIGH` at 1.15 V, the highest stock vote. Nothing goes above stock voltage. AB parts are binned for 450 MHz at 1.15 V, so some chips may not hold 487.5.
6. **Thermal stays independent.** `max_gpuclk` (which SmartPack writes) also moves `thermal_pwrlevel`, as ChatGPT pointed out. The OC switch must not touch the thermal ceiling.
7. **Measure the real clock.** Use `/sys/kernel/debug/clk/gfx3d_clk/measure` (debugfs is enabled in the Release 06 config), as on the S5. Then benchmark with 3DMark Slingshot or GFXBench at 450 and at the OC level.

The main risk is the PLL transition code itself: a PLL reprogrammed while in use, or a lock wait that is too short, would hang the GPU. That is why the switch-over moves the GPU off PLL15 first and checks the refcount before touching the registers.
