---
name: game-performance
description: Measure and improve a game's frame time, memory and load time against a budget for its target devices, in Godot 4 or Three.js. Use when the game stutters or runs slowly, when a change adds rendering or per-frame work, or when a phase needs its performance budget checked.
---

# Game performance

A frame rate without the device, resolution, scene and build is not a result. Measure first, change one thing, measure again.

## Budget

Agree it with the user once and keep it in one file that a check can read: target devices (the weakest supported one
decides), resolution, frame rate, and the heaviest expected scene. From the frame rate follows the frame time:
16.7 ms at 60, 33.3 ms at 30, with headroom of about 20 % for spikes and heat. Split it into simulation, render CPU and GPU.
Limits on draw calls, triangles, texture memory and lights are derived from measurements on that device; until then
mark them as estimates.

Phase matters (`phase` in game-dev.json): in pre-alpha fix only what blocks judging the core loop or what the architecture
would make expensive later, which includes creating meshes, materials or nodes in combat. The budget is an exit criterion of beta.

## Measure

1. Build a repeatable case: the heaviest scene from a fixed seed, a fixed camera path, a warm-up, then at least
   10 seconds. Use a release build on real hardware with vsync off; in a
   browser, where frames follow the display, compare CPU and GPU work time instead. Headless and software rendering say nothing about the GPU.
2. Record median, 95th and 99th percentile frame time, not the average FPS: players notice spikes.
3. Close other GPU work first. Parallel renders, agents or captures make the numbers useless.
4. Find the limiting side. Pausing the simulation helps: the simulation. Lowering the resolution helps: GPU fill cost.
   Otherwise read the GPU time, or switch shadows and geometry off, before blaming the render CPU: shadow maps and vertex
   load do not depend on the resolution.
5. Find the cost by switching features off one at a time (shadows, post effects, vegetation, particles, AI, physics).
   Draw calls alone mislead: in one real scene they fell from 882 to 198 and the frame only from 19.4 to 18.0 ms,
   while shadows cost about 7 ms and grass about 6 ms.

Tools per engine: [references/engines.md](references/engines.md).

## Usual Fixes

- **GPU**: fewer shadow cascades and a smaller shadow map, fewer or cheaper full-screen passes, less overdraw from particles
  and foliage, render scale, LOD or impostors.
- **Render CPU**: instancing for repeated meshes, shared materials, merged static geometry, culling by area.
- **Simulation**: spatial lookup instead of all pairs, work spread over several ticks, path results shared by groups.
- **Spikes**: no allocation and no creation of meshes, materials or nodes during play; pools filled at load, with an
  error when one runs out; shaders compiled and assets loaded before they are needed, and kept: disposing the
  warm-up objects can drop the compiled shader.
- **Memory**: compressed textures at the size they are seen, resources released when a level is left.

Every expensive effect gets a switch, so that a low quality setting can drop it. Do not lower the look without
showing the user the before and after. Do not decimate models automatically to a cap; a failing budget check shows which
one is over.

## Keep It

Add the repeatable case as a command and compare against the budget, with a tolerance for noise. Run it when rendering
or per-frame code changes, not on every change.

## Output

Device, resolution, build and scene; frame time before and after (median, 95th, 99th percentile) against the budget; the
cause found and how; what was traded for it; and what was not measured, above all on the weakest target device.
