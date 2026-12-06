<#
.SYNOPSIS
    Configure the portable MOF_IBD Python environment for the current PowerShell session.

.DESCRIPTION
    Resolves every path from this script's own location, so the project keeps working after it
    is copied to another drive or computer. Dot-source it from the project root:

        . .\07_科研代码\scripts\set_workspace_env.ps1

    then run Python, unittest or the project scripts as usual:

        python .\07_科研代码\scripts\check_portability.py
        python -m unittest discover -s .\07_科研代码\tests -p 'test_*.py' -v

    The script only changes the current process environment (PYTHONPATH / MOF_IBD_ROOT); it does
    not install packages, edit the registry or modify project files.

.PARAMETER RunTests
    Run the full unittest suite after configuring the environment.

.PARAMETER Quiet
    Suppress the version banner.
#>
[CmdletBinding()]
param(
    [switch]$RunTests,
    [switch]$Quiet
)

$ErrorActionPreference = 'Stop'

$ScriptDir = $PSScriptRoot
if (-not $ScriptDir) { throw 'set_workspace_env.ps1 must be run from a file (not pasted text).' }
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $ScriptDir)

$WorkspaceDir = Join-Path $ProjectRoot '07_科研代码'
$VendorDir = Join-Path $WorkspaceDir 'environments\python-3.12.10-site-packages'
$SrcDir = Join-Path $WorkspaceDir 'src'
$ScriptsDir = Join-Path $WorkspaceDir 'scripts'
$TestsDir = Join-Path $WorkspaceDir 'tests'
$FixtureDir = Join-Path $TestsDir 'fixtures\zeopp_edi'

foreach ($path in @($WorkspaceDir, $VendorDir, $SrcDir, $ScriptsDir, $TestsDir, $FixtureDir)) {
    if (-not (Test-Path -LiteralPath $path)) {
        throw "Incomplete project copy: missing '$path'. Re-copy the project, including 07_科研代码/environments/ and 07_科研代码/tests/fixtures/zeopp_edi/."
    }
}

$python = Get-Command python -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $python) {
    throw 'python was not found on PATH. Install 64-bit Python 3.12 (winget install Python.Python.3.12) or add it to PATH.'
}

$versionText = ((& $python.Source --version 2>&1) -join ' ').Trim()
$bits = ((& $python.Source -c "import struct; print(struct.calcsize('P') * 8)" 2>&1) -join '').Trim()
if ($versionText -notmatch '3\.12\.') {
    throw "The pinned packages require 64-bit Python 3.12.x, but 'python' reports: $versionText"
}
if ($bits -ne '64') {
    throw "The pinned packages are 64-bit, but 'python' reports a $bits-bit interpreter."
}

$pythonPath = @($VendorDir, $SrcDir, $ScriptsDir, $FixtureDir) -join ';'
$env:MOF_IBD_ROOT = $ProjectRoot
$env:PYTHONPATH = $pythonPath
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'

if (-not $Quiet) {
    Write-Host "MOF_IBD root : $ProjectRoot"
    Write-Host "Python       : $($python.Source) ($versionText, $bits-bit)"
    Write-Host 'PYTHONPATH   :'
    $pythonPath.Split(';') | ForEach-Object { Write-Host "  $_" }
    Write-Host 'Environment configured. Run: python .\07_科研代码\scripts\check_portability.py'
}

if ($RunTests) {
    Push-Location -LiteralPath $ProjectRoot
    try {
        & $python.Source -m unittest discover -s (Join-Path $WorkspaceDir 'tests') -p 'test_*.py' -v
        if ($LASTEXITCODE -ne 0) { throw "unittest failed with exit code $LASTEXITCODE" }
    }
    finally {
        Pop-Location
    }
}
