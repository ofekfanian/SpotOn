"""Generate narration lines with Microsoft neural voices via edge-tts (Hebrew version).

Usage: <venv python> tts_edge.py narration-he.json vo-he he-IL-HilaNeural
Writes <out_dir>/<id>.wav (24 kHz mono). "SpotOn" is spelled phonetically in
Hebrew so the voice says "Spot On" naturally.
"""
import asyncio
import json
import os
import subprocess
import sys

import edge_tts

HERE = os.path.dirname(os.path.abspath(__file__))


async def main():
    spec_path, out_dir, voice = sys.argv[1], sys.argv[2], sys.argv[3]
    rate = sys.argv[4] if len(sys.argv) > 4 else "+4%"
    spec = json.load(open(os.path.join(HERE, spec_path)))
    out_dir = os.path.join(HERE, out_dir)
    os.makedirs(out_dir, exist_ok=True)
    for line in spec["lines"]:
        text = line["text"].replace("SpotOn", "ספּוֹט אוֹן")
        mp3 = os.path.join(out_dir, line["id"] + ".mp3")
        await edge_tts.Communicate(text, voice, rate=rate).save(mp3)
        wav = mp3[:-4] + ".wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", "24000", "-ac", "1", wav], check=True)
        os.remove(mp3)
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav],
                                   capture_output=True, text=True).stdout)
        print("%-12s %.2fs" % (line["id"], dur), flush=True)


asyncio.run(main())
