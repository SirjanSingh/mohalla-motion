# More about Mohalla Motion

The short version is in the [README](../README.md). This page is for people who want Blender, names on a wall, or the commands.

## Song videos with Blender

![The five shots of The Last Train: someone waits, it comes, they meet, the train takes off, a huge moon](storyboard.webp)

**Another one, made by Codex.** It had only this skill, a test beat and one line: *two childhood friends, one moves away to a big city, and they meet again*. It wrote the story and built the bat, the wickets and the suitcase by itself.

![Five shots: two boys with a cricket bat, one leaves by train with a suitcase, he throws a red ball alone in the city, they meet again, and they play one more over](made-by-codex.webp)

### Voxel style

Say `Make it in voxel style` and the same film is built from small cubes: people, trains, trees, even the moon. The words stay smooth, so they are easy to read.

![Five pictures in voxel style: a boy with an umbrella made of cubes, a couple with flowers, the couple in front of a cube moon, two boys playing cricket, and the friends meeting again](voxel.webp)

### Things to ask for

| You want | Say |
|---|---|
| Ideas | `Give me three story ideas for this song` |
| Another look | `Make it in voxel style` |
| Another story | `Two old friends meet after ten years at a chai stall` |
| Another place | `Make shot 2 in snow, in the mountains` |
| Other people | `Give him an orange turban and a white kurta` |
| Words | `Put these lines on the screen: (paste the lines)` |
| Faster | `Make 7 shots in place of 5` |
| A better ending | `End with something big, like the whole city` |

### What is ready to use

| | |
|---|---|
| **People** | Hair, turban, cap, dress, scarf, any colours. They walk, run, sit, wave, jump, look, reach and hold things |
| **Places** | Town house, city, railway track, water, hills, snowy mountains, meadow, trees, street lamps, benches |
| **Things** | Train, auto rickshaw, boat, umbrella, flowers, balloon, kite, heart, string lights |
| **Sky and weather** | Day, dawn, sunset, night, rain, snow, moon, stars, clouds, petals, falling leaves, sparks |

Something missing? Ask for it. The AI builds new things from simple shapes.

**The people are simple and toy-like in both styles, not real faces.** A good story matters more than detail, so spend your time on the idea.

## Name or lyrics on a wall

<p align="center"><img src="wall.webp" width="240" alt="The camera moves down a dark lane at night. A window lights up, then a name appears on the wall"></p>

Works on any computer, with or without a graphics card.

![Six walls: SIMRAN at night, chai time in Hindi at sunset, ROHAN & TARA in rain, PAAJI in yellow, namaste in Hindi in rain, and MUMMY KA GHAR](gallery.webp)

| You want | Say |
|---|---|
| A name | `Write SIMRAN on the wall` |
| Hindi | `Write सिमरन instead` |
| Another mood | `Make it sunset` or `Make it rain` |
| Another camera move | `Start at the chai, then go to the name` |
| Another colour | `Make the letters pink` |
| Your song's beat | `Use song.mp3 from 0:42 and show the name on a big beat` |
| A whole song | `Put these lyrics on the wall, one line at a time, with song.mp3 from 0:42: (paste the lines)` |

For lyrics, say when each line is sung if you know it. If not, the lines are spread out evenly and you can move them after.

The words belong to whoever wrote the song, so check that you're allowed to post them.

## How it works

![Flow: you give a song and an idea, the AI plans the story, finds the beats, writes the film file, Blender draws check pictures, you say yes or change something, and the full video is made and checked](flow.webp)

1. **Beats.** `reel.py` listens for strong beats and puts the cuts there.
2. **Story.** Your AI app writes one short function for each shot in `film.py`, using ready parts from `movie.py`.
3. **Pictures.** Blender draws the start, middle and end of every shot. The words are checked before anything is drawn.
4. **Video.** After your yes, every frame is drawn at 1080 x 1920. If it stops, it carries on from the same frame.

One shot looks like this:

```python
@shot("rain")
def he_waits(s):
    ground("30384a", wet=True)
    city(y=22)
    fall("rain")
    boy = person(0, 1, top="e8b23a")
    boy.hold(umbrella("e0322f"), "right")

    def move(t, u):
        boy.reach("right", 78)
        boy.look(35 * ease(t / 1.2))
        return glide(u, (-1.4, -6.2, 1.6), (0, 1, 1.8), (-.3, -3.6, 1.8), (0, 1, 1.9))
    return move
```

