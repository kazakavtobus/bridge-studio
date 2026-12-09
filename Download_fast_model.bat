@echo off
setlocal
where ollama.exe >nul 2>nul
if errorlevel 1 (
  "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" pull qwen2.5:3b
) else (
  ollama.exe pull qwen2.5:3b
)
pause
