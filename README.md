# Mohalla Motion

**Put a name or a song's lyrics on a wall in a 3D gali. You tell your AI app what you want, and it makes the Reel on your own computer.**

![A dark lane at night. A window lights up, then a name appears on the wall](docs/hero.webp)

Works with **Claude Code**, **Codex** and **Antigravity**. You only need one of them.

**[Hinglish mein padho](#hinglish-mein)** · **[English](#start-here)**

## Hinglish mein

Coding nahi aati? Koi baat nahi. Bas copy paste karna hai. **Laptop ya computer chahiye, phone par nahi chalega.**

**Step 1. Ek AI app install karo** (koi bhi ek): [Claude Code](https://claude.com/claude-code), [Codex](https://developers.openai.com/codex) ya [Antigravity](https://antigravity.google/download). App kholo aur sign in karo.

**Step 2. Ye message copy karke app ki chat mein paste karo:**

```text
Install this skill for me and check that it works: https://github.com/SirjanSingh/mohalla-motion
Follow the "For your AI app" steps in its README. Ask me before installing anything that is missing. Talk to me in simple Hinglish.
```

App khud check karegi ki kya missing hai (jaise Python ya FFmpeg) aur tumse pooch kar install karegi. Tum bas haan bolo.

**Step 3. App band karke dobara kholo, phir likho:**

```text
Use the mohalla-motion skill. Write SIMRAN on the wall.
```

SIMRAN ki jagah apna naam likho. Pehle ek photo dikhegi. Pasand aaye to "yes" bolo, phir poori video banegi. App batayegi ki video kahan save hui.

**Step 4.** Video Instagram par daalo aur gaana wahin add karo.

Kahin atak gaye? Error copy karke usi chat mein paste karo aur likho: `Ye error aaya, fix karo`.

## Start here

You don't need to know coding or Blender. It's copy and paste. **You need a laptop or computer. It doesn't run on a phone.**

**Step 1. Install one AI app** and sign in: [Claude Code](https://claude.com/claude-code), [Codex](https://developers.openai.com/codex) or [Antigravity](https://antigravity.google/download).

**Step 2. Copy this into the app's chat:**

```text
Install this skill for me and check that it works: https://github.com/SirjanSingh/mohalla-motion
Follow the "For your AI app" steps in its README. Ask me before installing anything that is missing.
```

It checks what your computer is missing and asks before it installs anything.

**Step 3. Close the app, open it again, and type:**

```text
Use the mohalla-motion skill. Write SIMRAN on the wall.
```

Use your own name in place of SIMRAN. You see a picture first. Say yes, and it makes the full video and tells you where it is saved.

**Step 4.** Post it on Instagram and add the song there. The video has no sound.

### Shortcuts

| App | You can also type |
|---|---|
| Claude Code | `/mohalla-motion write SIMRAN on the wall` |
| Codex | `$mohalla-motion write SIMRAN on the wall` |
| Antigravity | `Use the mohalla-motion skill. Write SIMRAN on the wall.` |

### What it uses

Your AI app sets these up with you. All are free.

- [Python 3.9 or newer](https://www.python.org/downloads/) and [FFmpeg](https://ffmpeg.org/download.html)
- [Blender 4.2 or newer](https://www.blender.org/download/), only if you have a graphics card. Without one, the video is made with code

The AI app itself may need a paid plan. Claude Code does.

## Change one thing

![The same gali at night, at sunset and in rain](docs/moods.webp)

| You want | Say |
|---|---|
| Another mood | `Make it sunset` or `Make it rain` |
| Another camera move | `Start at the chai, then go to the name` |
| Hindi | `Write सिमरन instead` |
| Another colour | `Make the letters pink` |
| Your song's beat | `Use song.mp3 from 0:42 and show the name on a big beat` |

## Put lyrics on the wall

```text
Use the mohalla-motion skill. Put these lyrics on the wall, one line at a time, with song.mp3 from 0:42: (paste the lines)
```

It shows you every line in one picture first. If you know when each line is sung, say it. If not, the lines are spread out evenly and you can move them after. One video can be up to 3 minutes.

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

| Problem | Say to your AI app |
|---|---|
| It doesn't know the skill | Close the app and open it again. Still no? `Check that mohalla-motion is in your skills folder` |
| Blender is not found | `Find Blender on my computer and connect it` |
| It's too slow | `Make the small preview first` or `Make it with code, not Blender` |
| The name is hard to read | `Make the letters brighter` |
| The name comes late | `Show the name 0.2 seconds earlier` |
| Something else | Paste the error, or [open an issue](https://github.com/SirjanSingh/mohalla-motion/issues) |

## For your AI app

If someone asked you to install this:

1. Clone it into the home folder: `git clone https://github.com/SirjanSingh/mohalla-motion.git`. If the folder is there already, run `git pull` in it. If git is missing, download the ZIP from GitHub instead.
2. Copy `skills/mohalla-motion` into your own skills folder. If a skill with that name exists and is not this one, stop and ask.

   | App | Copy it to |
   |---|---|
   | Claude Code | `~/.claude/skills/mohalla-motion` |
   | Codex | `~/.agents/skills/mohalla-motion` |
   | Antigravity | `~/.gemini/config/skills/mohalla-motion` |

3. Run `python <that folder>/scripts/gali.py doctor` (`python3` on Mac and Linux). List anything marked NEED and ask before installing it.
4. Run the same script with `setup`. It adds up to three small Python packages in `~/.mohalla-motion`.
5. Make one picture: `gali.py still my-gali --name PAAJI`. Look at it and show it to the user.
6. Tell them to close the app, open it again and type: `Use the mohalla-motion skill. Write SIMRAN on the wall.`

## Made by

[Sirjan Singh](https://github.com/SirjanSingh), [@paaji_trains_ai](https://www.instagram.com/paaji_trains_ai/). Made one? Tag me, I want to see it. If it helped, a star helps other people find it.

The code is [MIT](LICENSE). The font is [Baloo 2](https://fonts.google.com/specimen/Baloo+2), under the [SIL Open Font License](skills/mohalla-motion/fonts/OFL.txt). Not affiliated with Blender, Instagram, Anthropic, OpenAI or Google.