### How long it takes

| | Song video, 15 seconds | Name, Blender | Name, code |
|---|---|---|---|
| Graphics card | Needed | Needed | Not needed |
| Check picture | About 30 seconds | About 20 seconds | A few seconds |
| Full video | About 10 to 20 minutes | About 10 minutes | About 1 minute |

Times are from one Windows 11 laptop with an RTX 4050, after the AI has written the film. Yours will differ. The code version is also tested on Ubuntu 24.04. Blender on Linux, and anything on a Mac, should work but have not been tested yet. If you try one, [tell us how it went](https://github.com/SirjanSingh/mohalla-motion/issues/new?template=problem.yml).

### What's inside

```text
skills/mohalla-motion/
  SKILL.md          what your AI app reads
  examples/
    last_train.py   a whole film, five shots
  web/              the browser version: the page, kit.js (parts) and story.js (the film)
  scripts/
    web.py          song videos without Blender: the command you run
    reel.py         song videos: the command you run
    movie.py        people, places, weather, shots and camera
    voxel.py        turns everything into small cubes for the voxel style
    gali.py         names and lyrics on a wall: the command you run
    scene.py        the lane, its lights and camera moves
    stage.py        3D shapes, words and export for Blender
    flat.py         the version drawn with code
    letters.py      words into clean letter shapes, English and Hindi
    beat.py         finds strong beats in a song
  lane/             finished pictures of the lane, used by flat.py
  fonts/            Baloo 2
```

## Commands

Your AI app runs these for you. You can also run them yourself.

```bash
cd skills/mohalla-motion/scripts
python web.py new my-reel                     # without Blender: story.js and reel.json
python web.py sheet my-reel                   # three pictures of every shot
python web.py final my-reel                   # the MP4
python web.py open my-reel                    # change it by hand in the browser

python gali.py setup                          # once, for Blender and names

python reel.py example train                  # the example film, to try it out
python reel.py new my-reel --song song.mp3 --song-start 42 --seconds 15 --shots 5
python reel.py sheet my-reel                  # three pictures of every shot
python reel.py sheet my-reel --style voxel    # the same film in cubes
python reel.py preview my-reel                # small, quick video
python reel.py final my-reel                  # the full Reel

python gali.py still my-gali --name SIMRAN    # one picture
python gali.py preview my-gali                # small, quick video
python gali.py final my-gali                  # the full Reel
```

On Mac and Linux, type `python3`.

`python reel.py --help` lists the song video options. These are for `gali.py`:

| Option | What it does | Values |
|---|---|---|
| `--name` | A name or short phrase | Up to 24 characters |
| `--lyrics` | A text file with one line per sung line | `.txt` or `.lrc` |
| `--mood` | Light and weather | `night`, `sunset`, `rain` |
| `--camera` | Where the camera starts | `push`, `cup`, `lantern` |
| `--colour` | Colour of the letters | A hex code, such as `ff9ec4` |
| `--song`, `--song-start` | Finds the beat in your song | A file, and a time in seconds |
| `--beat` | When the name appears | Seconds |
| `--seconds` | Length | 4 to 10, or up to 180 for lyrics |
| `--draw` | How it is drawn | `blender`, `code` |

## Tips for a better Reel

1. Have one idea a friend could repeat in one sentence.
2. Start with something already happening. The first second decides if people stay.
3. Keep one bright object in every shot, like a red umbrella.
4. Go from small to big: a face, a street, a city, the moon.
5. Fix the check pictures first. The full video takes much longer.

## Help

| Problem | Say to your AI app |
|---|---|
| It doesn't know the skill | Close the app and open it again. Still no? `Check that mohalla-motion is in your skills folder` |
| Blender is not found | `Find Blender on my computer and connect it` |
| It's too slow | `Make the small preview first` or `Make it with code, not Blender` |
| The story is hard to follow | `Look at the pictures without the words. Make each shot clear on its own` |
| The video is too slow to make | `Make it 10 seconds with 4 shots` |
| The name is hard to read | `Make the letters brighter` |
| The name comes late | `Show the name 0.2 seconds earlier` |
| Something else | Paste the error, or [open an issue](https://github.com/SirjanSingh/mohalla-motion/issues) |

