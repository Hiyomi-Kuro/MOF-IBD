<#
.SYNOPSIS
    Copy MOF_IBD into a relocatable folder for another Windows computer.

.DESCRIPTION
    Uses robocopy with /XJ (skip NTFS junctions) so the Codex-only node_modules junctions are
    never followed, then verifies the copy with check_portability.py. The result can be zipped
    or copied again; every maintained runtime path is resolved relative to the project root.

    Default copy: about 1.5 GB / 17k files, including .tmp and the legacy Cygwin toolchain.
    Use -SkipTmp to drop the recovery archive (~8 MB) and/or -ExcludeLegacyToolchain to drop
    the 825 MB compiler installation (Zeo++ itself keeps working; only rebuilding needs it).

.PARAMETER Destination
    Target folder on this or another local drive. Must be empty or absent unless -Force is used.
    Keep the path short (for example a folder named MOF_IBD near the drive root): longest current
    project path is ~202 characters.

.PARAMETER ExcludeLegacyToolchain
    Skip 07_科研代码/environments/legacy-cygwin-runtime (build-only, ~825 MB).

.PARAMETER SkipTmp
    Skip .tmp (recovery archive and temporary run output).

.PARAMETER Force
    Copy into an existing non-empty folder (robocopy merges; existing files may be overwritten).

.PARAMETER SkipVerify
    Do not run check_portability.py against the destination.

.EXAMPLE
    .\07_科研代码\scripts\copy_project.ps1 -Destination '<目标文件夹>'

.EXAMPLE
    .\07_科研代码\scripts\copy_project.ps1 -Destination '<目标文件夹>' -ExcludeLegacyToolchain -SkipTmp
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [Parameter(Mandatory = $true)]
    [string]$Destination,
    [switch]$ExcludeLegacyToolchain,
    [switch]$SkipTmp,
    [switch]$Force,
    [switch]$SkipVerify
)

$ErrorActionPreference = 'Stop'

