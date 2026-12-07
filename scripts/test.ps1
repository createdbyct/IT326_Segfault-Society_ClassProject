# Runs the backend tests on a throwaway database. Never touches the DATABASE_URL you develop on.
#
#   .\rmc-start.ps1 test                      every test file on a temporary SQLite database (fast, no setup)
#   .\rmc-start.ps1 test-neon               the same, on your Neon TEST branch (TEST_DATABASE_URL in backend\.env)
#   .\rmc-start.ps1 test review_ops           one file (any part of its name works)
#   .\rmc-start.ps1 test-neon review_ops    one file on Neon
#   .\rmc-start.ps1 test review_ops -k like   extra words go to pytest (-k picks tests by name, -x stops at the first failure)
#
# The database is wiped before each file because some tests leave data behind that breaks other files.
$Root = Split-Path -Parent $PSScriptRoot
Set-Location "$Root\backend"

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
  Write-Host "uv not found. Run .\rmc-start.ps1 setup first." -ForegroundColor Yellow
  exit 1
}

# Reads a setting from the environment, or from backend\.env.
function Read-Setting($Name) {
  $value = [Environment]::GetEnvironmentVariable($Name)
  if (-not $value -and (Test-Path ".env")) {
    $line = Get-Content ".env" | Where-Object { $_ -match "^\s*$Name\s*=" } | Select-Object -Last 1
    if ($line) { $value = ($line -replace "^\s*$Name\s*=", "").Trim().Trim('"').Trim("'") }
  }
  return $value
}

# "postgresql://user:pw@ep-abc-pooler.us-east-2.aws.neon.tech/db?x" -> "ep-abc.us-east-2.aws.neon.tech"
function Get-DbHost($Url) {
  $h = ($Url -split "@", 2)[-1]
  $h = ($h -split "[/?:]", 2)[0]
  return $h -replace "-pooler", ""
}

$Extra = @($args)
$Mode = "sqlite"
if ($Extra.Count -gt 0 -and $Extra[0] -eq "--neon") { $Mode = "neon"; $Extra = @($Extra | Select-Object -Skip 1) }

$env:SQL_ECHO = "false"
$env:IT326_TEST_DATABASE = "1"   # lets the tests that wipe tables run

# Why a test URL can't be used, or $null if it's fine.
function Get-TestUrlProblem($Url) {
  if (-not $Url.StartsWith("postgres")) { return "That should be a Neon connection string starting with postgresql://" }
  if ($DevUrl -and (Get-DbHost $Url) -eq (Get-DbHost $DevUrl)) {
    return "That's the same Neon branch as your DATABASE_URL. The tests wipe the database, so use a separate branch."
  }
  return $null
}

# Saves TEST_DATABASE_URL in backend\.env, keeping every other line as it was.
function Save-TestUrl($Url) {
  $lines = @()
  if (Test-Path ".env") { $lines = @(Get-Content ".env" | Where-Object { $_ -notmatch "^\s*TEST_DATABASE_URL\s*=" }) }
  $lines += "TEST_DATABASE_URL=$Url"
  Set-Content -Path ".env" -Value $lines
}

# Asks for the test branch's URL until it's valid. Enter on its own cancels.
function Request-TestUrl {
  Write-Host '   In the Neon console: Branches -> New branch (call it "test"), then Connect -> copy that branch''s'
  Write-Host "   connection string. It gets wiped on every test run, so don't use your normal branch."
  while ($true) {
    $url = (Read-Host "   Paste the test branch's connection string (or press Enter to cancel)").Trim().Trim('"').Trim("'")
    if (-not $url) { Write-Host "Cancelled. Nothing was changed."; exit 1 }
    $problem = Get-TestUrlProblem $url
    if (-not $problem) {
      Save-TestUrl $url
      Write-Host "   Saved to backend\.env as TEST_DATABASE_URL" -ForegroundColor Green
      return $url
    }
    Write-Host "   $problem" -ForegroundColor Red
  }
}

