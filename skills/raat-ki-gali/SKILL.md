---
name: raat-ki-gali
description: Makes a short vertical 3D Reel of an Indian gali (lane) at night, sunset or in rain, where a window lights up and a name appears on the wall on the beat. Rendered in Blender on the user's own computer. Use when someone asks for their name, a friend's name, a shop name or a short wish on a wall in a gali, or types /raat-ki-gali. Not for lyric videos.
---
# Raat ki gali

One scene: a quiet lane, one window lights up, and a name appears on the wall. The user says what they want in plain words; you pick the options and run the commands. Speak simply and in their language. Never make them edit a file.

`GALI` below means `python <this skill's folder>/scripts/gali.py` (`python3` on Mac and Linux).

## Rules
- **No lyrics.** The wall holds a name or a short phrase of up to 24 characters. Never put a full lyric or a line of a song on it, never split lyrics over several videos and never raise the limit in the code. If asked, say this skill does names, and offer the singer's name, a friend's name or their own short words.
- The final video has no sound. The user adds the song inside Instagram.
- Show a picture and get a yes before the full video.
- Ask before installing anything.
- Never stop a Blender that is already running. It may be the user's other work.

## Steps
1. **Check:** `GALI doctor`. If something says NEED, tell the user what it is and ask before installing it. Then `GALI setup` for the two Python packages.
2. **Name:** if they did not give one, ask only that. Copy its spelling exactly.
3. **Picture:** `GALI still my-gali --name SIMRAN`. Open the picture yourself. Check the spelling and that it is easy to read, then show it.
4. **Beat, if they have a song file:** `GALI still my-gali --song FILE --song-start 42`. It picks a strong beat. `GALI beat FILE 42` lists the others. You cannot hear it, so ask them to play the SOUND-CHECK file made with the video.
5. **After their yes:** `GALI preview my-gali` is quick and small. Then run `GALI final my-gali` in the background. If it stops, run the same command again and it carries on.
6. **Hand over:** give the path of `gali-final.mp4`, and the second where the song should start in Instagram.

## What they say, what you pass
Settings are remembered in `my-gali/gali.json`, so pass only the change.

| They say | Pass |
|---|---|
| night / sunset / rain | `--mood night`, `sunset`, `rain` |
| start at the chai | `--camera cup` |
| come down from the lanterns | `--camera lantern` |
| walk down the lane | `--camera push` |
| pink letters | `--colour ff9ec4` |
| name comes earlier | `--beat` with a smaller number |
| longer | `--seconds 8` (4 to 10) |

For anything else, such as a wall colour or a new prop, copy `scripts/` into their project and edit `scene.py` there. Change one thing, make a still and compare. Colours of the end wall are in `end_house()`, light and sky in `MOODS`, camera moves in `CAMERAS`.

## If it goes wrong
- **Out of memory or very slow:** close other 3D apps and games, then make a `preview`.
- **"The font has no letter":** use English or Hindi letters, without emoji.
- **Name is outside the safe area:** the tool stops by itself. Undo your last camera change.
