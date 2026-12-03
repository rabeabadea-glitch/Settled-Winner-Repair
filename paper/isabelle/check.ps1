# Check all Isabelle theories in this folder with the Isabelle2026 install in C:\Isabelle2026.
$isa = "C:\Isabelle2026"
$env:HOME = "$env:HOMEDRIVE$env:HOMEPATH"
$env:PATH = "$isa\bin;$env:PATH"
$env:LANG = "en_US.UTF-8"
$drive = $PSScriptRoot.Substring(0, 1).ToLower()
$cyg = "/cygdrive/$drive" + ($PSScriptRoot.Substring(2) -replace '\\', '/')
& "$isa\contrib\cygwin\bin\bash.exe" --login -c "bash '$cyg/check.sh'"
