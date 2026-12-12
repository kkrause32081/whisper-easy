# Whisper Easy (rev A, 2026-12-11)

Offline audio/video to text for Windows, built on open-source Whisper (faster-whisper, CPU only).

## Build the installer (no Windows PC needed)
1. Create a GitHub repo and upload everything in this folder (keep the `.github` folder).
2. Repo > Actions > "Build Windows installer" > Run workflow. Pick model: `base` (default), `tiny` (fastest, least accurate) or `small` (best accuracy, slow on old PCs).
3. When it finishes (about 10-15 min), download the `WhisperEasy-Setup` artifact. Unzip it to get `WhisperEasy-Setup.exe`.

## What users see
Double-click the installer, click Next, and use the Desktop shortcut. In the app: Choose a recording, Start, and a .txt file opens in Notepad. The file is saved beside the recording.

## Notes
- Windows 10/11, 64-bit. Not Windows 7/8 (current Python and the speech engine no longer support them).
- Needs a CPU with AVX support (roughly any PC from 2012 or later).
- Speed on an older PC with `base`: roughly real-time or a bit faster (a 10-minute recording takes about 5-10 minutes).
- Windows SmartScreen will show "unknown publisher" because the installer is unsigned. Users click "More info" then "Run anyway". A code-signing certificate removes this.
- Troubleshooting log: `%LOCALAPPDATA%\WhisperEasy\whisper_easy.log`
