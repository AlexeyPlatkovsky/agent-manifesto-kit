# Measuring by engine

Check names against the installed version; these were checked in December 2026 with Godot 4.8 and
three.js r188, and the Godot part holds from 4.4.

## Godot 4

- Run the exported release build, or `godot --path . --disable-vsync --print-fps`. Headless mode does not render.
- For percentiles log the duration of each frame yourself (`Time.get_ticks_usec()` in `_process`). The `TIME_*` monitors are
  in seconds, refresh about once a second and hold that second's maximum; `--print-fps` gives only an average.
- `Performance.get_monitor()`: `TIME_PROCESS`, `TIME_PHYSICS_PROCESS`, `RENDER_TOTAL_DRAW_CALLS_IN_FRAME`,
  `RENDER_TOTAL_PRIMITIVES_IN_FRAME`, `RENDER_VIDEO_MEM_USED`, `OBJECT_NODE_COUNT`, `OBJECT_ORPHAN_NODE_COUNT` (a rising count
  is a leak).
- CPU and GPU render time: `RenderingServer.viewport_set_measure_render_time(viewport_rid, true)`, then
  `viewport_get_measured_render_time_cpu()` and `viewport_get_measured_render_time_gpu()`, in milliseconds.
- The editor's Profiler and Visual Profiler show the share per function and per render pass.
- Typical causes: many nodes with `_process` (use one manager or a server API), `MultiMeshInstance3D` missing for repeated meshes,
  shadow atlas size and cascade count, SSAO, SSIL, SDFGI and volumetric fog at full resolution, physics bodies that never
  sleep, pipelines compiled during play. 4.4 and later
  precompile many 3D pipelines at load; warm up what it misses (2D, material overrides, effects spawned in play) and check
  that the `PIPELINE_COMPILATIONS_DRAW` monitor stays still.

## Three.js

- Run the production bundle in a headed browser with hardware acceleration. `chrome://gpu` shows whether WebGL is
  software rendered.
- `renderer.info.render.calls` and `.triangles` (with `WebGPURenderer` the draws are in `render.drawCalls`); `renderer.info.memory.geometries` and `.textures` (rising during play is a leak).
  With several passes set `renderer.info.autoReset = false` and call `renderer.info.reset()` once per frame.
- `requestAnimationFrame` follows the display, so the interval between frames hides headroom: measure the time spent inside
  the frame with `performance.now()` and the GPU time below.
- GPU time: `EXT_disjoint_timer_query_webgl2` where the browser exposes it, with `WebGPURenderer` from r188 the class
  `GPUTimer` (`trackTimestamp` is deprecated); otherwise compare frame times at two resolutions.
- CPU and garbage collection: a trace from the browser's Performance panel. Regular sawtooth memory with pauses means
  allocation per frame (vectors, arrays, closures in the loop).
- Typical causes: no `InstancedMesh` or `BatchedMesh` for repeated meshes, `devicePixelRatio` without a cap (2 is usually enough),
  shadow maps updated every frame for static scenes, materials cloned per object, `onBeforeCompile` variants, undisposed geometries,
  materials and textures.
