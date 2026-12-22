# Gagan Video Tools

Small open-source tools for reel creators: inspect a video before editing it, and check audio quality before posting.

## Tools

- `watch.py` - video URL/file to timestamped frames, scene cuts, subtitles and a blueprint.md summary.
- `audio_qa.py` - duration, loudness, clipping risk and silence check using ffmpeg.

## Requirements

Python 3.10+, ffmpeg/ffprobe, yt-dlp for URLs.

## Usage

    python3 watch.py <video-url-or-file> --every 2 --max-frames 30
    python3 audio_qa.py <audio-or-video-file>

## License

MIT
