#!/usr/bin/env bash
# Reel orgánico R15 «Las 2 de la mañana» (asistente 24/7). Uso: ./build_r15.sh
# Voz con licencia (ImperiOS's Workspace, eleven_v4, Cristina, 30/11/2026) en assets_in/vo/starter/reel-r15-dos-de-la-manana.mp3 + tiempos de Scribe.
set -euo pipefail
cd "$(dirname "$0")"
L=../assets_in/vo/starter
O=out/reels/r15; mkdir -p $O
export TL=timeline-r15.json PAGE=src/reel-r15.html VARIANT=A
python3 build_timeline_r15.py $L/reel-r15-dos-de-la-manana.words.json $L/reel-r15-dos-de-la-manana.mp3 $TL $O/vo.wav
ffmpeg -hide_banner -loglevel error -y -i $O/vo.wav -af "highpass=f=80,acompressor=threshold=0.035:ratio=3:attack=3:release=80:knee=4:makeup=2.2" -ac 1 -c:a pcm_f32le $O/vo_proc.wav
VO=$O/vo_proc.wav VO_OFFSET=$(python3 -c "import json;print(json.load(open('$TL'))['vo_offset'])") python3 audio_mix.py $O/audio
./master_vo.sh $O/audio
node render.js video $O/_silent.mp4 3
F=out/reels/imperios-reel-r15-dos-de-la-manana_9x16.mp4
ffmpeg -hide_banner -loglevel error -y -i $O/_silent.mp4 -i $O/audio/master.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -shortest -movflags +faststart $F
ffmpeg -hide_banner -loglevel error -y -i $F -vf "fps=1,scale=230:-1,drawtext=text='%{pts\:hms}':x=6:y=6:fontsize=14:fontcolor=0x0A0A0A:box=1:boxcolor=0xFFD500@0.9:boxborderw=3,pad=iw+8:ih+8:4:4:color=0x0A0A0A,tile=7x3" -frames:v 1 out/reels/contact-sheet-r15.png
ffprobe -v error -show_entries format=duration -of csv=p=0 $F
echo BUILD_DONE r15
