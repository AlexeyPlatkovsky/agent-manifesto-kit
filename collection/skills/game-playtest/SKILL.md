---
name: game-playtest
description: Run the game build and play it as an evaluator - controls, pacing, clarity, difficulty, feedback, visible defects - with captures as evidence, and prepare short playtests for the user. Use when a mechanic or level should be tried before the user sees it, or when asked how it plays.
---

# Game playtest

An automated test says that a rule works. A playtest says whether a player understands it, can do it and wants to
do it again. You can judge the first two from evidence; fun and feel are the user's verdict.

## Before Playing

- One question per playtest, from the design document or the task: "does the player notice the second entrance",
  "is wave 5 beatable with the starting units". "Check the game" gives a list of trifles.
- Know the intended experience: what the player should see, want and decide in the first minute and in this situation.
- Run the real build with the project's run command, at the resolution and with the input the player will use.

## Playing

1. **As a newcomer**: start from the main menu without debug help and use only what the screen tells you. Note each
   moment when the goal, the controls or the cause of a failure is unclear.
2. **On purpose badly**: idle, spam, wrong order, leave and come back, resize, pause in the middle, save and load, lose.
3. **For the question**: repeat the situation several times with different choices. If one choice always wins, or a
   choice changes nothing, that is a finding.

How to drive it: a browser game through Playwright with real key and pointer events; Godot through a scripted input scene
or a debug autoload that replays actions; a native window through desktop control when the tool has it. A bot may use a
debug hook to reach a situation, but then play with real input, or the controls stay untested.

Record a video or a frame strip where timing matters. One screenshot cannot show responsiveness, animation or pacing.

## What to Look At

- **Response**: time from input to visible reaction (over about 100 ms feels late), lost inputs, camera against control.
- **Clarity**: what is interactive, dangerous, mine; why I was hit; whether effects and HUD hide it.
- **Feedback**: each important action has a visible and audible answer in proportion to its weight.
- **Pacing**: time to the first decision, dead time, time to kill, length of a retry after failure.
- **Difficulty**: where and why attempts end. For balance numbers use batch simulations (skill `game-testing`), not one run.
- **Defects**: clipping, popping, stuck units, wrong state after load, errors in the log, stutter (skill `game-performance`).

Judge against the current phase: in pre-alpha, missing art is not a finding.

## Asking the User to Play

Give the run command, the situation and how to reach it, and three to five questions about what happened ("what did you
think the red circle meant?"), not whether they liked the solution. Keep their words, and turn them into a
change only after saying what you think the cause is: players are right about the problem more often than about the fix.

## Output

The question and the answer first. Then findings by effect on the player, each with the situation, the evidence (capture,
time, log line), and the smallest change to try. Keep observed facts, your judgment and what only the user can
judge apart. Say what was not played: levels, devices, input types. Fix only what was asked for.
