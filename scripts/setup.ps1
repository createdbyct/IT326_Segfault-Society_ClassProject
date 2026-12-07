# One-time setup for Windows. Run from the project root in PowerShell: .\rmc-start.ps1 setup
# Use .\rmc-start.ps1 setup --reset-db to re-enter the Neon connection string.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

# --- Check prerequisites ---
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
  Write-Host "uv not found. Install it, then open a new PowerShell window and re-run .\rmc-start.ps1 setup" -ForegroundColor Red
  Write-Host "  winget install astral-sh.uv"
  Write-Host "  (or: powershell -ExecutionPolicy ByPass -c `"irm https://astral.sh/uv/install.ps1 | iex`")"
  exit 1
}
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
  Write-Host "Node.js / npm not found. Install Node 20+ from https://nodejs.org" -ForegroundColor Red
  exit 1
}

# --- Backend ---
Write-Host "Setting up backend (uv installs Python 3.14 automatically if needed)..."
Set-Location "$Root\backend"
if (Test-Path venv) { Remove-Item -Recurse -Force venv }   # old pip-based venv
uv sync
if ($LASTEXITCODE -ne 0) { exit 1 }

# Sets one KEY=value line in backend\.env, keeping every other line as it was
function Set-EnvValue($Key, $Value) {
  $path = "$Root\backend\.env"
  $lines = @()
  if (Test-Path $path) { $lines = @(Get-Content $path) }
  $found = $false
  $lines = @($lines | ForEach-Object {
    if ($_ -like "$Key=*") { if (-not $found) { $found = $true; "$Key=$Value" } } else { $_ }
  })
  if (-not $found) { $lines += "$Key=$Value" }
  # Write without a BOM so python-dotenv reads the first key correctly
  [IO.File]::WriteAllLines($path, $lines, (New-Object System.Text.UTF8Encoding $false))
}

# --- Database config (Neon) ---
function Test-DbConfigured {
  (Test-Path .env) -and (Select-String -Path .env -Pattern '^DATABASE_URL=postgres' -Quiet) -and -not (Select-String -Path .env -Pattern 'USER:PASSWORD' -Quiet)
}

if ($args -contains "--reset-db" -or -not (Test-DbConfigured)) {
  Write-Host "`nNeon database connection needed." -ForegroundColor Yellow
  Write-Host "Get the connection string from Neon (Project -> Connect). It starts with postgresql://"
  while ($true) {
    $DbUrl = Read-Host "Paste DATABASE_URL (or press Enter to skip for now)"
    if ([string]::IsNullOrWhiteSpace($DbUrl)) {
      if (-not (Test-Path .env)) { Copy-Item .env.example .env }
      Write-Host "Skipped. Re-run .\rmc-start.ps1 setup when you have it." -ForegroundColor Yellow
      break
    } elseif ($DbUrl.StartsWith("postgres")) {
      $DbPooled = Read-Host "Paste DATABASE_URL_POOLED (optional, Enter to skip)"
      if (-not (Test-Path .env)) { Copy-Item .env.example .env }
      Set-EnvValue "DATABASE_URL" $DbUrl
      Set-EnvValue "DATABASE_URL_POOLED" $DbPooled
      Write-Host "Saved to backend\.env"
      break
    } else {
      Write-Host "That doesn't look like a Postgres URL. It should start with postgresql://" -ForegroundColor Red
    }
  }
}

# --- Secret key for sign-in tokens (made automatically, nothing to type) ---
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
if (-not (Select-String -Path .env -Pattern '^SECRET_KEY=.+' -Quiet)) {
  $bytes = New-Object byte[] 32
  [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
  Set-EnvValue "SECRET_KEY" (($bytes | ForEach-Object { $_.ToString("x2") }) -join "")
  Write-Host "Created a SECRET_KEY in backend\.env (keeps you signed in when the server restarts)"
}

if (Test-DbConfigured) {
  Write-Host "Creating database tables (safe to re-run)..."
  uv run python init_db.py
}

# --- Frontend ---
Write-Host "Setting up frontend..."
Set-Location "$Root\frontend"
npm install

Set-Location $Root
Write-Host "`nSetup complete. Start everything with: .\rmc-start.ps1 dev" -ForegroundColor Green
