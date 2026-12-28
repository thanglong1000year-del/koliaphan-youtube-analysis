# Prompts for Webshare proxy credentials without echoing them, then runs
# fetch_transcripts.py for the full video list (no --limit).
#
# Usage (from the repo root, in PowerShell):
#   .\scripts\run_full_transcripts.ps1

$username = Read-Host "Webshare proxy username"
$securePassword = Read-Host "Webshare proxy password" -AsSecureString
$bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($securePassword)
try {
    $password = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)
} finally {
    [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
}

$env:WEBSHARE_PROXY_USERNAME = $username
$env:WEBSHARE_PROXY_PASSWORD = $password

python scripts\fetch_transcripts.py metadata\videos.csv --out-dir transcripts --langs vi,en --sleep 4 --retries 5 --retry-wait 8 --exclude-tabs streams

$env:WEBSHARE_PROXY_USERNAME = $null
$env:WEBSHARE_PROXY_PASSWORD = $null
