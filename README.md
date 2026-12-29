<h1 align="center">Mohalla Motion</h1>

<p align="center"><b>Turn your song into a 3D story Reel.</b><br>In your browser, with nothing to install. Or let your AI app build a story of your own.</p>

<p align="center"><a href="https://paaji-trains-ai.vercel.app/make"><img src="docs/make-button.svg" height="62" alt="Make your Reel now"></a></p>

<p align="center">
  <a href="https://paaji-trains-ai.vercel.app/guide"><b>Simple guide</b></a> ·
  <a href="https://paaji-trains-ai.vercel.app">Website</a> ·
  <a href="https://youtube.com/@astropaajii?sub_confirmation=1">YouTube tutorials</a> ·
  <a href="docs/more.md">Blender and commands</a>
</p>

<p align="center"><img src="docs/reel.webp" width="300" alt="A Reel made of small cubes: a boy waits in the rain, a train comes, he meets a girl, and the train flies them to the moon"></p>

<p align="center"><i>This 15-second Reel took 31 seconds to make on a laptop with an RTX 4050. No Blender, no editing.</i></p>

## What you get

![Six pictures from three stories: a love story at night, best friends at sunset and coming home at dawn](docs/stories.webp)

- **Three stories to start with:** a love story, best friends and coming home.
- **Your words** on every scene, in English, Hindi or any other language.
- **Your song.** The scenes change on its beat, and it goes in the video.
- **Your people.** Turban, long or short hair, clothes, umbrella, train, weather and sky.
- **A full HD video** for Instagram, YouTube Shorts and WhatsApp: 1080 x 1920, no watermark.
- **Private.** Your song and words never leave your device.
- **Open source.** Free to use, change and build on.

## Way 1: in your browser

