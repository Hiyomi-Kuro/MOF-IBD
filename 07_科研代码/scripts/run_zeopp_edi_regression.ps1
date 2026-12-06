param(
    [string]$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
)

$ErrorActionPreference = 'Stop'
$binary = Join-Path $ProjectRoot '07_科研代码\environments\zeopp-lsmo-cygwin\runtime\network.exe'
$runtime = Join-Path $ProjectRoot '07_科研代码\environments\zeopp-lsmo-cygwin\runtime'
$fixtures = Join-Path $ProjectRoot '07_科研代码\tests\fixtures\zeopp_edi'
$verifier = Join-Path $ProjectRoot '07_科研代码\scripts\verify_zeopp_reference.py'
$dateTag = Get-Date -Format 'yyyyMMdd_HHmmss_fff'
$workdir = Join-Path $ProjectRoot "07_科研代码\logs\runs\$(Get-Date -Format 'yyyy-MM-dd')\zeopp_edi_regression_$dateTag"
New-Item -ItemType Directory -Path (Split-Path -Parent $workdir) -Force | Out-Null

python $verifier --binary $binary --cygwin-bin $runtime --tests-dir $fixtures --workdir $workdir
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}
exit 0
