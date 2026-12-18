#Requires -Version 5.1
<#
.SYNOPSIS
Kompilasi Recorder EA (mt5\MCLabRecorder.mq5) memakai metaeditor64.exe dan opsional memasang .ex5.

.DESCRIPTION
Mencari metaeditor64.exe di lokasi standar MetaTrader 5 (folder Program Files dan PATH; tanpa
pembacaan basis data sistem), menjalankan /compile dan /log, lalu memeriksa 0 error di log.
Dengan -Install, .ex5 disalin ke setiap folder %APPDATA%\MetaQuotes\Terminal\*\MQL5\Experts
yang ada (juga tanpa pembacaan basis data sistem).

Panduan manual MetaEditor:
  1. Buka MetaEditor dari terminal MT5 (F4), buka mt5\MCLabRecorder.mq5.
  2. Tekan Compile (F7); pastikan panel Errors menunjukkan 0 error.
  3. Salin MCLabRecorder.ex5 ke <Data Folder>\MQL5\Experts lalu restart terminal atau Refresh.
  4. Pasang EA pada satu chart; tidak ada order yang dikirim.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\compile_ea.ps1
  powershell -ExecutionPolicy Bypass -File scripts\compile_ea.ps1 -Install
#>
[CmdletBinding()]
param(
    [string]$Source = (Join-Path (Split-Path -Parent $PSScriptRoot) "mt5\MCLabRecorder.mq5"),
    [string]$LogPath = "",
    [switch]$Install
)

$ErrorActionPreference = "Stop"

function Find-MetaEditor {
    $candidates = New-Object System.Collections.Generic.List[string]

    foreach ($root in @($env:ProgramFiles, ${env:ProgramFiles(x86)})) {
        if (-not $root) { continue }
        $candidates.Add((Join-Path $root "MetaTrader 5\metaeditor64.exe"))
        if (Test-Path -LiteralPath $root) {
            Get-ChildItem -LiteralPath $root -Directory -ErrorAction SilentlyContinue |
                Where-Object { $_.Name -like "*MetaTrader*" } |
                ForEach-Object {
                    $candidates.Add((Join-Path $_.FullName "metaeditor64.exe"))
                }
        }
    }

    $onPath = Get-Command "metaeditor64.exe" -ErrorAction SilentlyContinue
    if ($onPath) { $candidates.Add($onPath.Source) }

    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            return $candidate
        }
    }
    return $null
}

$metaeditor = Find-MetaEditor
if (-not $metaeditor) {
    throw "metaeditor64.exe tidak ditemukan di lokasi standar MetaTrader 5. Pasang MT5 atau kompilasi manual lewat MetaEditor (F7)."
}
Write-Host "MetaEditor: $metaeditor"

$sourcePath = [System.IO.Path]::GetFullPath($Source)
if (-not (Test-Path -LiteralPath $sourcePath -PathType Leaf)) {
    throw "Sumber MQL5 tidak ditemukan: $sourcePath"
}
if (-not $LogPath) {
    $LogPath = [System.IO.Path]::ChangeExtension($sourcePath, ".compile.log")
}
$logFull = [System.IO.Path]::GetFullPath($LogPath)
if (Test-Path -LiteralPath $logFull) {
    Remove-Item -LiteralPath $logFull -Force
}

$compileArg = "/compile:$sourcePath"
$logArg = "/log:$logFull"
Write-Host "Menjalankan: `"$metaeditor`" $compileArg $logArg"
$proc = Start-Process -FilePath $metaeditor -ArgumentList @($compileArg, $logArg) -Wait -PassThru -NoNewWindow

if (-not (Test-Path -LiteralPath $logFull -PathType Leaf)) {
    throw "Log kompilasi tidak dibuat: $logFull"
}
$logText = [System.IO.File]::ReadAllText($logFull)
if ($logText) { Write-Host $logText }

$errorMatch = [regex]::Match($logText, "(\d+)\s+error", [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
if (-not $errorMatch.Success) {
    throw "Ringkasan jumlah error tidak ditemukan di log kompilasi: $logFull"
}
$errorCount = [int]$errorMatch.Groups[1].Value
if ($errorCount -gt 0) {
    throw "Kompilasi gagal: $errorCount error (log: $logFull)"
}
Write-Host "Kompilasi selesai: 0 error (exit code MetaEditor: $($proc.ExitCode))."

$ex5Path = [System.IO.Path]::ChangeExtension($sourcePath, ".ex5")
if (-not (Test-Path -LiteralPath $ex5Path -PathType Leaf)) {
    throw "Berkas .ex5 tidak dihasilkan: $ex5Path"
}
Write-Host "Output: $ex5Path"

if ($Install) {
    $terminalRoot = Join-Path $env:APPDATA "MetaQuotes\Terminal"
    if (-not (Test-Path -LiteralPath $terminalRoot -PathType Container)) {
        throw "Folder terminal tidak ditemukan: $terminalRoot"
    }
    $targets = @(
        Get-ChildItem -LiteralPath $terminalRoot -Directory -ErrorAction SilentlyContinue |
            Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName "MQL5\Experts") -PathType Container }
    )
    if ($targets.Count -eq 0) {
        throw "Tidak ada folder MQL5\Experts di bawah: $terminalRoot"
    }
    $leaf = Split-Path -Leaf $ex5Path
    foreach ($target in $targets) {
        $dest = Join-Path $target.FullName "MQL5\Experts\$leaf"
        Copy-Item -LiteralPath $ex5Path -Destination $dest -Force
        Write-Host "Terpasang: $dest"
    }
}
