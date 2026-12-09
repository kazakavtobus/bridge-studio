$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Find-Python {
    if (Get-Command py.exe -ErrorAction SilentlyContinue) {
        $p = & py.exe -3.11 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $p) { return ($p | Select-Object -Last 1) }
    }
    $paths = @("$env:LOCALAPPDATA\Programs\Python\Python311\python.exe", "$env:ProgramFiles\Python311\python.exe")
    foreach ($p in $paths) { if (Test-Path $p) { return $p } }
    return $null
}
function Find-Ollama {
    $c = Get-Command ollama.exe -ErrorAction SilentlyContinue
    if ($c) { return $c.Source }
    $p = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
    if (Test-Path $p) { return $p }
    return $null
}
function Require-Winget {
    if (-not (Get-Command winget.exe -ErrorAction SilentlyContinue)) {
        throw 'winget is not available. Install Python 3.11 x64 from python.org and Ollama from ollama.com/download/windows, then rerun Install.bat.'
    }
}
function Ensure-OllamaServer($exe) {
    try { Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 2 | Out-Null; return } catch {}
    Start-Process -FilePath $exe -ArgumentList 'serve' -WindowStyle Hidden
    for ($i=0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 1
        try { Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 2 | Out-Null; return } catch {}
    }
    throw 'Ollama server did not start. Open Ollama manually and rerun.'
}
try {
    Write-Host '[1/5] Checking Python 3.11 x64...' -ForegroundColor Cyan
    $python = Find-Python
    if (-not $python) {
        Require-Winget
        & winget.exe install --id Python.Python.3.11 --exact --scope user --accept-source-agreements --accept-package-agreements
        $python = Find-Python
        if (-not $python) { throw 'Python 3.11 not found. Install manually from python.org, reopen this installer.' }
    }
    & $python -c "import struct; assert struct.calcsize('P')==8, '64-bit Python required'"
    if ($LASTEXITCODE -ne 0) { throw '64-bit Python is required.' }
    Write-Host '[2/5] Creating a private Python environment...' -ForegroundColor Cyan
    & $python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'venv creation failed.' }
    $venv = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    & $venv -m pip install --upgrade pip
    if ($LASTEXITCODE -ne 0) { throw 'pip upgrade failed.' }
    & $venv -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
    Write-Host '[3/5] Checking Ollama...' -ForegroundColor Cyan
    $ollama = Find-Ollama
    if (-not $ollama) {
        Require-Winget
        & winget.exe install --id Ollama.Ollama --exact --accept-source-agreements --accept-package-agreements
        $ollama = Find-Ollama
        if (-not $ollama) { throw 'Install Ollama from https://ollama.com/download/windows and rerun.' }
    }
    Ensure-OllamaServer $ollama
    Write-Host '[4/5] Downloading the local translator (4.7 GB)...' -ForegroundColor Cyan
    & $ollama pull qwen2.5:7b
    if ($LASTEXITCODE -ne 0) { throw 'Qwen download failed. Rerun to retry.' }
    Write-Host '[5/5] Downloading the multilingual Whisper speech model...' -ForegroundColor Cyan
    & $venv -c "from faster_whisper import WhisperModel; WhisperModel('base',device='cpu',compute_type='int8'); print('Whisper ready')"
    if ($LASTEXITCODE -ne 0) { throw 'Whisper model download failed. Rerun to retry.' }
    Write-Host 'Installation complete. Use Start.bat to launch Bridge.' -ForegroundColor Green
    & $venv -m py_compile app.py core.py design.py
    if ($LASTEXITCODE -ne 0) { throw 'App syntax check failed.' }
    Write-Host 'Opening Bridge...' -ForegroundColor Green
    Start-Process -FilePath (Join-Path $PSScriptRoot '.venv\Scripts\pythonw.exe') -ArgumentList 'app.py' -WorkingDirectory $PSScriptRoot
    exit 0
} catch { Write-Host $_ -ForegroundColor Red; exit 1 }
