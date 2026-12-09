# Bridge Studio

Free local English ↔ Russian Discord voice subtitles and text translation for Windows x64.

## Installation (0.5.1)
Download the latest Setup.exe from GitHub Releases. Setup includes Whisper Small and the local llama.cpp CPU/Vulkan engine, and automatically downloads the pinned Qwen2.5 7B Instruct Q4_K_M model (about 4.7 GB) with SHA-256 verification. No Ollama, Python, API keys or manual model downloads. Internet is required during setup; local inference works offline afterwards. Allow at least 8 GB free disk space and preferably 16 GB RAM. CPU mode may be slower. Existing verified Qwen model files are reused on updates.

Model licenses: Qwen2.5-7B Instruct (Apache-2.0), Whisper (MIT); llama.cpp (MIT). License texts are included in the installation. Windows runtime performance and full installation require testing on the target machine.

## 0.5.2 performance
Choose Instant, Balanced (default), or Quality under Settings before starting voice translation. Fast and balanced modes stream subtitles, and recognition and translation run concurrently. Diagnostics display the actual Whisper backend, Qwen server backend (Vulkan or CPU), recognition time, translation time, and delay since the audio segment closed. Under sustained overload old queued segments may be dropped to keep subtitles current; a counter reports this. CUDA for Whisper remains optional and requires compatible NVIDIA libraries; the CPU fallback is automatic. No specific latency is guaranteed.

## 0.5.3 installer
Model files are verified and downloaded in a dedicated responsive window with progress, cancellation and retry. Existing correct files are reused, partial downloads resume when supported by the host. If preparation is interrupted, launch Bridge to resume. Internet is only needed to obtain missing files. The installer does not perform synchronous multi-gigabyte hashing in its wizard.

## 0.5.4
Fix Qt completion signal collision in the graphical preparation dialog. Verified model files are reused without a second full verification. CI additionally exercises graphical model preparation from the installed executable with a bounded timeout.

## 0.6.0 live translation
Instant and Balanced now use CPU INT8 OPUS-MT models (EN→RU and RU→EN), rather than generating every subtitle with Qwen. Quality and manual text retain Qwen 7B. OPUS models are bundled, converted from pinned Helsinki-NLP sources, and include model cards and attribution (Apache-2.0 / CC-BY-4.0). Whisper Small remains multilingual; the Windows installer includes official NVIDIA CUDA 12.6/cuBLAS/cuDNN 9.5.1 redistributable runtime DLLs and their license terms, in a private application directory. Automatic CPU fallback remains available. A compatible NVIDIA driver is required; GPU performance cannot be tested on a CPU-only CI runner. Both stages warm up before listening. The queue discards stale segments under overload to prioritize current speech. Existing verified Qwen files are reused. CI tests both OPUS directions in the installed executable as well as previous installation tests.

## 0.7.0
Glass-inspired native Qt design, custom sliders and toggles, separate subtitle page, 4 styles, custom position, source application tree capture (Windows build 20348+), explicit whole-system fallback, and checksum-verified in-app installer updates. Current updates download the full installer; existing Qwen model files are reused. The process capture helper uses the Windows SDK process loopback API; no virtual sound device required. Process capture and overlay behavior require validation on a real Windows desktop with audio and games.
