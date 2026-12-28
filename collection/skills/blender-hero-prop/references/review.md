# Review loop and owner checkpoint

## Review loop

`tools/codex_review.sh <pipeline> <round>` (rounds 1..max_review_rounds; 3–10 minutes; run in the background and wait). The reviewer is a different model (Codex, read-only sandbox, high effort; the `CODEX_MODEL` variable replaces the default model) with no context but: concept|render sheets per view, 2x close-ups, the description, the scene style, the rubric, the measurements of both, its own previous review and the builder's decisions log. It must keep its earlier requirements unless it explains why, and report fixed/improved/open for its previous top list. Output: `reviews/<pipeline>_r<n>.md` and `.json` with the weighted total.

- Stop early at `target_score`; otherwise apply the top fixes and run the next round. After the last round, only obvious small fixes.
- Then run one more review of the FINAL renders (round `max+1`) so the reported score matches what is delivered.
- If Codex is unavailable, run the same prompt through a fresh subagent that receives only those inputs. Never let the builder review itself.
- Expect: shape/paint/parts reach 8–9 quickly; chips and drips plateau around 6. That plateau is the owner checkpoint's job (below), not another review round.

## Owner checkpoint and the scene style file

For the PILOT object of a scene (no `scene_style` yet), and for any object whose wear stays below the target, show the owner: concept | result per view, 2x close-ups of the key parts and, if the scene has approved objects, a line-up with them at true relative scale. Ask what differs and what matters.

Record every remark that generalises beyond this object into the scene style file (`assets/templates/scene_style_example.md` is the pilot's file from a real run): numbered rules under Geometry / Wear / Textures / Engines, each with the reason in a few words ("chips are flakes, not paint spots: ragged edge, satellite flecks, rim"). Object-specific remarks go to the object's description. The style file travels with every later object of the scene (as brief input and reviewer input); that is how the second object avoided every complaint about the first one without the owner.
