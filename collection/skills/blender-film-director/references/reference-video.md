# Studying a reference video

Optional, when the user gives a clip, filmed, drawn or made by an AI. You learn its timing and staging, then stage your own scene in 3D.

1. Keep the clip outside `assets/`: it is not part of the film. Ask what the user likes in it: rhythm, camera, a pose, the mood.
2. `$D study CLIP` reads it on this computer and writes `study-CLIP/` into the current folder: cuts, length and movement of every shot, the second of the strongest movement, and a page
   with the first, middle and last frame of each. A flash counts as a cut: look at the page.
3. For a moment that matters, look at every frame: `ffmpeg -ss 6.2 -t 0.8 -i CLIP -vf "scale=320:-1,tile=6x4" -frames:v 1 strip.png`.
4. Write a table into `story.md`: shot, seconds, camera (height, distance, path, lens guess), key poses with their second, where the eye goes, what makes it work.
   Mark what you measured and what you guess.
5. Stage it anew: your own characters, place and beats; the lengths and the camera idea go into `shots.py`, the poses into `POSES`. Compare the animatic with the
   table, not with the picture.

**Do not take over** its picture, design, characters or text, nor a sequence of shots one to one. An AI clip has mistakes that look like style: feet that slide, limbs
that change length, objects that appear, cameras that no one could move, no weight. Take the intention and give it true size, contact and gravity; `check` must pass.

No paid generator, and no upload of the clip, unless the user asks for that service by name.
