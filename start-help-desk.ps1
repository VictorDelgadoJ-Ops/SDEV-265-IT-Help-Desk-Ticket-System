$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

function Test-Endpoint {
    param([string]$Url)

    & curl.exe --silent --fail --output NUL --max-time 3 $Url 2>$null
    return $LASTEXITCODE -eq 0
}

function Start-CommandWindow {
    param([string]$Command)

    $encodedCommand = [Convert]::ToBase64String(
        [Text.Encoding]::Unicode.GetBytes($Command)
    )
    Start-Process -FilePath (Join-Path $PSHOME "powershell.exe") `
        -ArgumentList @("-NoExit", "-EncodedCommand", $encodedCommand) | Out-Null
}

function Wait-ForEndpoint {
    param(
        [string]$Url,
        [string]$ServiceName,
        [int]$TimeoutSeconds = 60
    )

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-Endpoint $Url) {
            Write-Host "$ServiceName is ready."
            return
        }
        Start-Sleep -Seconds 2
    }

    throw "$ServiceName did not become ready. Check its PowerShell window for errors."
}

if (-not (Get-Command docker.exe -ErrorAction SilentlyContinue)) {
    throw "Docker was not found. Install/start Docker Desktop, then run this script again."
}
if (-not (Get-Command curl.exe -ErrorAction SilentlyContinue)) {
    throw "curl.exe was not found. This script requires Windows 10 or later."
}

$python = Join-Path $root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $pythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
    if (-not $pythonCommand) {
        throw "Python was not found. Install Python or create backend\.venv first."
    }
    $python = $pythonCommand.Source
}

$npmCommand = Get-Command npm.cmd -ErrorAction SilentlyContinue
if (-not $npmCommand) {
    throw "npm was not found. Install Node.js, then run this script again."
}

Write-Host "Starting PostgreSQL..."
& docker.exe compose --project-directory $root up -d
if ($LASTEXITCODE -ne 0) {
    throw "Docker Compose could not start PostgreSQL. Make sure Docker Desktop is running."
}

& $python -c "import flask, psycopg, dotenv" 2>$null
if ($LASTEXITCODE -ne 0) {
    throw "Backend packages are missing. Run: $python -m pip install -r `"$root\backend\requirements.txt`""
}

if (-not (Test-Endpoint "http://127.0.0.1:5000/api/health")) {
    $backendCommand = "Set-Location -LiteralPath '$root'; & '$python' 'backend\run.py'"
    Start-CommandWindow $backendCommand
}
if (-not (Test-Endpoint "http://127.0.0.1:5173/")) {
    if (-not (Test-Path (Join-Path $root "frontend\node_modules"))) {
        Write-Host "Installing frontend packages..."
        & $npmCommand.Source --prefix (Join-Path $root "frontend") install
        if ($LASTEXITCODE -ne 0) {
            throw "Frontend package installation failed."
        }
    }

    $frontendCommand = "Set-Location -LiteralPath '$root'; & '$($npmCommand.Source)' --prefix frontend run dev -- --host 127.0.0.1"
    Start-CommandWindow $frontendCommand
}

Write-Host "Waiting for the services..."
Wait-ForEndpoint "http://127.0.0.1:5000/api/health" "Flask API"
Wait-ForEndpoint "http://127.0.0.1:5000/api/health/database" "PostgreSQL connection"
Wait-ForEndpoint "http://127.0.0.1:5173/" "Website"

Write-Host "Opening the help desk..."
Start-Process "http://127.0.0.1:5173/"
