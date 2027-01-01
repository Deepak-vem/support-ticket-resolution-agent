Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location (Join-Path $repoRoot 'backend')

$pythonExe = Join-Path $repoRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $pythonExe)) {
  throw "Python executable not found at $pythonExe. Create/activate .venv first."
}

& $pythonExe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