$ScriptDir = $PSScriptRoot
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $ScriptDir)
$DestRoot = [System.IO.Path]::GetFullPath($Destination).TrimEnd('\')

if (-not (Test-Path -LiteralPath (Join-Path $ProjectRoot 'AGENTS.md'))) {
    throw "Source does not look like the MOF_IBD root: $ProjectRoot"
}
if ($DestRoot.TrimEnd('\') -eq $ProjectRoot.TrimEnd('\')) { throw 'Destination equals the source folder.' }
if ($DestRoot -match '^[A-Za-z]:$') { throw 'Choose a folder on the drive (for example a folder named MOF_IBD), not the drive root itself.' }
if ($DestRoot.StartsWith($ProjectRoot + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'Destination must not be inside the source folder.'
}
if ($ProjectRoot.StartsWith($DestRoot + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'Destination must not be a parent of the source folder.'
}

function Get-PortableStats {
    param([string]$Path, [string[]]$ExcludedPrefixes)
    $files = [long]0
    $bytes = [long]0
    $stack = [System.Collections.Generic.Stack[string]]::new()
    $stack.Push($Path)
    while ($stack.Count -gt 0) {
        $dir = $stack.Pop()
        foreach ($entry in [System.IO.Directory]::EnumerateFileSystemEntries($dir)) {
            $skip = $false
            foreach ($prefix in $ExcludedPrefixes) {
                if ($entry.StartsWith($prefix, [System.StringComparison]::OrdinalIgnoreCase)) { $skip = $true; break }
            }
            if ($skip) { continue }
            $attr = [System.IO.File]::GetAttributes($entry)
            if (($attr -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { continue }
            if (($attr -band [System.IO.FileAttributes]::Directory) -ne 0) { $stack.Push($entry) }
            else {
                $files++
                $bytes += ([System.IO.FileInfo]$entry).Length
            }
        }
    }
    [pscustomobject]@{ Files = $files; Bytes = $bytes }
}

$excluded = @()
if ($SkipTmp) { $excluded += (Join-Path $ProjectRoot '.tmp') }
if ($ExcludeLegacyToolchain) { $excluded += (Join-Path $ProjectRoot '07_科研代码\environments\legacy-cygwin-runtime') }
$excluded += @(
    (Join-Path $ProjectRoot 'node_modules'),
    (Join-Path $ProjectRoot '07_科研代码\scripts\stage5_artifact_build\node_modules')
)

$sourceStats = $null
try {
    $sourceStats = Get-PortableStats -Path $ProjectRoot -ExcludedPrefixes $excluded
    Write-Host ("Source payload: {0:N0} files, {1:N1} MB (junctions excluded)" -f $sourceStats.Files, ($sourceStats.Bytes / 1MB))
}
catch {
    Write-Warning "Could not enumerate the source payload (long paths?): $($_.Exception.Message). Continuing; robocopy itself supports long paths."
}

if (Test-Path -LiteralPath $DestRoot -PathType Leaf) {
    throw "Destination is an existing file, not a folder: $DestRoot"
}
if ((Test-Path -LiteralPath $DestRoot) -and -not $Force) {
    $existing = Get-ChildItem -LiteralPath $DestRoot -Force -ErrorAction SilentlyContinue
    if ($existing) {
        throw "Destination is not empty: $DestRoot. Use -Force to merge, or choose a new folder."
    }
}

if (-not $PSCmdlet.ShouldProcess($DestRoot, 'robocopy MOF_IBD (/E /XJ)')) {
    Write-Host "WhatIf: would copy to $DestRoot"
    Write-Host ("WhatIf: robocopy exclusions: {0}" -f ($excluded -join '; '))
    return
}

$dateStamp = Get-Date -Format 'yyyy-MM-dd'
$timeStamp = Get-Date -Format 'HHmmssfff'
$logDir = Join-Path $ProjectRoot ".tmp\runs\$dateStamp"
New-Item -ItemType Directory -Path $logDir -Force -ErrorAction SilentlyContinue | Out-Null
$logPath = Join-Path $logDir ("copy_project_{0}.log" -f $timeStamp)

New-Item -ItemType Directory -Path $DestRoot -Force | Out-Null

$robocopyArgs = @(
    $ProjectRoot,
    $DestRoot,
    '/E', '/XJ', '/COPY:DAT', '/DCOPY:DAT',
    '/R:2', '/W:2',
    '/NFL', '/NDL', '/NP',
    "/LOG:$logPath"
)

$xd = @()
if ($SkipTmp) { $xd += (Join-Path $ProjectRoot '.tmp') }
if ($ExcludeLegacyToolchain) { $xd += (Join-Path $ProjectRoot '07_科研代码\environments\legacy-cygwin-runtime') }
if ($xd.Count -gt 0) {
    $robocopyArgs += '/XD'
    $robocopyArgs += $xd
}

Write-Host ("robocopy {0} -> {1}" -f $ProjectRoot, $DestRoot)
& robocopy @robocopyArgs | Out-Null
$robocopyExit = $LASTEXITCODE
if ($robocopyExit -ge 8) {
    throw "robocopy failed with exit code $robocopyExit; see log $logPath"
}
Write-Host "robocopy finished with exit code $robocopyExit (0-7 = success); log: $logPath"

$destStats = $null
try { $destStats = Get-PortableStats -Path $DestRoot -ExcludedPrefixes @() } catch { }
if ($destStats) {
    Write-Host ("Copy payload:   {0:N0} files, {1:N1} MB" -f $destStats.Files, ($destStats.Bytes / 1MB))
    if ($sourceStats -and $destStats.Files -ne $sourceStats.Files) {
        Write-Warning "File count differs from the source payload; inspect the robocopy log before using the copy."
    }
}

if (-not $SkipVerify) {
    $pythonCmd = Get-Command python -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $pythonCmd) {
        throw 'python was not found on PATH, so the copy cannot be verified. Install 64-bit Python 3.12 or re-run with -SkipVerify.'
    }
    $checker = Join-Path $DestRoot '07_科研代码\scripts\check_portability.py'
    if (-not (Test-Path -LiteralPath $checker)) {
        throw "Copy is missing check_portability.py: $checker"
    }
    Write-Host 'Verifying the copy ...'
    & $pythonCmd.Source $checker --root $DestRoot
    if ($LASTEXITCODE -ne 0) {
        throw "Portability check failed for $DestRoot (exit code $LASTEXITCODE)"
    }
}

Write-Host ''
Write-Host "Portable copy ready: $DestRoot"
Write-Host "Next on the target PC:"
Write-Host "  . .\07_科研代码\scripts\set_workspace_env.ps1"
Write-Host "  python .\07_科研代码\scripts\check_portability.py"
