param(
    [switch]$Clean
)

$ErrorActionPreference = 'Stop'

if ($Clean) {
    if (Test-Path build) { Remove-Item -Recurse -Force build }
    if (Test-Path dist) { Remove-Item -Recurse -Force dist }
}

python -m PyInstaller --noconfirm build_exe.spec
