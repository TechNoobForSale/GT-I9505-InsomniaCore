# GT-I9505 boot freeze investigation

**Do not flash either OC1 image.** The combined CPU95 image froze twice during Android startup. The kernel-only image shares the same CPU authorization defect. We have yet to test an otherwise unchanged local Release 06 rebuild on this phone.

The defect is reproducible in the code. A privileged service can restore the advertised maximum and silently authorize an overclock. We have no record showing a CPU reached 2349 MHz on either failed boot. Keep that distinction when interpreting the evidence.

## What the two previous-boot logs tell us

| Event, seconds since kernel boot | First | Second |
|---|---:|---:|
| F2FS already mounted for data when the ext4 alternative is skipped | 17.93 | 11.17 |
| First group of failed writes to cpu0–3 online | 19.16 | 12.56 |
| init reports a missing dedicated SELinux domain for thermald | 19.31 | 12.71 |
| Second group of failed writes to cpu0–3 online | 19.87 | 13.23 |
| Sensor hub offset saved | 27.62 | 20.69 |
| Last timestamp in persistent console | 29.97 | 20.69 |

* Both logs reach Android services. No recorded panic, call trace, watchdog attribution, CPU rate change or `msm_thermal: Limiting cpu` line. The SELinux line is a startup marker. The final timestamp is the last saved message, with no guarantee it marks the freeze.
* The first log includes disappearing CPU3 sysfs files during relabeling and ends with display tuning. The second lacks that sequence. Both contain ES325 errors followed by more activity. There is no common last instruction or confirmed cause in those messages.
* The trailing `No errors detected` refers to persistent RAM error correction. See `drivers/staging/android/{ram_console,persistent_ram}.c`. The console filters messages in `kernel/printk.c:_call_console_drivers`. Even the informational CPU frequency count printed by the Krait driver is missing. Both images contain the format strings. Absence of the thermal message provides no positive evidence of mitigation and cannot exclude it. There are no sensor samples to establish temperature.
* A live sample around 21.5 s on the second attempt identified s4oc1, boot animation and thermald running, boot completion unset and 19 available frequencies. The policy maximum read was denied. An available-frequency list cannot establish residency, governor, voltage or actual rate.

## Identity and build

The reference is the Magisk 16 TWRP Boot backup with the original JDCTeam Release 06 kernel. The failed artifact is `S4OC1-CPU95-Magisk16.img`. Kernel, ROM and app revisions are pinned in [sources.lock](sources.lock), [RELEASE06.md](RELEASE06.md) and [MANAGERS.md](MANAGERS.md).

| Check | Result |
|---|---|
| Kernel source | JDCTeam opt-cm-15.1, `621f0149bd7277fe4ddc68bb2d13befc18589cc8`, consistent with the original banner |
| Kernel payloads, SHA-256 prefixes | Release 06 `70ada12e4f31`, OC1 `9868cafb1286`. The latter matches the saved local zImage |
| Embedded IKCONFIG | Byte-identical, SHA-256 `62c9332f63979076d6795effd2151d07774d682bdda158f22450143703f2ad6e` |
| PVS2 speed bin 2 | All 15 original 36-byte records match. Four additional entries before the terminator |
| Ramdisk | One edited file `init.qcom.rc`, one new file `s4oc-thermal95.conf`. Other archived records, including Magisk, match |
| Compressed kallsyms | 45,337 vs 45,373 symbols. Among 35,892 unique shared text names, 13 distances to the next symbol differ |

Symbol spacing includes padding, aliases and section boundaries. It does not prove identical code. Both banners report the same GCC 4.9.4 family. The toolchain's default linker is gold 1.11. The OC1 build script and WSL `.vmlinux.cmd` explicitly selected the same toolchain's GNU ld.bfd. Stock `asm_do_IRQ` is at 0xc0102a40, OC1 at 0xc0100000. Stock exports `_GLOBAL_OFFSET_TABLE_` at 0xc0102a34. OC1's ELF places `.got.plt` at 0xc0fb4820. Linkage is a real uncontrolled difference. There is no evidence it caused the freeze.

Reproduce the comparison offline with local artifacts. This reads both Boot images and checks their Android image IDs. It does not build, repack, connect or flash.

