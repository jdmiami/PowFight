#!/usr/bin/env bash
# Builds pearl-appraiser-v2.mp4 from the generated clips in ./clips:
# 1080x1920, 30 fps, exactly 6.000 s, with soundtrack.
set -euo pipefail
cd "$(dirname "$0")"
WORK="${WORK:-$(mktemp -d)}"

python3 edit.py "$WORK"
python3 sfx.py "$WORK/sfx.wav"

ffmpeg -y -loglevel error \
  -framerate 30 -i "$WORK/out/f_%04d.png" \
  -i "$WORK/sfx.wav" \
  -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -profile:v high -movflags +faststart \
  -c:a aac -b:a 192k -t 6 \
  pearl-appraiser-v2.mp4

ffprobe -v error -count_frames -show_entries format=duration:stream=codec_type,nb_read_frames,width,height,r_frame_rate \
  -of compact pearl-appraiser-v2.mp4