if ($Mode -eq "neon") {
  $TestUrl = Read-Setting "TEST_DATABASE_URL"
  $DevUrl = Read-Setting "DATABASE_URL"
  $Problem = $null
  if (-not $TestUrl) { $Problem = "No Neon test branch is set up yet (TEST_DATABASE_URL in backend\.env)." }
  elseif (Get-TestUrlProblem $TestUrl) { $Problem = "TEST_DATABASE_URL in backend\.env can't be used: $(Get-TestUrlProblem $TestUrl)" }
  if ($Problem) {
    Write-Host $Problem -ForegroundColor Yellow
    if ([Environment]::UserInteractive -and -not [Console]::IsInputRedirected) {
      $TestUrl = Request-TestUrl
    } else {
      Write-Host "   Add TEST_DATABASE_URL=postgresql://...your test branch... to backend\.env, then run this again."
      exit 1
    }
  }
  $env:DATABASE_URL = $TestUrl
  Write-Host "Testing on Neon branch: $(Get-DbHost $TestUrl)  (it gets wiped)" -ForegroundColor Cyan
} else {
  $DbFile = Join-Path $env:TEMP "it326-test.db"
  $env:DATABASE_URL = "sqlite:///" + ($DbFile -replace '\\', '/')
}

function Reset-TestDb {
  if ($Mode -eq "neon") {
    uv run --quiet python reset_db.py --yes *> $null
    if ($LASTEXITCODE -ne 0) { Write-Host "Couldn't reset the test branch. Check TEST_DATABASE_URL in backend\.env." -ForegroundColor Red; exit 1 }
  } else {
    Remove-Item $DbFile -ErrorAction SilentlyContinue
    uv run --quiet python init_db.py *> $null
    if ($LASTEXITCODE -ne 0) { Write-Host "Couldn't create the test tables. Run: cd backend; uv run python init_db.py" -ForegroundColor Red; exit 1 }
  }
}
function Remove-TestDb { if ($Mode -ne "neon") { Remove-Item $DbFile -ErrorAction SilentlyContinue } }

$Pytest = @("run", "--quiet", "--with", "pytest", "--with", "httpx2", "python", "-m", "pytest", "-p", "no:cacheprovider")

# Pick the files: all of them, or the ones whose name contains the first argument.
# Test files in order: the ops tests first, then use cases by number (1-5, 6-10, 11-15, ...).
# (Plain alphabetical order would put 6-10 after 21-28.)
$All = Get-ChildItem "src\testing\test_*.py" |
  Sort-Object { if ($_.Name -match 'test_use_cases_(\d+)') { [int]$Matches[1] } else { 0 } }, Name |
  ForEach-Object { "src/testing/$($_.Name)" }
if ($Extra.Count -gt 0 -and -not "$($Extra[0])".StartsWith("-")) {
  $Files = @($All | Where-Object { $_ -like "*$($Extra[0])*" })
  $Extra = @($Extra | Select-Object -Skip 1)
  if ($Files.Count -eq 0) {
    Write-Host "No test file matches that name. The files are:" -ForegroundColor Yellow
    $All | ForEach-Object { "   " + ($_ -replace 'src/testing/', '') }
    exit 1
  }
} else {
  $Files = @($All)
}

# One file: show every test.
if ($Files.Count -eq 1) {
  Reset-TestDb
  uv @Pytest -v @Extra $Files[0]
  $Status = $LASTEXITCODE
  Remove-TestDb
  exit $Status
}

# Several files: run each, then print a summary.
$Failed = $false
$Summary = @()
foreach ($f in $Files) {
  $name = $f -replace 'src/testing/', ''
  Write-Host "> $name"
  Reset-TestDb
  $Output = uv @Pytest -q @Extra $f 2>&1 | ForEach-Object { "$_" }
  $Last = ($Output | Select-Object -Last 1)
  if ($LASTEXITCODE -eq 0) {
    $Summary += "PASS  $name  $Last"
  } else {
    $Failed = $true
    $Output | Where-Object { $_ -match '^(FAILED|ERROR)' } | ForEach-Object { "   $_" }
    $Summary += "FAIL  $name  $Last"
  }
}
Remove-TestDb

Write-Host ""
Write-Host "---- Summary ($Mode) ----"
$Summary | ForEach-Object { if ($_ -like "PASS*") { Write-Host $_ -ForegroundColor Green } else { Write-Host $_ -ForegroundColor Red } }
if ($Failed) {
  Write-Host ""
  if ($Mode -eq "neon") { Write-Host "For details on a failing file: .\rmc-start.ps1 test-neon <part of its name>" } else { Write-Host "For details on a failing file: .\rmc-start.ps1 test <part of its name>" }
  exit 1
}
exit 0
