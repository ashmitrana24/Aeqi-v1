<#
.SYNOPSIS
  Start the Aeqi beta: an HTTPS quick tunnel plus the Docker stack behind it.
.DESCRIPTION
  1. Starts a Cloudflare quick tunnel to the web app (http://localhost:3000).
  2. Reads the tunnel's https URL and starts the stack with it as PUBLIC_BASE_URL.
  3. Waits until the API health check passes, then prints the URL to share.
  Stop everything with scripts/beta_stop.ps1.
#>
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$state = Join-Path $root ".beta"
New-Item -ItemType Directory -Force $state | Out-Null

if (-not (Test-Path ".env")) { throw "Missing .env (copy .env.example and fill it in first)." }
if (-not (Get-Command cloudflared -ErrorAction SilentlyContinue)) {
    throw "cloudflared not found. Install it with: winget install --id Cloudflare.cloudflared"
}

# 1. Tunnel
$log = Join-Path $state "tunnel.log"
Remove-Item $log -ErrorAction SilentlyContinue
$tunnel = Start-Process cloudflared -ArgumentList "tunnel", "--no-autoupdate", "--url", "http://localhost:3000" `
    -RedirectStandardError $log -WindowStyle Hidden -PassThru
Set-Content (Join-Path $state "tunnel.pid") $tunnel.Id

$url = $null
foreach ($i in 1..30) {
    Start-Sleep 1
    if (Test-Path $log) {
        $m = Select-String -Path $log -Pattern "https://[a-z0-9-]+\.trycloudflare\.com" | Select-Object -First 1
        if ($m) { $url = $m.Matches[0].Value; break }
    }
}
if (-not $url) {
    Stop-Process -Id $tunnel.Id -ErrorAction SilentlyContinue
    throw "Tunnel did not report a URL within 30 s. See $log"
}

# 2. Stack
$env:PUBLIC_BASE_URL = $url
docker compose -f docker-compose.yml -f docker-compose.beta.yml up -d --build
if ($LASTEXITCODE -ne 0) { throw "docker compose failed." }

# 3. Health
foreach ($i in 1..60) {
    try {
        if ((Invoke-WebRequest "http://localhost:8000/healthz" -UseBasicParsing -TimeoutSec 2).StatusCode -eq 200) {
            Write-Host ""
            Write-Host "Aeqi beta is up at: $url" -ForegroundColor Green
            Write-Host "Create invite codes as an admin, then share: $url/login?mode=signup&invite=CODE"
            return
        }
    } catch { Start-Sleep 2 }
}
throw "API did not become healthy. Check: docker compose logs api"
