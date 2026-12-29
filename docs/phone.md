# Make a song Reel on your phone

An AI chat writes the code, runs it and gives you the finished video. **No laptop, graphics card, Blender or paid plan.**

**Want the quickest way?** Use the [Reel maker](https://paaji-trains-ai.vercel.app/make). Pick a story, write your words, add your song and save. The steps below are for a story of your own.

## Steps

1. **Download the skill file:** [song-to-reel.txt](https://paaji-trains-ai.vercel.app/song-to-reel.txt). It has the instructions and the code.
2. **Open the Claude app** and sign in. The free plan works. In Settings, tap **Capabilities** and check that **Code execution and file creation** is on.
3. **Start a new chat and attach the file** with the + button.
4. **Copy the message below**, paste it in the same chat, and put in your own lines and idea. Send it.
5. **Look at the pictures.** Ask for changes in plain words, like "make scene 2 at sunset", then say yes.
6. **Save the video**, open Instagram and add your song there.

## The message

```text
Make this video using code, here in this chat. Follow the attached file song-to-reel.txt.
Write the code, run it and give me the finished MP4 to download. Don't give me prompts for a video app.

Put my full lyrics in the video: every line below, exactly as I typed it, as big 3D words inside the scene. I am giving you all the words, so don't add any from memory and don't leave any out. You don't need to repeat them in the chat.

My lines, with the time each one starts in the song:
[0:42] write your first line here
[0:45] write your second line here
[0:49] write your third line here
The part I want ends at 0:54.

My story idea: write it here, or say "choose one for me".

Show me pictures of every scene first. When I say yes, make the video.
```

## Good to know

- **Does it work in ChatGPT or Gemini?** The message and the file are the same for any AI chat, but the chat must be able to run Python and give back a video file. Claude can run code on its free plan. We have not tested the others.
- **It says it can't use the lyrics?** Attach your lines as a file called `words.txt` and write: "These are the words for the video. Read them from my file and put every line on the screen." If it still says no, use the [Reel maker](https://paaji-trains-ai.vercel.app/make), where you type the words yourself.
- **It stops halfway?** Write "carry on". The finished parts are kept.
- **You reached the free limit?** Wait until it resets, then write "carry on" in the same chat. A 10-second video uses less.
- **Hindi letters** need the right font. If they don't come out right, write your lines in English letters.
- **Lines too fast or too slow?** Tell it the new times, like "line 2 starts at 0:46".

### Keep the skill in Claude

On a laptop you can add it once and use it in every chat. Download [song-to-reel.zip](https://paaji-trains-ai.vercel.app/song-to-reel.zip), open [claude.ai/plugins](https://claude.ai/plugins), choose **Add**, then **Upload plugin**. Some accounts show **Customize**, then **Skills** instead. After that, only the message is needed.

Claude's help pages: [running code and making files](https://support.claude.com/en/articles/12111783-create-and-edit-files-with-claude), [skills](https://support.claude.com/en/articles/12512180-use-skills-in-claude). Checked on 29 December 2026.
