# Contributing

Thanks for helping. Small changes are the easiest to add.

## Good first ideas

- **A new story for the browser version**, in `web/story.js`. This helps the most people
- A new part for it, in `web/kit.js`
- A new prop for Blender song videos, in `scripts/movie.py`: a bicycle, a temple, a cricket bat
- A short film of your own, in `examples/`
- A new mood for the lane, in `MOODS` in `scripts/scene.py`
- A new camera move, in `CAMERAS` in `scripts/scene.py`
- Clearer steps in the README, in any language
- A test on a computer we haven't tried

The code version in `flat.py` uses finished pictures from `lane/`, so a new mood needs new pictures there too. If you can't make them, say so in the pull request.

## Try your change

```bash
cd skills/mohalla-motion/scripts
python gali.py setup
python gali.py still test --name SIMRAN --draw code
python gali.py still test --name SIMRAN --draw blender
```

For the browser version: `python web.py new test-reel`, then `python web.py sheet test-reel`.

For a Blender song video part, also draw the example: `python reel.py example test-film`, then `python reel.py sheet test-film`.

Open the pictures. The name must be easy to read, and every command must print `PASS`.

## Send it

1. Fork the repo and make a branch.
2. Change one thing.
3. Open a pull request with a before and an after picture.

Please don't add songs, or lyrics you don't have permission to share. Test with your own words.
