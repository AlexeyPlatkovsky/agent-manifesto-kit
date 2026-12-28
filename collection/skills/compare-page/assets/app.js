// Renders data.json. Texts go in through textContent, never as HTML.
const TEXT = {
  ru: { front: "Спереди", side: "Сбоку", back: "Сзади", top: "Сверху", reset: "Сбросить", closer: "Приблизить", farther: "Отдалить", wire: "Сетка", plain: "Без цвета", flat: "Плоские грани", spin: "Вращать", play: "Играть", pause: "Пауза", time: "Время", left: "Слева", right: "Справа", split: "Граница шторки", drag: "Тяни полосу, чтобы сравнить.", turn: "Модели крутятся мышью, все вместе.", check: "Что посмотреть", verdict: "Вывод", failed: "Страница не загрузилась: " },
  en: { front: "Front", side: "Side", back: "Back", top: "Top", reset: "Reset", closer: "Zoom in", farther: "Zoom out", wire: "Wireframe", plain: "No color", flat: "Flat facets", spin: "Spin", play: "Play", pause: "Pause", time: "Time", left: "Left", right: "Right", split: "Slider position", drag: "Drag the bar to compare.", turn: "Drag a model to turn them all.", check: "What to look at", verdict: "Verdict", failed: "The page failed to load: " },
};
const main = document.getElementById("main");
const fail = (t, error) => { document.getElementById("error").textContent = t.failed + error.message; console.error(error); };

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}
const title = (item) => (item.sub ? `${item.name}, ${item.sub}` : item.name);
const list = (texts) => el("ol", {}, ...texts.map((text) => el("li", { textContent: text })));

function makeSlider(group, t, box, onChange) {
  const handle = el("div", { className: "handle", tabIndex: 0 });
  const tags = [el("span", { className: "tag a" }), el("span", { className: "tag b" })];
  const state = { split: 0.5, pair: [...group.pair] };
  for (const [name, value] of Object.entries({ role: "slider", "aria-label": t.split, "aria-valuemin": 0, "aria-valuemax": 100 })) handle.setAttribute(name, value);
  const update = () => {
    handle.style.left = `${state.split * 100}%`;
    handle.setAttribute("aria-valuenow", Math.round(state.split * 100));
    tags.forEach((tag, i) => { tag.textContent = title(group.items[state.pair[i]]); });
    onChange(state);
  };
  const move = (value) => { state.split = Math.max(0, Math.min(1, value)); update(); };
  handle.addEventListener("pointerdown", (e) => { e.stopPropagation(); handle.setPointerCapture(e.pointerId); });
  for (const name of ["pointermove", "pointerup"]) handle.addEventListener(name, (e) => {
    if (!handle.hasPointerCapture(e.pointerId)) return;
    const r = box.getBoundingClientRect();
    move((e.clientX - r.left) / r.width);
  });
  handle.addEventListener("keydown", (e) => {
    const step = { ArrowLeft: -0.02, ArrowRight: 0.02 }[e.key];
    if (step) { e.preventDefault(); move(state.split + step); }
  });
  const selects = state.pair.map((chosen, side) => {
    const select = el("select", {}, ...group.items.map((item, i) => new Option(title(item), i)));
    select.value = chosen;
    select.setAttribute("aria-label", side ? t.right : t.left);
    select.onchange = () => { state.pair[side] = Number(select.value); update(); };
    return select;
  });
  box.append(handle, ...tags);
  return { bar: el("div", { className: "bar" }, ...selects, el("span", { className: "dim", textContent: t.drag })), update };
}

async function mediaElement(group, item, cache) {
  if (group.type === "image") {
    const image = el("img", { src: item.file, alt: title(item) });
    // decode() can wait forever while the page is hidden; "load" fires either way.
    if (!image.complete) await new Promise((ok, bad) => { image.onload = ok; image.onerror = () => bad(new Error(`cannot load ${item.file}`)); });
    if (!image.naturalWidth) throw new Error(`cannot load ${item.file}`);
    return image;
  }
  // Python's http.server has no range requests, so a video can seek only from memory.
  if (!cache.has(item)) cache.set(item, fetch(item.file).then((r) => { if (!r.ok) throw new Error(`${item.file}: ${r.status}`); return r.blob(); }).then(URL.createObjectURL));
  const video = el("video", { src: await cache.get(item), muted: !group.sound, controls: !!group.sound, playsInline: true, preload: "auto" });
  await new Promise((ok, bad) => { video.onloadeddata = ok; video.onerror = () => bad(new Error(`cannot play ${item.file}`)); });
  if (!Number.isFinite(video.duration)) { // a recorded stream learns its length only at the end
    await new Promise((ok) => { video.ondurationchange = () => { if (Number.isFinite(video.duration)) ok(); }; video.currentTime = 1e9; setTimeout(ok, 5000); });
    if (!Number.isFinite(video.duration)) throw new Error(`${item.file} has no duration; re-encode it`);
    video.currentTime = 0;
  }
  return video;
}

