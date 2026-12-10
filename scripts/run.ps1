param([int]$Port = 8000)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$pythonExe = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonExe)) {
    $localPython = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python311\python.exe'
    if (Test-Path -LiteralPath $localPython) {
        $pythonExe = $localPython
    } else {
        $pythonExe = (Get-Command python -ErrorAction Stop).Source
    }
}
if (-not (Test-Path -LiteralPath (Join-Path $projectRoot 'data\index\metadata.json'))) {
    & $pythonExe -m scripts.ingest
    if ($LASTEXITCODE -ne 0) { throw 'Ingestion failed.' }
}
Write-Host "API documentation: http://127.0.0.1:$Port/docs"
& $pythonExe -m uvicorn app.main:app --host 127.0.0.1 --port $Port
