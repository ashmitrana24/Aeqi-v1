<#
.SYNOPSIS
  Ask for the email settings, save them on the server, restart the API and send a test email.
.DESCRIPTION
  The password goes to the server through the encrypted SSH connection. It is not shown,
  not saved on this computer and not written to any log.
#>
param(
    [string]$Server = "azureuser@20.40.51.162",
    [string]$Key = "$HOME\.ssh\aeqi_key.pem"
)
$ErrorActionPreference = "Stop"
$OutputEncoding = New-Object System.Text.ASCIIEncoding
$ssh = @("-i", $Key, "-o", "BatchMode=yes", "-o", "ConnectTimeout=20")

function Read-Email([string]$Question) {
    while ($true) {
        $answer = (Read-Host $Question).Trim()
        if ($answer -match '^[^@\s'']+@[^@\s'']+\.[^@\s'']+$') { return $answer }
        Write-Host "That does not look like an email address. Try again." -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "Aeqi email setup" -ForegroundColor Cyan
Write-Host "Three questions, then everything else is automatic."
Write-Host ""

$admin = Read-Email "1. Your own email (this account becomes the admin)"
$sender = Read-Email "2. Gmail address that Aeqi sends emails from"
Write-Host ""
Write-Host "3. The 16-letter Gmail App Password for $sender (not your normal Gmail password)."
Write-Host "   Create one at https://myaccount.google.com/apppasswords"
Write-Host "   Nothing appears while you type or paste. That is normal. Right-click pastes."
while ($true) {
    $secure = Read-Host "   App Password" -AsSecureString
    $plain = (New-Object System.Net.NetworkCredential("", $secure)).Password -replace '\s', ''
    if ($plain -match '^[A-Za-z]{16}$') { break }
    Write-Host "   An App Password has exactly 16 letters. Try again." -ForegroundColor Yellow
}

$json = @{
    ADMIN_EMAILS = $admin; MAIL_BACKEND = "smtp"; SMTP_HOST = "smtp.gmail.com"; SMTP_PORT = "587"
    SMTP_USERNAME = $sender; SMTP_PASSWORD = $plain; SMTP_FROM_EMAIL = $sender
} | ConvertTo-Json -Compress

Write-Host ""
Write-Host "Saving on the server..."
$json | & ssh @ssh $Server "python3 ~/aeqi/scripts/server_set_email.py"
$saved = $LASTEXITCODE
$plain = $null; $json = $null
if ($saved -ne 0) { Write-Host "Could not save the settings. Tell Claude what this window says." -ForegroundColor Red; return }

Write-Host "Restarting the API (up to a minute)..."
$dc = "sudo docker compose -f docker-compose.yml -f docker-compose.prod.yml"
& ssh @ssh $Server "cd ~/aeqi && $dc up -d --wait --wait-timeout 90 api >/tmp/aeqi_up.log 2>&1"
if ($LASTEXITCODE -ne 0) { Write-Host "The API did not start. Tell Claude: API did not start." -ForegroundColor Red; return }

Write-Host "Sending a test email to $admin..."
& ssh @ssh $Server "cd ~/aeqi && $dc exec -T api python -m clauseguard.mail.send_test --to '$admin'"
if ($LASTEXITCODE -ne 0) {
    Write-Host "The test email failed. The App Password is probably wrong. Run this again or tell Claude." -ForegroundColor Red
    return
}
Write-Host ""
Write-Host "Done. Check the inbox and the Spam folder of $admin, then tell Claude: done." -ForegroundColor Green
