Write-Host "Stopping existing environment..."
docker compose down -v

Write-Host "Starting containers..."
docker compose up --build -d

Write-Host "Waiting for services to start..."
Start-Sleep -Seconds 5

Write-Host "Starting load generator..."
$loadProcess = Start-Process `
    -FilePath python `
    -ArgumentList "scripts/load.py" `
    -PassThru `
    -NoNewWindow

Write-Host "Waiting before restarting worker..."
Start-Sleep -Seconds 1

Write-Host "Restarting worker..."
docker compose restart worker

Write-Host "Waiting for load generator to finish..."
if (-not $loadProcess.HasExited) {
    Wait-Process -Id $loadProcess.Id
} else {
    Write-Host "Load generator already finished."
}

Write-Host "Running validation..."
$env:CHECK_TIMEOUT_SECONDS = "120"
python scripts/check.py
$checkExitCode = $LASTEXITCODE

Write-Host "Cleaning up..."
docker compose down -v

Write-Host ""
if ($checkExitCode -eq 0) {
    Write-Host "Done. Validation passed."
} else {
    Write-Host "Done. Validation failed."
    exit $checkExitCode
}