# Object and wear description: Japanese vending machine (from the concept)

Source: `reference/concept.png`, views `reference/crops/{3q,front,back,left,right,detail}.png`. Sizes — `spec/object.json` (taken from pixels). Shared scene style — `brief/scene_style.md` (mandatory: these are the rules agreed with the owner on the previous object).
Wear figures were measured with the script `tools/wear_stats.py` (v2: scaled to the concept, windows in metres, masks checked by overlay). Script caveats: the louvres at the back and on the front grille are counted as "chips" (light slats); highlights on the display window frame — too; the glowing display window is excluded from all zones. Compare your renders **with the same script**: `python3 tools/wear_stats.py out/<pipeline>`.

Terms — as in the scene style: **chip** (flakes down to light grey primer/metal `#C9C3B6`…`#D6D2C8`, ragged edge, thin reddish rim), sizes **small** < 2 cm, **medium** 2–5 cm, **large** ≥ 5 cm; **drip** (cluster: stain at the source + 1–5 strands, "bell curve" of lengths; colour `#9A5A2E` → `#5C3218` at the source); **edge wear** (broken strip of primer 2–8 mm, metal in places in the core).

## The object as a whole
- Sheet-metal cabinet, height 1.83 m (with feet), width 0.845, depth 0.60. Top edges strongly rounded (R ≈ 7 cm), vertical ones — R ≈ 3 cm, bottom ones — slightly.
- Two paints: **front (door) — light faded bluish turquoise** `#A9C6C6`; **sides, back wall — darker and more saturated turquoise** `#5E8C9A`; the transition is along the door seam: in the side view a narrow strip of the light door (~4–7 cm) is visible at the front edge, and a thin seam.
- The paint is faded, matte (roughness 0.6–0.75), with faint vertical streaks.

## Wear by zone (share of the zone's area visible in the view)
| zone | height | chips | rust | olive grime | character |
|---|---|---|---|---|---|
| feet + plinth | 0–0.10 m | 1–7% | 1–3% | **20–45%** | grime and moss along the lower edge of the body, in patches 3–8 cm upwards; feet — dull grey metal |
| lower body | 0.10–0.33 | 2–6% | 1–3% | 3–15% | small and medium chips; at the front around the grille and under the tray |
| middle | 0.33–0.95 | 1–4% | 0.5–2% | ≤ 1% | the most "lively" zone at the front: many small chips + 1–3 medium/large flakes (star-shaped, 4–9 cm) |
| top (display window level) | 0.95–1.70 | 1–2% | 0.2–1% | ≤ 1% | chips along the door edges and along the vertical edges |
| roof (rounding) | 1.70–1.83 | 0.3–4% | 0.1–1% | ≤ 1% | edge wear on the rounding: a broken light strip along the front and side edges of the roof |

Number of chips per view: front ≈ 150 (≈ 65% small, 25% medium, 10% large), back ≈ 170 (counting the louvres; 4–6 real large flakes), side ≈ 80–90. Large chips — 1–3 per side, 5–10 cm, irregular "star-shaped" flakes (see the concept's back wall: 3 clearly visible flakes in the middle and at the top).

## Part by part (front)
### Display window (glowing window)
- Light raised frame; frame wear — along the outer edge, broken, 3–6 small chips around the perimeter; under the lower edge of the frame — 2–4 short drips 2–5 cm.
- Inside: glowing cold white background, two shelf rails, 6 bottles each (pink, peach, yellow-green), light caps. No wear or grime inside.

### Information panel (rectangle on the left under the display window)
- Recessed rectangle with a thin outline; edge wear on the outline (broken); **2–6 rust drips** from under the top edge of the outline, 3–8 cm; few chips on the flat surface (≤ 1%), 1–2 medium ones along the edge.

### Button panel and coin acceptor
- Four dark metal elements (selection button, coin acceptor with a vertical slot, return button, bronze-like coin return cup). The element housings are worn along the edges to light metal; **rust drips from under each element 3–8 cm** (rust ≈ 7–8% of the panel zone's area).
- Around the panel the body paint chips are medium, ragged (panel zone — up to 10–15% "light", including metal highlights).

### Dispensing tray (long opening at the bottom)
- Light frame, deep dark opening with a flap; the edges of the opening are crisp. Frame wear along the lower edge and corners; **3–6 drips 3–10 cm** from under the lower edge of the frame; chips on the frame ≈ 1–2%, small.

### Grille (small, bottom right)
- Short horizontal slits; 1–3 rust streaks from under the grille, 2–5 cm.

## Back
- Back wall with a recessed frame outline (gap around the perimeter), 4 screws in the corners, at the bottom three louvre blocks of 5 slats each.
- **Not empty:** 3–5 large/medium star-shaped flakes (5–10 cm) in the middle and upper part + 20–40 small ones; 5–10 drips from under the top edge of the outline and from under each louvre block (3–10 cm); olive grime at the bottom 15–35%.

## Sides
- Dark turquoise sheet; along the front edge — the door strip and seam. Chips 1–2.5%: small and medium along the vertical edges and at the seam, 1–2 large flakes per side (5–8 cm); rare short streaks (1–3 per side) from under the roof and at the seam; olive grime in the lower 5–10 cm (≈ 40% of the plinth zone).

## What not to do
- Even blots and "peas" of chips, equal drip spacing, long (> 15 cm) drips, green higher than 10 cm from the ground, blurred opening edges, sharp edges, bottles without caps/shelves, a grey glowing display window.
