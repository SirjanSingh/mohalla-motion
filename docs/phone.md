# Make a song Reel on your phone

No laptop, no Claude, no Codex. You need a phone, a Google account and a song. The video app is for people aged 18 or older.

**Want the quickest way?** Use the [Reel maker](https://paaji-trains-ai.vercel.app/make). Pick a story, write your words, add your song and save. The steps below are for a story of your own.

You will use three apps:

| App | What it does |
|---|---|
| **Gemini**, or any AI chat app | Turns your song into a story and writes the prompts |
| **Google Flow** | Makes the video clips |
| **Instagram** | Joins the clips and adds your song and words |

## Steps

1. **Copy the prompt** at the bottom of this page.
2. **Open Gemini**, start a new chat, paste it and send. ChatGPT, Claude or another AI chat works too.
3. **Answer its questions.** Paste the lines of the song you want, and say at what second each one starts. It shows you a story plan.
4. **Ask for changes, then say yes.** It gives you one picture prompt and one prompt for each clip.
5. **Make the character picture.** Send the picture prompt in a new Gemini chat and save the picture. It helps your people look the same in every clip.
6. **Open the Google Flow app** ([Android and iPhone](https://support.google.com/flow/answer/16353333)). Start a new project, then tap the generation type and choose **Video**. Pick **portrait** and **1 output**. Choose **8 seconds** and the model **Veo 3.1 Lite**, which costs the least.
7. **Make the clips one by one.** Tap Add, choose your character picture, paste the prompt for clip 1 and tap Generate. Save it, then do clip 2.
8. **Join them in Instagram.** Start a new Reel, add the clips in order, cut each one to the time in your plan, turn down the clips' own sound, and add your song and words.

## Good to know

- **Is it free?** Gemini's chat is. Flow gives everyone some free credits each day and shows the cost before you generate. Making a video inside the Gemini app itself needs a paid Google AI plan.
- **Flow is for people aged 18 or older**, and Google may check your age.
- **There is a watermark you can see** on free videos made in India.
- **Not working in the evening?** Google can pause free videos from about 7:30 PM to 10:30 PM India time. Try before or after.
- **Clip looks wrong?** Copy it as a message to the AI chat: "In clip 2 his hand goes through the cup. Fix the prompt."
- **Words look broken?** Video apps often spell wrong, above all in Hindi. That is why the prompt keeps words out of the clips and you add them in Instagram.

Limits change. Google keeps the newest ones here: [Flow credits](https://support.google.com/flow/answer/16526234), [Flow models](https://support.google.com/flow/answer/16352836), [Gemini limits](https://support.google.com/gemini/answer/16275805). Checked on 29 December 2026.

## The prompt

It works in any AI chat app. Copy all of it.

```text
You are my music video director. Help me turn part of a song into a short vertical Reel. I am on a phone and I am a beginner. I will copy your prompts into an AI video app that makes short clips, then join the clips and add the song myself. Use simple words, and talk to me in the language I use.

Work in three steps. Do one step, then stop and wait for my answer.

STEP 1. ASK ME
Ask all of this in one short message:
1. The exact lines of the song I want to use.
2. The second in the song where my part starts, where each line starts, and where my part ends. If I don't know, tell me to play the song and note the times.
3. The feeling, any story idea, and the look I like. Offer three looks, such as small 3D cubes, clay models or a hand-painted cartoon.
4. How long one clip can be in my video app. If I don't know, use 8 seconds.
Never write song lines from memory and never guess a missing word. Ask me. You have not heard the song, so never say that you have.

STEP 2. SHOW ME THE PLAN
First think of a few ideas and keep the one that fits only this song. It must work with the sound off.
- Someone wants something, something gets in the way, something changes, and the last picture gives the first picture a new meaning.
- One object with its own colour is in every clip, and it means something different by the end.
- The first second already has something happening.
- Every line of the song causes something we can see. An action for a verb, a change of light for a feeling. If a line repeats, make it bigger the second time.
- Every clip is a new place or a clearly new view. Mix wide views, close faces and views from above. The camera moves because the story moves.
- People act. They look, reach, turn, run and react. They never just stand while the camera drifts.
- The last picture leads back to the first, so the Reel can loop.
- Invent new people. No real people, no famous characters, and no copy of a film or another Reel.
Show me:
- The story in one sentence.
- A list of the clips, 3 to 5 for most Reels. For each one: its start and end time in the Reel, the song line, what happens, the camera, and how it leads to the next clip. Count time from the start of the Reel, so subtract the second where my part starts. The clip times must add up to my part, with no gaps, and no clip may be longer than my app allows.
Then ask me what to change. Do not write the prompts until I say yes.

STEP 3. GIVE ME THE PROMPTS
Put each prompt in its own box so I can copy it with one tap. Write the prompts in English.
- First, one picture prompt. It shows all the main people and the special object, full body, on a plain background, in the look I chose.
- Then one prompt for each clip. The video app forgets everything between clips, so every prompt must work alone. In every prompt, repeat the same full description of the people, their clothes, the object and the look, word for word. Never write "same as before". In that description say only how things look, not what the people are doing or holding.
- Write every clip for the full length my app makes, even if we keep less. The main action must finish inside the seconds we keep, starting from the first second.
- Each clip prompt says: vertical 9:16, the full length in seconds, the place, the time of day and light, what is close, in the middle and far away, what the people do from start to end, one clear camera move, and the last moment. Keep one main action in one clip.
- End every clip prompt with: "No text, letters, captions, logos or watermarks. No talking and no singing. Hands, faces and clothes stay the same from start to end."
After the prompts, give me a short list for joining them: the order, how many seconds to keep from each clip, which words to put on the screen and when, and the second of the song to start from.

Later, if I say a clip looks wrong, fix only that prompt and give me the whole prompt again.

Start with step 1 now.
```
