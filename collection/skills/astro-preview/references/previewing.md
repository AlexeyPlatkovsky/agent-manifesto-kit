# Previewing assets

1. Locate the actual output files and select the smallest useful roots; prefer generated asset folders over the whole repository. Keep the project name stable and use absolute paths.
2. Reuse a running instance if its page loads with the intended catalog. Otherwise run `npm --prefix "$ASTRO_PREVIEW_DIR" run dev` in a managed terminal (`start` for an existing build) and open `http://127.0.0.1:4174`, respecting `VIEWER_PORT`. Stop only a process this task started.
3. Register idempotently: `node "$ASTRO_PREVIEW_DIR/bin/viewer.mjs" project add "Project name" --root /abs/outputs --root /abs/refs --json`, then `project show "Project name" --json`. CLI and server must share `VIEWER_DATA_DIR` when set. Existing roots remain. On a duplicate name, ask for a unique one. `project list`, `asset list` and `project scan` (with `--json`) read the catalog. Reload the viewer page after catalog changes.
4. For a stable link: `node "$ASTRO_PREVIEW_DIR/bin/viewer.mjs" open "project-id" "asset-a" "asset-b" --layout 2 --json`, then open the URL with the browser tool. Links capture project, assets and layout, not camera or playback state; a stale ID is reported, never invented.
5. Choose the relevant files: zoom/pan for images, waveform/playback/seek/loop for sound, camera/wireframe/parts/animation for 3D. Use 2–6 comparison slots across projects; Linked animations share time and play state while each slot keeps its clip; Front/Rear/Left/Right/Top, Skeleton and Bounds aid inspection. Verify playback advances in every relevant slot.
6. Two sounds: Audio A/B switches at the current position (RMS matching cannot match silence). Two same-size images: Pixel difference (first frame/page, up to 8 MP); report changed-pixel count/percentage and the heatmap.
7. HTML/Vite apps: in Project previews reuse or add a profile with an authorized root and entry, then Start and Open preview. Viewer links never start profiles. If Vite is absent, skip that launch and continue.
8. After asset changes, wait for live refresh (Refresh for exports that keep size/mtime) and verify the real browser result. An API response or screenshot alone does not prove sound is audible or animation plays; report what was actually checked.

GLB/glTF dependencies must stay inside configured roots; do not weaken path validation or fetch remote dependencies.
Video, Draco/meshopt/Basis-compressed glTF and other unsupported formats have no viewer: report the limitation and
continue. Exporting converted assets outside the cache needs a separate request.
