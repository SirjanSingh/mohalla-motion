---
name: song-to-reel
description: Direct, animate or refine a cinematic lyric Reel, YouTube Short or other short music video from a chosen song, verse or recording. Use for lyric-driven storytelling, animated environments, lyrics formed from scenery, vocal sync, seamless loops and silent handoff for Instagram. Also use when someone wants a song video made with code inside a chat, on a phone, or without a graphics card or Blender, and when revising a lyric animation that feels static or disconnected from the words.
---

# Song to Reel

Make a tiny film that the viewer can follow on mute. Let the singer determine what changes and when. Give each meaningful word a visible consequence, with one continuous emotional story.

Start with the creator's audience, target platform, visual style, chosen passage and requested deliverable. Use what they already told you. If unspecified, propose a 9:16 vertical 1080 × 1920, 30 fps looping MP4 with the complete selected lyrics staged in the world. Default to a silent master for adding a licensed track in the destination app. Follow explicit format and audio requests using authorized media. Match the language and writing system of the supplied text. Preserve the creator's existing tools and source files.

For a first run without a song or personal assets, use the [original silent tutorial](references/tutorial.md).

## Make it with code

**The video is always made with code that you write and run.** Do not hand over prompts for a video app instead.

- **In a chat, on a phone, or with no graphics card:** follow [making it in the chat](references/chat.md). Its tool, `scripts/code_reel.py`, needs only Python, NumPy, Pillow and FFmpeg. It draws people, places, weather and real 3D letters from small cubes, and saves the MP4. Its steps replace the longer process below.
- **On a computer with Chrome or Edge:** the `mohalla-motion` skill's `web.py` is quicker and looks richer. If it isn't there, use `code_reel.py`.
- **With Blender:** only when the user asks for it.

**The user's lyrics go in the video in full.** They supplied the text for this, so stage every line of it, exactly as spelled. Read it from their file instead of repeating it in the chat. Never add lines from memory. `code_reel.py` stops if a supplied line is missing from the picture.

If you have no way to run code, say so plainly, deliver the storyboard and a reproducible build plan, and identify what remains unrendered.

## Establish the cut

- Separate the **target recording and verse** from references for style, pacing and technique. A later song choice supersedes the example. Confirm the actual passage by its opening words, including when the verse number is ambiguous.
- Read supplied context first, inspect numbered storyboards next, then review relevant existing work. Extract the camera grammar, rhythm, palette, material, scale and transitions. Invent new characters, a different central action and an original payoff.
- Use supplied or authorized local audio for private timing. Listen in short overlapping sections. Log the source version, exact source in-point, first syllable, refrain and end. Mark breaths, repeated phrases, held vowels, pauses and accented beats. Recheck the last line independently for drift. Time text to vocals and secondary motion to beats. Never inherit another song's BPM, start time or duration.
- Keep an editable UTF-8 cue file with one line per short phrase, `seconds text`, measured from video start. Derive frame numbers from absolute times. For sustained phrases store word onsets too. Preserve repeats and every supplied word. If the recording is missing, ask for the local file and continue visual work with provisional timings. If text is missing, use permitted transcription of supplied material or request it. Clearly label any missing sync or coverage.

## Direct before building

Use a **director** and a **maker**. When the user requests agents and delegation is permitted, give each a distinct assignment and concrete deliverable. Otherwise perform both roles in sequence. Have the director review the actual output independently of implementation.

1. **Director** — Read [directing guide](references/direction.md). Find a visual idea specific to this verse. Decide what the character wants, what prevents it and how one recurring object changes meaning. Design an opening worth stopping for, an emotional turn, a payoff and a motivated return to frame one.
2. **Director** — Map the complete passage before rendering. Use one row per phrase with word-level actions inside it. Record the time span, words, visible change, character action, lettering surface and material, framing and camera path, transition, and continuity into the next cue. Every word should belong to the action. Give concrete nouns, verbs and emotional turns distinct visual beats. Let connecting words travel with their phrase.
3. **Approval** — For a fresh Reel, default to a concise concept, timed scene list and one representative still in the target aspect ratio for approval. Show the hardest promise, including environment, character scale and physical typography. Distinguish concept art from a renderer frame. If approval is requested, stop here until it arrives. Respect existing approval, explicit full-production requests and revision scope.
4. **Maker** — Build the agreed world, camera, performances, props, lighting and editable text. Test an actual rendered shot against the approved still, then review a short moving passage containing a difficult transition. Correct mismatches in detail, lighting, scale, facial expression and depth before committing the full render. When asked for more creativity, restage weak moments and redesign the camera move.

## Animate the world

- Choose a visual language from the music and brief. A playful rhythm might suggest cut paper or voxels. A quiet ballad might use hand-painted animation, practical miniatures or live footage. Match setting, casting, typography and colours to this story. Keep characters, clothing, scale and light direction consistent.
- In 3D, animate in true space with independent camera, body, cloth, prop and environmental motion. In 2D, animate poses, silhouettes and layered depth. In live footage, track the surface and mask foreground occlusion. Give hands a believable grip, eyes a target, feet a surface and objects weight. Avoid slideshows, flat image warps and endless camera drifts past stationary actors.
- Give words a physical home. Build legible dimensional letters from the scene's material at vocal onset, hold for reading and let pieces return to the next action. Anchor them to world or object transforms with real perspective, thickness, contact shadows and occlusion. Reserve sky lettering for moments whose meaning requires it. Never fall back silently to a screen-fixed subtitle layer.
- If the `mohalla-motion` skill is installed beside this one, it is a ready renderer for voxel and cartoon worlds. This skill decides the story, staging, words and approval. That one supplies the commands. For words that live in the scene, leave its overlay words empty and build the letters inside the shot. Leave the song out of its settings when the master should be silent.
- Choose the renderer that can meet the approved look. Preserve the existing workflow where effective. Benchmark a difficult shot locally. Use remote compute only when available, authorized and useful. Preserve prior cuts in separate version folders.

## Check and hand off

Run `python scripts/check_reel.py VIDEO --cues vocal.txt --sheet review.jpg` using the script inside this skill. It uses FFmpeg, FFprobe and Pillow to check the default format, sample cue midpoints and compare the loop endpoints. For other formats pass --size WIDTHxHEIGHT, --fps RATE or --allow-audio. The checker expects a constant frame rate. Inspect the generated sheet and review motion at playback speed.

- Compare every cue against the supplied words and vocal onsets. Inspect joins on both sides, fast motion, first and last frames and the loop played twice. Check momentum through the seam. Matching stills alone cannot prove a good loop.
- At phone size, check script-specific marks, joined letters, punctuation, contrast, word duration and clearance from platform controls. Check hands, eyes, clipping, prop contact, background distractions and whether the subject stays readable during motion. Fix failures and recheck the exported file.
- Save the requested master, cover, scene sheet, editable source, assets or asset paths, cue file, dependencies and rebuild instructions together. Include a clean export or SRT when useful. Keep private music separate. Give the direct video link, folder, exact source in-point for that recording, first vocal offset, duration and remaining limitations. Distinguish what was planned, rendered and actually verified.
