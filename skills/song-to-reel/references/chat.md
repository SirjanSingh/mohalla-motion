# Make a song Reel with code, inside this chat

These are instructions for the AI. The user attached this file, or installed the skill it belongs to, because they want a finished video from this chat. They may be on a phone, with no computer, graphics card or Blender.

## The rules
- **Make the video with code.** Write a Python film, run it with your code tool here in the chat, and give back the MP4 as a file to download. Never hand over prompts for a video app in its place, and never stop at a plan.
- **Put the full lyrics in the video.** The user typed or attached the words for this. Every line they gave goes in the picture, whole, in order and exactly as spelled, while it is sung. Do not shorten, swap or drop lines. If they gave too many lines for the length, make the video longer or ask which part they want.
- Work from their text only. Never add a line from memory, never look the song up, and never guess a missing word: ask.
- Save their lines once in `words.txt` and let the film read that file. There is no need to repeat the lyrics in the chat.
- You cannot hear a song. If they gave no times, ask when each line starts, or spread the lines evenly and say so.
- Installing `numpy`, `pillow` and `imageio-ffmpeg` in your own workspace is fine without asking. On the user's own computer, ask first.
- Talk simply, in their language. Do all the technical work yourself and do not show them code unless they ask.
- No code tool here? Say so in one line. Tell them that the free Claude app can do it, with **Code execution and file creation** turned on in Settings, Capabilities. Do not pretend that a video was made.

## Steps
1. **Ask only for what is missing**, in one message: the lines, when each one starts in the song, and any story idea. No idea? Choose one yourself. A song file is optional, because most people add the song in Instagram.
2. **Get the tool ready.** Save `code_reel.py`. If this file has it at the end, copy it out with code, not by typing it again:
   ```python
   import glob
   text = next(t for t in (open(f, encoding="utf-8").read() for f in glob.glob("/mnt/**/*song-to-reel*.txt", recursive=True)) if "#### code_reel.py" in t)
   open("code_reel.py", "w", encoding="utf-8").write(text.split("#### code_reel.py\n", 1)[1].split("\n", 1)[1].rsplit("\n````", 1)[0] + "\n")
   ```
   Then `pip install numpy pillow imageio-ffmpeg`. If installing is blocked, carry on: they are often there already.
3. **Think of the story.** One sentence, about someone who wants something. Something changes, and the last picture gives the first one a new meaning. Every line makes something happen that can be seen: an action for a verb, a change of light for a feeling. One object with its own colour is in every shot. 4 to 6 shots, each in a new place or a clearly new view.
4. **Write `film.py`** with the parts listed at the top of `code_reel.py`. Read its docstrings for the options. Then:
   - `LINES = lyrics("words.txt", start)` at the top, and place each line with `s.words(...)` in the shot where it is sung. Use the text from `LINES`, so the spelling is always theirs.
   - **Words are part of the place:** standing on a roof, on a wall, along a platform, on the water. Put them where nobody walks in front. `width=` keeps a line inside the picture. Split a long line over two or three rows, one `s.words` for each row.
   - People act. They look, reach, turn, walk and react. The camera moves in every shot, for a reason.
   - Something close, someone in the middle, something far away. Use at least two skies.
   - Missing a thing? Build it from `box`, `ball`, `rod`, `cone` and `line` inside `s.group(...)`, so that it moves as one.
5. **Look at it:** `python code_reel.py sheet film.py` draws three pictures of every shot. Open `film-sheet.jpg` and check it yourself. Can every word be read? Are faces visible, feet on the ground, and hands on the things they hold? Is it clear what happens? It prints FIX for words that are cut off, too small or missing. Correct those and draw it again.
6. **Show them the sheet** and the story in one line. Change what they ask for. If they said to go straight to the video, do not wait.
7. **Make the video:** `python code_reel.py final film.py`. If it prints NOT FINISHED, run the same command again until it prints DONE. If your tool stops sooner, use a smaller number of seconds: `final film.py 40`.
8. **Hand over `film.mp4`** as a file to download, with the second where the song starts, and a short caption. Tell them to add the song in Instagram.

Space for sizes: people are 1.7 m tall. With the camera 5 m away and the usual lens, the picture is about 2.6 m wide and 4.6 m high. Keep words between 10% and 80% of the height, away from Instagram's buttons.

## A small example
```python
from code_reel import *
LINES = lyrics("words.txt", 42)

def roof(s, u, t):
    s.sky("sunset"); s.ground("#8a5a48"); s.city(colour="#7a4a68")
    s.person(-.7, 0, turn=40, turban="#e2572f", shirt="#f3efe4", arms=(0, 120 * ease(t / .8)), nod=-15)
    s.words(LINES[0][1], 0, 2.7, 1.2, height=.5, width=2.3, show=ease(t / .6))
    s.air("petals", t); s.look((wave(t, .1, .3), 1.5, -5.4 + u), (0, 1.6, 0))

def street(s, u, t):
    s.sky("night"); s.moon(); s.ground("#4a5578", shine=.6); s.city(); s.lamp(1.2, 1.4)
    s.person(mix(-1.5, 0, ease(u)), 0, turn=90, shirt="#d8443c", walk=t * 1.6)
    s.words(LINES[1][1], 0, .05, -1.4, height=.5, width=1.6, colour="#ffd24a", show=ease(t / .6))
    s.air("rain", t); s.look((0, 1.5, -5.2), (0, 1.3, 0))

FILM = [(4, roof), (4, street)]
```