1. Open **[the Reel maker](https://paaji-trains-ai.vercel.app/make)** in Chrome or Safari.
2. Pick a story, write your words and add your song.
3. Tap **Make my Reel** and save the video.

That's all. No account, no app and no coding.

## Way 2: your own story, on your phone

No laptop, no graphics card and no paid plan. Upload one file in the free Claude app and say **make this video using code here in chat**. Claude writes the code, runs it and gives you the video, with your full lyrics in it.

**[Open the phone steps and copy the message](docs/phone.md)**

![Four pictures: a boy waits on a roof with a red kite, flies it to a girl on the next roof, the string breaks, and they meet at night. Every line of the song is written on the walls](docs/code.webp)

*Claude made this from the file, four song lines and "choose a story for me". Code only, no graphics card needed.*

## Way 3: your own story, with an AI app on a computer

Have your own idea? Claude Code, Codex or Antigravity can build it for you. You need a laptop or computer, but **no Blender and no graphics card**. The AI makes the video with code.

**1.** Paste this in your AI app's chat:

```text
Install this skill for me and check that it works: https://github.com/SirjanSingh/mohalla-motion
Follow the "For your AI app" steps in its README. I want the way without Blender, made with code. Ask me before installing anything that is missing.
```

**2.** Close the app, open it again, and tell it your idea:

```text
Use the mohalla-motion skill. Make a song video using code, without Blender, with song.mp3, starting at 0:42.
My idea: an old man flies a kite on a roof, and a small kid joins him.
```

**3.** It shows you pictures of every scene. Ask for changes, say yes, and get the video.

![Five pictures: an old man in a red turban flies a yellow kite on a roof in Jaipur, a child joins him, and the kite lifts them over the pink city](docs/kite.webp)

*Codex made this one from a single line: "an old man flies a kite alone on a roof in Jaipur, a small kid joins him, and the kite pulls them both up over the city." No Blender.*

### Make the lyrics part of the story

The `song-to-reel` skill comes with it. It directs the film line by line: every line of the song makes something happen, the words are built into the scenery, and the end leads back to the start.

```text
Use the song-to-reel skill. Make a Reel from song.mp3, from 0:42 to 0:57, in voxel style, using code, without Blender.
I will paste the lyrics. Put every line in the video, exactly as I type it. Show me the story, a timed plan and one picture before you make the video.
```

New to this? The [simple guide](https://paaji-trains-ai.vercel.app/guide) shows every step.

## Which way is for me?

| | Browser | Phone, in a chat | AI app | AI app with Blender |
|---|---|---|---|---|
| Story | Three to pick from | Any idea | Any idea | Any idea |
| You need | Chrome or Safari | The free Claude app | A computer and an AI app | Also Blender and a graphics card |
| Look | Cubes | Cubes | Cubes | Cubes or smooth cartoon, softer light |
| Time to draw 15 seconds | Under a minute on a good laptop | A few minutes | Under a minute on a good laptop | 10 to 20 minutes |

It can also [write a name or lyrics on a wall](docs/more.md#name-or-lyrics-on-a-wall) in a 3D gali.

## Good to know

- **The video doesn't save?** Instagram's own browser can block it. Open the page in Chrome or Safari.
- **It stops halfway?** Close other apps and choose 10 seconds.
- **Posting on Instagram?** Add the song there too, so people can find your Reel through it.
- **Tested** on Windows 11 with Chrome. Tried it on your phone or a Mac? [Tell us how it went](https://github.com/SirjanSingh/mohalla-motion/issues/new?template=problem.yml).

Something else? See [more help](docs/more.md#help) or [open an issue](https://github.com/SirjanSingh/mohalla-motion/issues).

## For your AI app

If someone asked you to install this:

1. Clone it into the home folder: `git clone https://github.com/SirjanSingh/mohalla-motion.git`. If the folder is there already, run `git pull` in it. If git is missing, download the ZIP from GitHub instead.
2. Copy both `skills/mohalla-motion` and `skills/song-to-reel` into your own skills folder. If a skill with either name exists and is not this one, stop and ask.

   | App | Copy the first one to, and `song-to-reel` beside it |
   |---|---|
   | Claude Code | `~/.claude/skills/mohalla-motion` |
   | Codex | `~/.agents/skills/mohalla-motion` |
   | Antigravity | `~/.gemini/config/skills/mohalla-motion` |

3. **Without Blender** (the usual way): it needs only Python 3.9 or newer and Chrome or Edge. Test it with `python <that folder>/scripts/web.py new test`, then `web.py sheet test`, and show them `test/all-shots.jpg` (`python3` on Mac and Linux). Look at the picture yourself first.
   `song-to-reel` can also draw the whole film with Python alone (`code_reel.py`), when there is no Chrome or graphics card. That and its video checker need NumPy, Pillow and FFmpeg, so ask before installing those.
4. **With Blender**, only if they ask for it: run `gali.py doctor` in the same folder, list anything marked NEED and ask before installing it. Run `gali.py setup`, then `reel.py example train` and `reel.py sheet train`, and show them `train/all-shots.jpg`.
5. **A name on a wall**, if they ask for it: `gali.py doctor`, `gali.py setup`, then `gali.py still my-gali --name PAAJI`.
6. Tell them to close the app, open it again and type `Use the mohalla-motion skill. Make a song video with song.mp3.`

## Join in

New stories are the best way to help. A story is one file, [`story.js`](skills/mohalla-motion/web/story.js). See [CONTRIBUTING.md](CONTRIBUTING.md), and [show us your Reel](https://github.com/SirjanSingh/mohalla-motion/issues/new?template=made-a-reel.yml).

Made by [Sirjan Singh](https://github.com/SirjanSingh), [@paaji_trains_ai](https://www.instagram.com/paaji_trains_ai/). **If you liked it, a star helps other people find it.**

[MIT license](LICENSE). The font is [Baloo 2](https://fonts.google.com/specimen/Baloo+2) (SIL Open Font License). The browser version includes [three.js](https://threejs.org) (MIT) and [Mediabunny](https://mediabunny.dev) (MPL 2.0). Not affiliated with Blender, Instagram, Anthropic, OpenAI or Google.
