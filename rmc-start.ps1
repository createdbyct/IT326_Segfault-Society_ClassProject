# Rate My Classes: one script for everything (Windows PowerShell).
#
#   .\rmc-start.ps1                  show the menu (it keeps running until you choose q)
#   .\rmc-start.ps1 <command> ...    run one command directly; extra words are passed along
#
# Commands:
#   setup [--reset-db]      first-time setup, or after pulling new changes
#   dev                     start the backend (port 2626) and frontend (port 5173)
#   test [file] [options]   run the tests on a temporary database   e.g.  test review_ops -k like
#   test-neon [file]        run the tests on your Neon test branch (it gets wiped)
#   db-links                change the main / pooled / test database connection strings
#   init-db                 create any missing tables (nothing is deleted)
#   reset-db  [--test|--both] [--wipe]   reset or fully wipe main and/or test (asks to confirm)
#   seed-db   [--test|--both]            add dummy data to main and/or test (nothing is deleted)
#
# The scripts these run live in scripts\.
$Root = $PSScriptRoot
$Scripts = Join-Path $Root "scripts"

function Show-Usage {
  $lines = Get-Content $PSCommandPath
  $start = [array]::IndexOf($lines, "# Commands:")
  $end = [array]::IndexOf($lines, "# The scripts these run live in scripts\.")
  $lines[$start..($end - 1)] | ForEach-Object { $_ -replace '^# ?', '' }
}

function Test-Setup {
  if (-not (Get-Command uv -ErrorAction SilentlyContinue) -or -not (Test-Path (Join-Path $Root "backend\.env"))) {
    Write-Host "Run setup first: .\rmc-start.ps1 setup" -ForegroundColor Yellow
    return $false
  }
  return $true
}

function Invoke-InBackend($File, $Rest) {
  if (-not (Test-Setup)) { return }
  Push-Location (Join-Path $Root "backend")
  try { uv run python $File @Rest } finally { Pop-Location }
}

function Invoke-RmcCommand($Cmd, $Rest) {
  switch ($Cmd) {
    { $_ -in "1", "setup" }            { & (Join-Path $Scripts "setup.ps1") @Rest; break }
    { $_ -in "2", "dev", "start" }     { & (Join-Path $Scripts "dev.ps1") @Rest; break }
    { $_ -in "3", "test" }             { & (Join-Path $Scripts "test.ps1") @Rest; break }
    { $_ -in "4", "test-neon", "neon" } { & (Join-Path $Scripts "test.ps1") "--neon" @Rest; break }
    { $_ -in "5", "db-links", "links" } { & (Join-Path $Scripts "db-links.ps1") @Rest; break }
    { $_ -in "6", "init-db", "tables" } { Invoke-InBackend "init_db.py" @(); break }
    { $_ -in "7", "reset-db", "reset" } { Invoke-InBackend "reset_db.py" $Rest; break }
    { $_ -in "8", "seed-db", "seed" }   { Invoke-InBackend "seed_db.py" $Rest; break }
    { $_ -in "help", "-h", "--help" }  { Show-Usage; break }
    default { Write-Host "Unknown command: $Cmd`n"; Show-Usage }
  }
}

if ($args.Count -gt 0) {
  Invoke-RmcCommand $args[0] @($args | Select-Object -Skip 1)
  exit $LASTEXITCODE
}

function Show-Menu {
  Write-Host ""
  Write-Host "Rate My Classes"
  Write-Host "  1) Set up            first time, or after pulling new changes"
  Write-Host "  2) Start the app     opens in its own window (close it to stop the app)"
  Write-Host "  3) Run tests         on a temporary database"
  Write-Host "  4) Run tests (Neon)  on your Neon test branch"
  Write-Host "  5) Database links    change main / test connection strings"
  Write-Host "  6) Create tables     safe, nothing is deleted"
  Write-Host "  7) Reset database    reset or full wipe, main and/or test (asks to confirm)"
  Write-Host "  8) Add dummy data    sample classes, reviews and accounts (nothing is deleted)"
  Write-Host "  q) Quit"
  Write-Host ""
}

# The menu keeps running until you choose q.
while ($true) {
  Show-Menu
  # You can add words after a choice, e.g. "3 review_ops" or "test review_ops -k like"
  $line = Read-Host "Choose"
  if ($null -eq $line) { exit 0 }   # end of input also quits
  $parts = @($line.Trim() -split '\s+' | Where-Object { $_ })
  if ($parts.Count -eq 0) { continue }
  if ($parts[0] -in "q", "Q", "quit", "exit") { exit 0 }

  if ($parts[0] -in "2", "dev", "start") {
    # In PowerShell, Ctrl+C would also close this menu, so the app gets its own window
    $shell = (Get-Process -Id $PID).Path
    Start-Process $shell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", (Join-Path $Scripts "dev.ps1")
    Write-Host "Started the app in a new window. Close that window and the backend window to stop it." -ForegroundColor Green
    continue
  }

  try {
    Invoke-RmcCommand $parts[0] @($parts | Select-Object -Skip 1)
  } catch {
    Write-Host "That command stopped with an error: $_" -ForegroundColor Red
  }
}
