$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $pythonPath = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
    if (-not (Test-Path -LiteralPath $pythonPath)) {
        throw 'Create .venv first using the README setup instructions.'
    }
    & $pythonPath -c 'import pygame, PyInstaller'
    if ($LASTEXITCODE -ne 0) {
        throw 'Install build dependencies first: .\.venv\Scripts\python.exe -m pip install -r requirements-build.txt (use -m ensurepip first if pip is missing).'
    }
    & $pythonPath -m PyInstaller --noconfirm --onefile --console --name SoccerCatchServer --specpath build server.py
    if ($LASTEXITCODE -ne 0) { throw 'Server executable build failed.' }
    Write-Host 'Ready: dist\SoccerCatchServer.exe'
} finally {
    Pop-Location
}
