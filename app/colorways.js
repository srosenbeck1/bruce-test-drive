/* Bruce Quick Look — choosing which supplied colourway of a design to print on a garment.

   Each design comes as its main artwork plus alternative colourways, all made by the Bruce design team. Nothing is
   recoloured here: for each garment colour, the page picks the colourway that stays visible on it.

   The tests are Bruce Builder's (Bruce Uniform Builder, version 1797291529-57e6):
     • two colours are "the same" when their RGB distance is under 70 (applyPreview, slot 'garment')
     • contrast is the WCAG ratio (BRUCE.color.contrast)
     • a main design colour needs contrast 2.4 on its ground (cpLookList, its "Quick looks")
   Rule: keep the main artwork unless part of it is the same colour as the garment, or, on a dark garment, its ink
   (weighted by how much of each colour there is) doesn't reach contrast 2.4. Otherwise use the colourway with the
   least ink the same colour as the garment, and among equals the one that stands out most. */
window.Colorways = (() => {
  /* ---- copied from Bruce Builder (BRUCE.color) ---- */
  function hexToRgb(hex) {
    const h = hex.replace('#', '');
    const n = parseInt(h.length === 3 ? h.split('').map((c) => c + c).join('') : h, 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }
  function luminance(hex) {
    const c = hexToRgb(hex).map((v) => {
      v /= 255;
      return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  }
  function contrast(a, b) {
    const l1 = luminance(a), l2 = luminance(b);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  }
  function distance(a, b) {
    const x = hexToRgb(a), y = hexToRgb(b);
    return Math.sqrt((x[0] - y[0]) ** 2 + (x[1] - y[1]) ** 2 + (x[2] - y[2]) ** 2);
  }
  /* ---- end of Builder code ---- */
  const SAME = 70;        // Builder: same colour
  const ALLOW = 0.04;     // a little ink may match (anti-aliasing, a tiny detail) without the design vanishing

  // share of a colourway's ink that is the same colour as the garment (colors: [[hex, share], …], from the artwork)
  const lost = (v, g) => v.colors.reduce((sum, [hex, share]) => sum + (distance(hex, g) < SAME ? share : 0), 0);
  // how strongly a colourway's ink stands out on a garment: the contrast of each colour, weighted by its share
  const reads = (v, g) => v.colors.reduce((sum, [hex, share]) => sum + share * Math.min(contrast(hex, g), 7), 0) / v.colors.reduce((s2, c) => s2 + c[1], 0);
  const MAIN_CONTRAST = 2.4;   // Builder quick looks: a main design colour needs contrast 2.4 on its ground
  const dark = (g) => luminance(g) < 0.18;
  function pick(variants, garment) {
    const ok = (i) => lost(variants[i], garment) < ALLOW;
    // the main artwork, unless part of it vanishes, or (on a dark garment) it doesn't stand out enough
    if (ok(0) && !(dark(garment) && reads(variants[0], garment) < MAIN_CONTRAST)) return 0;
    let best = 0, bl = Infinity, br = 0;
    variants.forEach((v, i) => {
      const l = lost(v, garment), r = reads(v, garment);
      if (l < bl - 0.02 || (Math.abs(l - bl) <= 0.02 && r > br)) { best = i; bl = l; br = r; }
    });
    return best;
  }
  // a background for showing a colourway on its own: light if it reads there, else the school colour, else black
  function ground(v, school) {
    const options = ['#ECEEF0', school.colors[0].hex, '#1E1F23'];
    return options.find((g) => lost(v, g) < ALLOW) || options.slice().sort((a, b) => lost(v, a) - lost(v, b))[0];
  }
  return { pick, ground, lost, contrast, distance };
})();
