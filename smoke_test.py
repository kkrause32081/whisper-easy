"""
Build-time check: confirms the bundled model loads and transcribes a file.
Revision: rev A   Date: 2026-12-11
Usage: python smoke_test.py <audio file> <model folder>
"""
import sys
import time

from faster_whisper import WhisperModel

audio, model_folder = sys.argv[1], sys.argv[2]
t0 = time.time()
model = WhisperModel(model_folder, device="cpu", compute_type="int8", local_files_only=True)
segments, info = model.transcribe(audio, beam_size=1, vad_filter=False)
text = " ".join(s.text for s in segments)
print("OK model loaded + transcribed in %.1fs, duration=%.1fs, text=%r" % (time.time() - t0, info.duration, text))
