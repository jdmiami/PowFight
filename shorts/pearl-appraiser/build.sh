#!/usr/bin/env bash
# Builds pearl-appraiser.mp4: 1080x1920, 30 fps, exactly 6.000 s, with soundtrack.
set -euo pipefail
cd "$(dirname "$0")"
WORK="${WORK:-$(mktemp -d)}"

node render.mjs "$WORK/frames"
python3 sfx.py "$WORK/sfx.wav"

ffmpeg -y -loglevel error \
  -framerate 30 -i "$WORK/frames/f_%04d.png" \
  -i "$WORK/sfx.wav" \
  -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -profile:v high -movflags +faststart \
  -c:a aac -b:a 192k -t 6 \
  pearl-appraiser.mp4

ffprobe -v error -show_entries format=duration:stream=codec_type,nb_frames,width,height,r_frame_rate \
  -of compact pearl-appraiser.mp4
