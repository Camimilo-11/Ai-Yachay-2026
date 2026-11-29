[CmdletBinding()]
param(
    [string]$OutputDir,
    [string]$WorkspacesRoot,
    [switch]$FetchPublicSources,
    [string]$ReaCli = $env:REA_CLI
)

$ErrorActionPreference = 'Stop'
$launcher = (Get-Command py.exe -ErrorAction Stop).Source
$pilotArgs = @('-3.12', (Join-Path $PSScriptRoot 'pilot_v5.py'), 'prepare')
if ($OutputDir) { $pilotArgs += @('--pilot-dir', $OutputDir) }
if ($WorkspacesRoot) { $pilotArgs += @('--workspaces-root', $WorkspacesRoot) }
if ($FetchPublicSources) { $pilotArgs += '--fetch-public-sources' }
if ($ReaCli) { $pilotArgs += @('--rea-cli', $ReaCli) }

& $launcher @pilotArgs
if ($LASTEXITCODE -ne 0) { throw "Pilot preparation failed ($LASTEXITCODE)." }