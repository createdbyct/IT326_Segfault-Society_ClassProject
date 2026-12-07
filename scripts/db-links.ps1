# Change the database connection strings in backend\.env.
#   .\rmc-start.ps1 db-links
# Shows what's set now, then asks for each one. Press Enter to keep the current value.
#   DATABASE_URL         your main Neon branch (what .\rmc-start.ps1 dev uses)
#   DATABASE_URL_POOLED  optional pooled version of the main branch
#   TEST_DATABASE_URL    a separate Neon branch that .\rmc-start.ps1 test-neon wipes and tests on
$Root = Split-Path -Parent $PSScriptRoot
Set-Location "$Root\backend"
if (-not (Test-Path .env)) { Copy-Item .env.example .env }

# Reads a setting from backend\.env (empty if missing or still the example placeholder)
function Get-EnvValue($Key) {
  $line = Get-Content .env | Where-Object { $_ -like "$Key=*" } | Select-Object -Last 1
  if (-not $line) { return "" }
  $value = ($line -replace "^$Key=", "").Trim().Trim('"').Trim("'")
  if ($value -like "*USER:PASSWORD*") { return "" }
  return $value
}

# Sets one KEY=value line in backend\.env, keeping every other line as it was
function Set-EnvValue($Key, $Value) {
  $path = "$Root\backend\.env"
  $lines = @(Get-Content $path)
  $found = $false
  $lines = @($lines | ForEach-Object {
    if ($_ -like "$Key=*") { if (-not $found) { $found = $true; "$Key=$Value" } } else { $_ }
  })
  if (-not $found) { $lines += "$Key=$Value" }
  [IO.File]::WriteAllLines($path, $lines, (New-Object System.Text.UTF8Encoding $false))
}

# "postgresql://user:pw@ep-abc-pooler.us-east-2.aws.neon.tech/db?x" -> "ep-abc.us-east-2.aws.neon.tech"
function Get-DbHost($Url) {
  $h = ($Url -split "@", 2)[-1]
  $h = ($h -split "[/?:]", 2)[0]
  return $h -replace "-pooler", ""
}

function Show-Link($Url) { if ($Url) { Get-DbHost $Url } else { "(not set)" } }

# Asks for a new value. Enter keeps the old one; "-" clears it (only where allowed).
function Read-Link($Label, $Current, $AllowClear) {
  $hint = if ($AllowClear) { "Enter to keep, - to clear" } else { "Enter to keep" }
  while ($true) {
    $answer = (Read-Host "   New $Label ($hint)").Trim().Trim('"').Trim("'")
    if (-not $answer) { return $Current }
    if ($answer -eq "-" -and $AllowClear) { return "" }
    if ($answer.StartsWith("postgres")) { return $answer }
    Write-Host "   That should start with postgresql://" -ForegroundColor Red
  }
}

$Main = Get-EnvValue "DATABASE_URL"
$Pooled = Get-EnvValue "DATABASE_URL_POOLED"
$Test = Get-EnvValue "TEST_DATABASE_URL"

Write-Host "Current database links (backend\.env):"
Write-Host "   Main   DATABASE_URL         $(Show-Link $Main)"
Write-Host "   Pooled DATABASE_URL_POOLED  $(Show-Link $Pooled)"
Write-Host "   Test   TEST_DATABASE_URL    $(Show-Link $Test)"
Write-Host ""
Write-Host "Paste a new connection string from Neon (Project -> Connect), or press Enter to keep the current one."

$NewMain = Read-Link "DATABASE_URL" $Main $false
$NewPooled = Read-Link "DATABASE_URL_POOLED" $Pooled $true
while ($true) {
  $NewTest = Read-Link "TEST_DATABASE_URL" $Test $true
  if ($NewTest -and $NewMain -and (Get-DbHost $NewTest) -eq (Get-DbHost $NewMain)) {
    Write-Host "   That's the same Neon branch as DATABASE_URL. The tests wipe the test branch, so use a different one." -ForegroundColor Red
    continue
  }
  break
}

if ($NewMain -eq $Main -and $NewPooled -eq $Pooled -and $NewTest -eq $Test) {
  Write-Host "`nNothing changed."
  exit 0
}

Set-EnvValue "DATABASE_URL" $NewMain
Set-EnvValue "DATABASE_URL_POOLED" $NewPooled
Set-EnvValue "TEST_DATABASE_URL" $NewTest

Write-Host "`nSaved to backend\.env:" -ForegroundColor Green
Write-Host "   Main   $(Show-Link $NewMain)"
Write-Host "   Pooled $(Show-Link $NewPooled)"
Write-Host "   Test   $(Show-Link $NewTest)"

# A new main database needs its tables
if ($NewMain -and $NewMain -ne $Main) {
  $yn = Read-Host "`nCreate the tables on the new main database now? Nothing is deleted. [Y/n]"
  if ($yn -notmatch '^[Nn]') {
    Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue   # make init_db.py read the new value from .env
    uv run --quiet python init_db.py
    if ($LASTEXITCODE -eq 0) { Write-Host "Tables are ready." -ForegroundColor Green }
  } else {
    Write-Host "   Skipped. Run it later with: cd backend; uv run python init_db.py"
  }
}
