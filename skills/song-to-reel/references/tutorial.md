# Make a song Reel from scratch

## Try it without a music file

Open the extracted `song-to-reel` folder in your coding assistant and ask it to read `SKILL.md`. In Codex you can also place the folder in your user skills directory (`~/.codex/skills/song-to-reel/`) and invoke `$song-to-reel` after discovery.

Try this prompt first.

> Use the Song to Reel skill. Plan a six-second loop with three original cues, “Drift” at 0 seconds, “Turn” at 2 seconds and “Return” at 4 seconds. Make the words part of the scenery. Show me a concept and three timed shots before rendering.

For a reproducible technical demo, run the commands below from the extracted skill folder. Use Python 3.10 or later, Pillow 10.1 or later, and FFmpeg with libx264 and ffprobe on PATH. Use `python3` if that is your interpreter. A virtual environment is recommended.

```sh
python -m pip install "Pillow>=10.1"
python scripts/demo.py demo-output
python scripts/check_reel.py demo-output/demo.mp4 --cues demo-output/cues.txt --sheet demo-output/review.jpg
```

Open `demo-output/demo.mp4`. A boat moves under the moon and the words travel with the sail. The demo draws a simple 2D animation in code. It needs no account, paid service, music file or external artwork. It illustrates motion and lettering. It cannot infer a story or sync a new song by itself.

The checker should report 180 frames at 30 fps, 6 seconds, zero audio streams and three cue midpoints. Inspect the first and last frames and the three word samples in `review.jpg`. Watch the loop twice. The seam difference is a diagnostic, not a pass threshold. Use a fresh output folder and sheet name when repeating the test.

## Use your own song

> Use $song-to-reel for the recording I supplied. Start at [time or opening phrase] and finish at [time or phrase]. The audience is [audience]. Use [language and script] and [visual style]. Make the story work on mute. Show the concept, a timed plan and one still for approval. After approval, animate the performance, scenery, camera and lyrics. Deliver a silent looping video for [platform] with the precise audio start cue and editable source.

Show how the chosen recording changes the timing. Subtract the source in-point from each vocal onset. If the edit starts at 12.00 seconds and the singer starts at 12.40 seconds, the first cue is 0.40 seconds, frame 12 at 30 fps. Save plain UTF-8 lines of seconds followed by words. Keep times strictly increasing and within the video.

The demo is a fixed example. For a new song, have the assistant build scenes from the cue plan. Use the checker on the actual export. For a 24 fps landscape master with permitted audio, add `--size 1920x1080 --fps 24 --allow-audio`. The checker samples frames and metadata. Review the actual words, synchronization, performance and camera movement yourself.

## Teach it on screen

1. Show the finished six-second loop first. Pause on a word attached to the sail.
2. Show the three timestamps and explain how the camera and action can interpret them.
3. Run the demo and show the review sheet. Point out what the automated check misses.
4. Change the creative brief. Ask for the same three cues in a rainy city using a bus window, a turning wheel and a reflection. Compare storytelling choices.
5. For a real track, use media you have permission to share. Keep personal folders, private recordings, account details and keys out of the screen capture.
