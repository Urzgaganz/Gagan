#!/usr/bin/env python3
"""Video inspector: video URL/file -> timestamped frames + subtitles + cut list + blueprint.md
import argparse, json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
YTDLP = ROOT / "venv/bin/yt-dlp"

def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", help="video URL or local file")
    ap.add_argument("--out", default=None)
    ap.add_argument("--every", type=float, default=2.0, help="seconds between frames")
    ap.add_argument("--max-frames", type=int, default=30)
    a = ap.parse_args()
    out = Path(a.out or ROOT / "runs" / re.sub(r"\W+", "-", a.source)[-40:].strip("-"))
    (out / "frames").mkdir(parents=True, exist_ok=True)
    video = a.source
    subs = ""
    if re.match(r"https?://", a.source):
        r = run([str(YTDLP), "-f", "bv*[height<=720]+ba/b[height<=720]/b", "--merge-output-format", "mp4",
                 "--write-auto-subs", "--write-subs", "--sub-langs", "en.*,hi.*", "--convert-subs", "srt",
                 "-o", str(out / "video.%(ext)s"), a.source])
        (out / "download.log").write_text(r.stdout + r.stderr)
        vids = list(out.glob("video.mp4")) or list(out.glob("video.*"))
        vids = [v for v in vids if v.suffix not in (".srt", ".vtt", ".log")]
        if not vids:
            print("DOWNLOAD FAILED, see", out / "download.log"); sys.exit(1)
        video = str(vids[0])
        for s in sorted(out.glob("video*.srt")):
            subs += s.read_text(errors="ignore") + "\n"
    probe = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-show_entries",
                 "stream=codec_type,width,height", "-of", "json", video])
    meta = json.loads(probe.stdout or "{}")
    dur = float(meta.get("format", {}).get("duration", 0))
    # scene cuts
    sc = run(["ffmpeg", "-i", video, "-vf", "select='gt(scene,0.35)',showinfo", "-f", "null", "-"])
    cuts = sorted({round(float(m), 2) for m in re.findall(r"pts_time:([\d.]+)", sc.stderr)})
    # frames: every N sec + at cuts (capped)
    times = []
    t = 0.5
    while t < dur and len(times) < a.max_frames:
        times.append(round(t, 2)); t += a.every
    for c in cuts:
        if len(times) < a.max_frames and all(abs(c - x) > 0.7 for x in times):
            times.append(c)
    times.sort()
    for i, t in enumerate(times):
        run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", video, "-frames:v", "1",
             "-vf", "scale=540:-2", str(out / "frames" / f"f{i:02d}_{t:.1f}s.jpg")])
    # audio loudness/silence (ears-lite)
    vol = run(["ffmpeg", "-i", video, "-af", "volumedetect", "-f", "null", "-"]).stderr
    mean = re.search(r"mean_volume: ([-\d.]+) dB", vol)
    sil = run(["ffmpeg", "-i", video, "-af", "silencedetect=noise=-40dB:d=0.6", "-f", "null", "-"]).stderr
    silences = re.findall(r"silence_(?:start|end): ([\d.]+)", sil)
    lines = [f"# Video blueprint\n\n- Source: {a.source}\n- Duration: {dur:.1f}s\n"
             f"- Scene cuts ({len(cuts)}): {cuts}\n- Frames: {len(times)} in frames/ at {times}\n"
             f"- Mean volume: {mean.group(1) if mean else '?'} dB; silence points: {silences}\n",
             "## Hook check (first 3s frames)\nSee frames f00-f01. Read the frames and describe hook, text, motion.\n",
             "## Subtitles/transcript\n", subs[:8000] or "(none embedded/downloaded — transcribe the audio separately)"]
    (out / "blueprint.md").write_text("\n".join(lines))
    print(json.dumps({"out": str(out), "duration": dur, "cuts": cuts, "frames": len(times),
                      "blueprint": str(out / "blueprint.md")}))

if __name__ == "__main__":
    main()
