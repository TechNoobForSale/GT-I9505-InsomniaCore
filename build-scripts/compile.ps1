$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$python=(Get-Command python.exe).Source
$bundled="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
if(Test-Path $bundled){$python=$bundled}
& $python mk.py
if($LASTEXITCODE){throw 'initramfs generation failed'}
& ./qemu/qemu-system-x86_64.exe -L qemu/share -accel tcg,thread=multi -cpu max -smp 6 -m 5632 -nodefaults -display none -nic none -serial file:matching.log -kernel vmlinuz -initrd matching.cpio -append 'console=ttyS0 quiet panic=1 nokaslr' -no-reboot
if($LASTEXITCODE){throw 'VM failed'}
& $python recover.py matching
if($LASTEXITCODE){throw 'No valid zImage. Inspect matching.log'}
