<#
.SYNOPSIS
  Stop the Aeqi beta: the quick tunnel started by beta_start.ps1 and the containers.
  Data (database, uploads) is kept in the Docker volumes.
#>
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$pidFile = Join-Path $root ".beta\tunnel.pid"

if (Test-Path $pidFile) {
    $tunnelPid = [int](Get-Content $pidFile)
    $proc = Get-Process -Id $tunnelPid -ErrorAction SilentlyContinue
    if ($proc -and $proc.ProcessName -eq "cloudflared") { Stop-Process -Id $tunnelPid }
    Remove-Item $pidFile
}

$env:PUBLIC_BASE_URL = "stopped"  # satisfies the overlay's required variable
docker compose -f docker-compose.yml -f docker-compose.beta.yml stop
Write-Host "Aeqi beta stopped. Data is kept; start again with scripts/beta_start.ps1."
