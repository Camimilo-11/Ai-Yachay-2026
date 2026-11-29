[CmdletBinding()]
param(
    [string]$PilotDir,
    [ValidateSet('Both', 'Control', 'Rea')]
    [string]$Arm = 'Both',
    [string]$Model = 'gpt-6.2-sol',
    [ValidateSet('low', 'medium', 'high', 'xhigh')]
    [string]$Effort = 'high',
    [string]$RunName,
    [switch]$Run
)

$ErrorActionPreference = 'Stop'
$launcher = (Get-Command py.exe -ErrorAction Stop).Source
$pilotArgs = @(
    '-3.12', (Join-Path $PSScriptRoot 'pilot_v5.py'), 'run',
    '--arm', $Arm.ToLowerInvariant(), '--model', $Model, '--effort', $Effort
)
if ($PilotDir) { $pilotArgs += @('--pilot-dir', $PilotDir) }
if ($RunName) { $pilotArgs += @('--run-name', $RunName) }
if ($Run) { $pilotArgs += '--execute' }

& $launcher @pilotArgs
if ($LASTEXITCODE -ne 0) { throw "Pilot stopped ($LASTEXITCODE). See the error above." }