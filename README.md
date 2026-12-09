# Bridge Studio 0.5.0

Free local subtitles for Discord and other Windows audio. No account or paid API required. Each participant uses their own copy. Bridge listens to the selected playback device, never to the microphone, and never modifies Discord.

## First launch (English)
1. Install Ollama for Windows: https://ollama.com/download/windows. If using the GitHub installer, Python is included; Ollama is separate.
2. Open Bridge → Settings. Choose Qwen 2.5 3B (faster) or 7B (higher quality), then click Download model.
3. Open Voice, choose Russian → English (or Auto → English for mixed speech), select the playback device used by Discord, and click Start. The multilingual Whisper model downloads on the first run. Subsequent sessions can work offline.
4. Keep Subtitles enabled. You will see English captions over regular windows. Discord audio stays unchanged. Fullscreen-exclusive games may prevent the overlay; use borderless mode.
5. For outgoing typed text, use Text or Ctrl+Alt+F7 (English) / Ctrl+Alt+F8 (Russian) on selected text. Paste the result. Ctrl+Alt+F11 toggles listening.

Interface defaults to the Windows language (Russian or English). To force English from a command prompt set `BRIDGE_UI_LANG=en` before starting Bridge; `ru` forces Russian. No microphone, TTS, OCR or Discord tokens are used. Playback capture includes other sounds on that device, not just Discord. Use headphones and a dedicated Discord output where possible. Captions are not instantaneous: segmentation and model speed affect latency. Let participants know their speech is being transcribed locally.

## GitHub setup
The source root contains `.github/workflows/windows.yml` and `installer.iss`. Create a new **public** repository `kazakavtobus/bridge-studio` so friends can download releases without an account and the updater can read the public release API. The repo has not been created by this source package.

From the extracted folder containing `app.py` (not its parent):

```powershell
git init -b main
git add .
git commit -m "Bridge Studio 0.5.0"
git remote add origin https://github.com/kazakavtobus/bridge-studio.git
git push -u origin main
git tag v0.5.0
git push origin v0.5.0
```

The Windows workflow builds a windowed PyInstaller distribution, runs Inno Setup, and uploads `Bridge-Setup-0.5.0.exe` and its SHA-256 file. A tag publishes a release. Running the workflow manually only creates a build artifact. If you choose a different repository, change `REPO` in `release.py` before building. Future releases: bump `VERSION`, commit and push a matching `vX.Y.Z` tag. The in-app update check opens the verified release asset URL for manual installation; it does not automatically execute installers. Setup is unsigned; verify the SHA-256 against the trusted release. No Windows runner has yet executed this workflow.

## Source-mode fallback
Run `Install.bat` once (console is intentional for installation). Thereafter double-click `Start.vbs` for a console-free start. Source-mode requires Python 3.11. The installer uses a private venv. If migrating an existing v0.4 installation, copy source files over the old folder and launch via `Start.vbs`; the old .en Whisper model does not recognize Russian and a new multilingual model will download on first run. Existing Ollama model files and subtitle settings are retained. Logs: `%LOCALAPPDATA%\DiscordBridge\bridge.log`.

## Testing
`python -m unittest -v` and `python -m py_compile *.py`. Windows audio, GUI, GPU, and compiled installer still require a real Windows smoke test. Third-party dependencies and model licenses apply; PySide6 (LGPL/GPL/commercial), Qwen model license (depends on size), Whisper and Ollama. Do not remove the licenses of bundled libraries.
