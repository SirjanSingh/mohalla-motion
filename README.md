# Mohalla Motion

**Put a name or a song's lyrics on a wall in a 3D gali. You tell Claude what you want, and it makes the Reel on your own computer.**

![A dark lane at night. A window lights up, then a name appears on the wall](docs/hero.webp)

> **On your phone?** Save this page and open it on a laptop. It doesn't run on a phone.

## You need

- A laptop or computer, and [Claude Code](https://claude.com/claude-code) with a paid Claude plan
- [Python 3.9 or newer](https://www.python.org/downloads/), free
- [FFmpeg](https://ffmpeg.org/download.html), free
- If you have a graphics card: [Blender 4.2 or newer](https://www.blender.org/download/), free. No graphics card? You don't need it, the video is made with code

You don't need to know Blender. You don't need a camera or AI video credits.

## Get it

Open Claude Code and paste this:

```text
Install this skill for me and check that it works: https://github.com/SirjanSingh/mohalla-motion
Follow the "For Claude" steps in its README. Ask me before installing anything that is missing.
```

When it's done, start a new Claude Code session.

## Make your first Reel

```text
/mohalla-motion write SIMRAN on the wall
```

Claude shows you a picture first. Say yes, and it makes the full video.

## Change one thing

![The same gali at night, at sunset and in rain](docs/moods.webp)

| You want | Say |
|---|---|
| Another mood | `Make it sunset` or `Make it rain` |
| Another camera move | `Start at the chai, then go to the name` |
| Hindi | `Write सिमरन instead` |
| Another colour | `Make the letters pink` |
| Your song's beat | `Use song.mp3 from 0:42 and show the name on a big beat` |

The video has no sound. Add the song inside Instagram when you post.

## Put lyrics on the wall

```text
/mohalla-motion put these lyrics on the wall, one line at a time, with song.mp3 from 0:42: (paste the lines)
```

Claude shows you every line in one picture first. If you know when each line is sung, say it. If not, the lines are spread out evenly and you can move them after. One video can be up to 3 minutes.

The words belong to whoever wrote the song, so check that you're allowed to post them.

## How it works

1. **Build.** Code places the walls, windows, plants and lanterns.
2. **Light.** The lane stays dark, so your eye goes to one window.
3. **Move.** The camera makes one slow move and settles on the name.
4. **Beat.** The name lands on the second you choose.
5. **Export.** You get a 1080 x 1920 video at 30 fps.

## Five things that make any 3D Reel look better

1. Use one main light. If everything glows, nothing stands out.
2. Put something close to the camera, like a wire or a cup.
3. Make one camera move, not three.
4. Leave the name still long enough to read.
5. Check one picture before you make the full video.

## Tested on

Windows 11 with Blender 5.1 and an RTX 4050 laptop. There, one picture took about 20 seconds and the full 6 second video about 10 minutes. Without Blender, using only code, the same 6 second video took about 1 minute on that laptop. It looks a little flatter and the camera moves less. Mac and Linux should work but have not been tried yet.

## If something goes wrong

| Problem | Say to Claude |
|---|---|
| Blender is not found | `Find Blender on my computer and connect it` |
| It's too slow | `Make the small preview first` or `Make it with code, not Blender` |
| The name is hard to read | `Make the letters brighter` |
| The name comes late | `Show the name 0.2 seconds earlier` |
| Something else | Paste the error, or [open an issue](https://github.com/SirjanSingh/mohalla-motion/issues) |

## For Claude

If someone asked you to install this:

1. Clone it into the home folder: `git clone https://github.com/SirjanSingh/mohalla-motion.git`. If the folder is there already, run `git pull` in it.
2. Copy `skills/mohalla-motion` to `~/.claude/skills/mohalla-motion`. If a skill with that name exists and is not this one, stop and ask.
3. Run `python ~/.claude/skills/mohalla-motion/scripts/gali.py doctor` (`python3` on Mac and Linux). List anything marked NEED and ask before installing it.
4. Run the same script with `setup`. It adds up to three small Python packages in `~/.mohalla-motion`.
5. Make one picture: `gali.py still my-gali --name PAAJI`. Look at it and show it to the user.
6. Tell them to start a new session and try `/mohalla-motion`.

## Made by

[Sirjan Singh](https://github.com/SirjanSingh), [@paaji_trains_ai](https://www.instagram.com/paaji_trains_ai/). Made one? Tag me, I want to see it. If it helped, a star helps other people find it.

The code is [MIT](LICENSE). The font is [Baloo 2](https://fonts.google.com/specimen/Baloo+2), under the [SIL Open Font License](skills/mohalla-motion/fonts/OFL.txt). Not affiliated with Blender, Instagram or Anthropic.