```sh
python3 -B build-scripts/audit.py backups/lineage/ogboot/boot.emmc.win builds/S4OC1-CPU95-Magisk16.img
```

## From boot to CPU policy

Source paths below refer to the [pinned kernel](https://github.com/JDCTeam/platform_kernel_samsung_jf/tree/621f0149bd7277fe4ddc68bb2d13befc18589cc8) plus [the OC1 patch](cpu.patch). Init line numbers refer to the rooted original ramdisk.

1. `CONFIG_MACH_JF_EUR` selects `arch/arm/mach-msm/board-jf_eur.c`. It registers the APQ8064 clock device, four SAW regulators and TSENS with the board thermal data. The presence of 8960 objects does not select their CPU table. The boot configuration disables loadable kernel modules and MSM DCVS.
2. `acpuclock-8064.c` and `acpuclock-krait.c:select_freq_plan` choose a table using fused speed/PVS bins. The phone's original voltage table matches [2][2]. The code first matches the current mux and PLL state, falling back to the lowest usable level. CPUFreq then registers the scaling rows. With low clocks off there are 35 slots including a terminator. CPUFreq stats allocate by count. The 19 rows fit both paths.
3. `drivers/cpufreq/freq_table.c` derives hardware and policy maxima from the visible table. OC1's `msm_cpufreq_init` caps policy at 1890 MHz before the default performance governor starts. It leaves the hardware maximum at 2349. `drivers/cpufreq/cpufreq.c:store_scaling_max_freq` treats an exact privileged OC request as authorization, and `__cpufreq_set_policy` uses that per-CPU authorization after notifier adjustments.
4. `init.rc` loads the root `init.qcom.rc`, which imports `init.qcom.power.rc`. The extra missing vendor init import in the log is a different file. At `late-fs` (line 165) the power script requests performance and sets both bounds to 1890 MHz. At `on boot` (162–163) it triggers `enable-low-power` (79–161), which requests interactive, 384–1890 MHz and a 1026 MHz input boost, alongside power collapse and core control changes. Boot completion (213 onward) repeats interactive and stock bounds. Requests can fail. The exact governor at the freeze is unknown.
5. The Spectrum scripts request 1566 or 1890 MHz maxima. The power script requests 1890. Qualcomm mpdecision is disabled in init. IntelliPlug is active by default. Its screen-off limit path returns early with the default UINT_MAX. The two missing legacy boost parameters in both logs do not establish failure of the supported boost interfaces.
6. In `arch/arm/mach-msm/cpufreq.c`, the target path selects a policy-compatible table index, queues work on the target CPU and waits. The worker applies driver limits and the OC1 policy cap, then calls `acpuclk_set_rate` on this device. The worker checks an index again but passes the numeric rate to Krait. Any future cap must resolve to a valid row. Interactive chooses by load within policy. Performance asks for the policy maximum.

## What the Qualcomm daemon actually does

I inspected the Release 06 system partition from the ZIP. `/system/vendor/bin/thermald` is a 59,996-byte ARM ELF, SHA-256 `e402a7e415af679e151cb81b2208714c06b2f0848b5aa6a05bb4560ec804b04b`. This is static analysis of the shipped binary. The installed executable was not independently hashed during the failure. The following are Thumb code offsets in that ELF, reproducible with the pinned ARM objdump using `-d -Mforce-thumb`. The data paths matter more than the embedded text strings.

| Offsets | Behavior |
|---|---|
| 0x1ad8, 0x1b14, 0x1b2a–0x1b3e | After loading configuration, initializes CPU handling, then attempts to write `N` to `/sys/module/msm_thermal/parameters/enabled` before monitoring |
| 0x381a–0x38dc | Reads per-CPU `cpuinfo_max_freq` into a cache, initializes request slots and creates the hotplug thread at 0x3368 |
| 0x348a–0x34ce, 0x352e–0x35cc | Validates an online uevent, gets the cached maximum or reads it if missing, and initializes an unset desired limit from it |
| 0x35cc–0x3634 | Reads `scaling_max_freq`. On mismatch, calls 0x3214 with the CPU and desired limit |
| 0x3968–0x3a18 | Aggregates up to 15 **requesters** per CPU. Starts from the cached maximum and takes lower positive limits. Clearing the last lower limit can restore the cached value via the same writer |
| 0x3214–0x32e2, 0x4378, 0x43bc, 0x434c | Reads the minimum, lowers it if necessary, formats the requested kHz, and writes the maximum via open/write. The helper at 0x4378 reads via fopen/fgets |

The daemon runs as root in class main (`init.qcom.rc:496`). If it holds CAP_SYS_ADMIN, sees 2349000, and restores that value successfully, OC1 interprets a routine service action as consent. A root service declaration alone does not establish its effective capabilities or a successful write. Startup caching alone does not cause a write.

A further qualification matters. `drivers/base/cpu.c:store_online` emits KOBJ_ONLINE only after successful sysfs online operations. IntelliPlug calls `cpu_up()` directly. In this tree that path issues kernel notifiers, and CPUFreq can issue KOBJ_ADD. Neither is equivalent to the daemon's online message. The logged failed online writes cannot establish this trigger. A thermal limit clearing is a separate possible trigger. No evidence selects either path during the freezes.

## Why the lock must cover more than one sysfs file

* Generic CPUFreq saves the user's governor, minimum and maximum on removal and restores them on re-add (`drivers/cpufreq/cpufreq.c:852–877,1257–1261`). The OC1 hotplug clamp only covers Krait's saved rate. Its per-CPU authorization survives offline/online. A failed store can also leave a changed user policy because the macro updates it before policy commit, while OC1 rolls back just the authorization.
* `pm-8x60.c:600–619` saves and restores a rate directly for power collapse with SETRATE_PC. This does not invent an OC rate. It does mean revocation must account for saved rates and in-flight work. The restore runs in atomic context and cannot simply add a sleeping regulator operation.
* `CONFIG_SCHED_FREQ_INPUT` is enabled. `kernel/sched/core.c:1582–1588,7583–7595` uses the hardware maximum for load scaling. It special-cases a constrained CPU at its policy maximum, but scaling below that maximum can change. The global maximum is accumulated with max(). Hiding only the sysfs text leaves scheduler state changed.
* SmartPack revision `c886fc8` checks `/sys/kernel/msm_cpufreq_limit/cpufreq_limit` and may raise it before writing per-core maxima. `CPUFreq.java:458–486` also writes **1** to a per-core `cpufreq/enable_oc` node whenever setting a maximum if that node exists. Using that name for consent would let an ordinary stock policy edit unlock OC. A separate, explicitly selected control must default off and must never be enabled by ordinary maximum writes.
* `arch/arm/mach-msm/cpufreq_limit.c` initializes its displayed limit to 1890 MHz. Writes call the same `msm_cpufreq_set_freq_limits` used by the kernel thermal worker. The displayed value is not proof of enforcement. The shared driver slot means later writers can overwrite previous limits.

## Thermal handoff and confirmed table regression

`board-jf_eur.c:3263` sets sensor 7, 250 ms polling, 70°C frequency threshold, 80°C core threshold, 10°C hysteresis, step 2 and core mask 0xe. `drivers/thermal/msm_thermal.c` starts with polling and core control enabled. Each qualifying sample takes two entries off an index initialized to the end of the registered CPUFreq table. For a sustained hot signal with no other constraints, the **requested driver ceilings** are as follows.

| Qualifying sample | Release 06 (MHz) | OC1 (MHz) |
|---|---:|---:|
| 1 | 1674 | 2133 |
| 2 | 1458 | 1890 |
| 3 | 1242 | 1674 |

At a 1890 MHz policy cap this delays the first sub-stock ceiling by two polling intervals, nominally 500 ms. A ceiling above 1890 does not command an overclock. This is a regression even with OC unused. It requires the worker to be active and hot. It has no demonstrated causal link to the freezes.

The earlier rooted stock observation was `enabled=N`, `core_control/enabled=1`, with thermald running. The vendor startup path above explains this combination. The core-control switch alone does not run the polling loop. Disabling polling cancels work and clears its frequency limit. The kernel defaults matter early and during fallback. Editing the board threshold alone cannot establish the normal Android thermal policy.

The original vendor files match the ROM and one another (SHA-256 prefix `f44722e47818`). TSENS 7–10 request 1890 MHz at 70°C, 1674 at 85°C, 1350 at 90°C, then 1026 at 95°C with two-second sampling. The first request equals the stock cap. Sensor 7 also requests battery actions. There are separate PMIC and shutdown actions.

OC1-CPU95 attempted two bind mounts after `mount_all`. The ADB shell saw the new ramdisk file (`d4202bc0636f`) and original content at both vendor paths. We did not prove the view in the running daemon's mount namespace or the configuration it parsed. The 95°C behavior is unverified. Keep all thermal protections intact while isolating the failure. Removing thermald would change policy ownership, hotplug handling and charging responses together.

## Krait clocks, voltage and GPU

`acpuclock-8064.c` assigns a 25 mV boost for this bin. The nominal values below assume boost enabled, no offset, no table edits and an ordinary CPUFreq transition. `acpuclock-krait.c` uses a separate offset named `mclk`. Its voltage table reports base values. A configured request cannot establish measured voltage or stability.

| MHz | HFPLL L | Base µV | Calculated request µV |
|---:|---:|---:|---:|
| 1890 | 70 | 1212500 | 1237500 |
| 1971 | 73 | 1225000 | 1250000 |
| 2133 | 79 | 1250000 | 1275000 |
| 2268 | 84 | 1262500 | 1287500 |
| 2349 | 87 | 1275000 | 1300000 |

* The direct HFPLL rows use 27 MHz increments. The 8064AB probe sets the nominal digital threshold to L=74. L=79 and above request the higher PLL digital class. At L2 index 14 the existing table already requests 1.15 V digital and memory, with L2 at 1134 MHz and bandwidth index 5. Krait takes the maximum of the digital votes. The selected PLL data uses a fixed lock delay without a lock-status read.
* The board wires core 0/1 to PM8921 S5/S6 and 2/3 to PM8821 S0/S1. `board-8064-regulator.c:729–739` and the clock driver specify 600000–1300000 µV. `saw-regulator.c` uses 12500 µV steps in this range. The voltage editor's 1450000 µV clamp exceeds those constraints. Raising a software ceiling cannot establish a reliable hardware operating range. The top OC1 request is at the configured maximum. Keep the existing ceiling and voltage defaults for diagnosis.
* `board-8064-gpu.c` selects 450/320/200/128 MHz with a 27 MHz low-power entry. APQ8064AB programs PLL15 to 900 MHz and divides by two for the top level (`clock-8960.c:3535,6754–6759`). The 975 MHz metadata and another chip's 500 MHz row are misleading. The linked KGSL code is in `drivers/gpu/msm2`. RPM digital voltage voting and a local graphics clock ceiling are distinct. There is no demonstrated RPM frequency lock or GPU patch in OC1.

## Isolation order

1. Keep the known-good rooted backup private and leave recovery to the owner. Preserve the two logs. Do not retry OC1, rename thermald or change the data filesystem.
2. Establish a clean-source control with the default linker, exact config and original compressed Magisk ramdisk. Compare symbols, layout, CPU rows and boot header before proposing any device test. A logging-only derivative is a separate control.
3. For diagnostics, capture writer, PID, CPU, requested value, return code, active governor and applied limits. Correlate with transition attempts and completions, hotplug, temperature and daemon activity. Rate-limit logs and verify that the chosen level reaches the persistent console. A policy write and a completed hardware transition are different events.
4. Only after a stable stock control, test a locked implementation. Keep the stock table visible internally and externally while locked. Reject or constrain higher requests before saving policy. Account for the limiter, governor, boosts, thermal indexing, scheduler, CPU removal, suspend and reset. Keep user intent and thermal limits separate. A daemon's cached maximum can survive an unlock or relock, so clipping its writes remains necessary.
5. Exercise a single optional step in isolation only after the locked path passes. Do not combine a new clock, voltage change, delayed thermal intervention, and GPU changes in the first test. SmartPack file recognition alone cannot prove apply, readback or persistence behavior.
