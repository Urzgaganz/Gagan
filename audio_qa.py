#!/usr/bin/env python3
"""Audio QA: audio QA without GPU — loudness, peaks, silence, clipping check."""
import re, subprocess, sys
f = sys.argv[1]
def run(args): return subprocess.run(args, capture_output=True, text=True).stderr
vol = run(["ffmpeg", "-i", f, "-af", "volumedetect", "-f", "null", "-"])
sil = run(["ffmpeg", "-i", f, "-af", "silencedetect=noise=-40dB:d=0.6", "-f", "null", "-"])
dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                     capture_output=True, text=True).stdout.strip()
mean = re.search(r"mean_volume: ([-\d.]+) dB", vol)
mx = re.search(r"max_volume: ([-\d.]+) dB", vol)
print(f"file={f}\nduration={dur}s mean_volume={mean.group(1) if mean else '?'}dB max_volume={mx.group(1) if mx else '?'}dB")
print("clipping_risk=", bool(mx and float(mx.group(1)) > -0.5))
print("silence_points=", re.findall(r"silence_(?:start|end): ([\d.]+)", sil))
print("verdict: voice front check = mean > -20dB and max between -3 and -0.5dB is healthy for reels")
