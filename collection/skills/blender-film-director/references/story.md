# Story, beats and sound

## The beat sheet
`story.md` in the film folder. One row per beat, and the names are the ones in `BEATS`.

| Beat | Second | We see | It changes |
|---|---|---|---|
| knock | 1.5 | a cup trembles on the table, the lamp swings | calm → something is there |

- Each row is something a camera can see. "He is angry" is not a beat, "he drops the bag" is.
- One sentence says the whole film: who wants what, what stands in the way, what it costs.
- First picture: a question. Last picture: the answer, held 1.5 to 2 seconds.
- A fight is a talk with bodies: A tries, B answers, something breaks, somebody loses an advantage, one last idea wins. Three different exchanges beat ten equal blows. Give the loser a moment where he could win.
- Rhythm comes from contrast: slow, slow, FAST, still. After a big hit nothing new for half a second to a second.
- Length: one shot carries one idea. Quick action 0.8 to 1.5 s, normal 2 to 3 s, arrival of something huge 4 s and more. A minute has about 18 to 25 shots.

## With a narrator
The voice is finished before anything moves. `voice.wav` in the film folder is mixed over everything automatically, and the other sounds go down under the words. Word times go to `voice.words.json`: `[{"w": "cracked", "s": 27.31, "e": 27.80}]`.
The voice is the user's own recording, or takes from video-voiceover (ElevenLabs, costs money, only on the user's word), joined into one file. Word times come from the timing in those takes, or from any local transcriber (`uv run --with faster-whisper python ...`, `transcribe(..., word_timestamps=True)`). In `story.py`: `W = load_words(os.path.dirname(__file__))`, `BEATS = {"crack": word(W, "cracked", 27.3)}`. The second number is used while there is no voice. Word times can be 0.1 s wrong; the real start is where the silence before the word ends.

## Sound
`sound.json`, explained at the top of `scripts/sound.py`. Sounds hang on beats, so they move with the cut.
- **Sources, in this order:** recordings the user has; free-sounds (`--out film-x/assets/sfx`, it writes the credits); sfx-creator for what nobody recorded; built-in `synth` for low pushes, wind and first drafts.
- **Music** from local-music-gen, ordered with the length of the film and the seconds of the main beats, goes into `assets/music` and into `beds`: `{"file": "assets/music/theme.wav", "gain": -18}`. Order it after the animatic: a cut that moves later moves the beats away from the music.
- **A big hit is three sounds:** a short bright crack, a low push of air (`boom`, 35 to 50 Hz), and pieces that fall a little later (`rubble`, offset .3 to .8). `rate` .4 to .7 makes a normal recording big.
- **Before the hit, less:** a `whoosh` that ends on it, and everything else quieter for a moment (`hush` lowers the beds, with `all` the cues too). Silence makes it loud.
- Big and metallic is not a saucepan: keep tones between 200 and 1000 Hz low, or the giant sounds like kitchen ware.
- `pan` and `far` put a sound where the picture shows its source: left or right, near or behind houses.
- Steps are on the frame of the landing, each one a little different (`low`, `gain`, `rate`).
- The mix gets one gain for the whole film and a limiter, so your `gain` numbers keep their distance: a hit 6 dB or more over the steps feels big.
- One bed (wind, city, sea) under everything, 20 to 28 dB lower, so cuts don't sound like holes.
- `$D sound FILM` writes only `out/mix.wav`. local-audio-review measures it and catches broken files; whether it is good, the user hears, on small speakers and on headphones.