function playerBar(videos, t) {
  const length = Math.max(...videos.map((v) => v.duration));
  const button = el("button", { textContent: t.play });
  const seek = el("input", { type: "range", min: 0, max: length, step: 0.01, value: 0 });
  seek.setAttribute("aria-label", t.time);
  let playing = false, from = 0, started = 0;
  // One clock leads; every video follows it, so shorter clips wait on their last frame.
  const now = () => (playing ? from + (performance.now() - started) / 1000 : from);
  const jump = (time) => { from = time; started = performance.now(); for (const v of videos) v.currentTime = Math.min(time, v.duration - 0.01); };
  const start = () => { started = performance.now(); for (const v of videos) if (from < v.duration - 0.02) v.play(); };
  const tick = () => {
    if (!playing) return;
    if (now() >= length) { jump(0); start(); }
    for (const v of videos) if (!v.ended && Math.abs(v.currentTime - now()) > 0.12 && now() < v.duration - 0.1) v.currentTime = now();
    seek.value = now();
    requestAnimationFrame(tick);
  };
  button.onclick = () => {
    if (playing) { from = now(); playing = false; for (const v of videos) v.pause(); jump(from); } else { playing = true; start(); tick(); }
    button.textContent = playing ? t.pause : t.play;
  };
  seek.oninput = () => { jump(Number(seek.value)); if (playing) start(); };
  return el("div", { className: "bar" }, button, seek);
}

async function mediaGroup(group, t, section) {
  const cache = new Map(), videos = [];
  const make = async (item) => { const m = await mediaElement(group, item, cache); if (group.type === "video") videos.push(m); return m; };
  if (group.pixelated) section.classList.add("pixelated");
  const place = el("div");
  section.append(place);
  if (group.modes.includes("cards")) section.append(cardGrid(group, await Promise.all(group.items.map(make)), "340px"));
  if (group.modes.includes("slider")) {
    const box = el("div", { className: "slider" }), layers = await Promise.all(group.items.map(make));
    const wraps = layers.map((layer) => el("div", { className: "layer" }, layer));
    box.append(...wraps);
    const slider = makeSlider(group, t, box, ({ split, pair }) => {
      const first = layers[pair[0]], w = first.naturalWidth || first.videoWidth, h = first.naturalHeight || first.videoHeight;
      box.style.aspectRatio = `${w} / ${h}`;
      box.style.maxWidth = `calc(80vh * ${w / h})`;
      wraps.forEach((wrap, i) => {
        wrap.style.visibility = pair.includes(i) ? "visible" : "hidden";
        wrap.style.zIndex = i === pair[0] ? 1 : 0;
        wrap.style.clipPath = pair[0] === pair[1] ? "none" : i === pair[0] ? `inset(0 ${(1 - split) * 100}% 0 0)` : `inset(0 0 0 ${split * 100}%)`;
      });
    });
    section.append(slider.bar, box);
    slider.update();
  }
  if (videos.length && !group.sound) place.append(playerBar(videos, t)); // clips with sound have their own controls
}

function cardGrid(group, contents, width) {
  const grid = el("div", { className: "cards" });
  grid.style.setProperty("--card", width);
  group.items.forEach((item, i) => {
    const view = el("div", { className: `view ${group.type}` });
    if (contents) view.append(contents[i]);
    grid.append(el("article", { className: "card" },
      el("header", {}, el("b", { textContent: item.name }), el("span", { className: "dim", textContent: item.sub || "\u00a0" })),
      view, el("footer", { textContent: item.note || "" })));
  });
  return grid;
}

function factTable(group) {
  const names = [...new Set(group.items.flatMap((item) => Object.keys(item.facts)))];
  const head = el("tr", {}, el("th"), ...group.items.map((item) => el("th", { textContent: title(item) })));
  const rows = names.map((name) => el("tr", {}, el("th", { textContent: name }), ...group.items.map((item) => el("td", { textContent: item.facts[name] ?? "–" }))));
  return el("div", { className: "scroll" }, el("table", {}, el("thead", {}, head), el("tbody", {}, ...rows)));
}

let t = TEXT.en;
try {
  const page = await (await fetch("data.json")).json();
  t = TEXT[page.lang];
  document.documentElement.lang = page.lang;
  document.title = page.title;
  main.prepend(el("h1", { textContent: page.title }), el("p", { textContent: page.intro || "" }));
  if (page.check?.length) main.append(el("p", { className: "dim", textContent: `${t.check}:` }), list(page.check));
  for (const group of page.groups) {
    const section = el("section", {}, el("h2", { textContent: group.title || "" }));
    if (group.note) section.append(el("p", { className: "dim", textContent: group.note }));
    main.append(section);
    if (group.type === "model") await (await import("./models.js")).modelGroup(group, t, section, { el, cardGrid, makeSlider });
    else await mediaGroup(group, t, section);
    section.append(factTable(group));
  }
  if (page.verdict?.length) main.append(el("h2", { textContent: t.verdict }), list(page.verdict));
  document.body.dataset.ready = "true";
} catch (error) { fail(t, error); }
