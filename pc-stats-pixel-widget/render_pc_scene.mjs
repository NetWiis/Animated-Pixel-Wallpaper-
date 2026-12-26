// Génère la scène pixel-art tramée (Bayer 8x8 + palette OKLab identique à Météo pixel)
// représentant un bureau PC animé (fenêtre sur ciel selon l'heure, tour vitrée avec ventilateurs, écran, routeur Wi-Fi, tasse).
// Usage : cjs -m render_pc_scene.mjs <outPath> <hour 0..23> <loadState normal|warm|hot> <frames>
import GLib from "gi://GLib";

const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
const hash = (x, y = 0) => { let h = Math.imul(x | 0, 374761393) ^ Math.imul(y | 0, 668265263); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const noise = (x, y) => { const i = Math.floor(x), j = Math.floor(y), u = smooth(0, 1, x - i), v = smooth(0, 1, y - j); return lerp(lerp(hash(i, j), hash(i + 1, j), u), lerp(hash(i, j + 1), hash(i + 1, j + 1), u), v); };
const fbm = (x, y) => noise(x, y) * 0.55 + noise(x * 2.1 + 7, y * 2.1 + 3) * 0.28 + noise(x * 4.3 + 1, y * 4.3 + 9) * 0.17;
const BAYER = Array.from({ length: 64 }, (_, i) => { let x = i & 7, y = i >> 3, v = 0; for (let b = 0; b < 3; b++) { const p = (x >> b) & 1, q = (y >> b) & 1; v |= ((p ^ q) << (5 - 2 * b)) | (q << (4 - 2 * b)); } return (v + 0.5) / 64; });

// Mélange de couleurs OKLab identique à Météo pixel pour harmonie parfaite des deux widgets sur le bureau
const lin = c => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const gam = c => (c <= 0.0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - 0.055);
const lab = h => {
  const [r, g, b] = [0, 2, 4].map(i => lin(parseInt(h.slice(i, i + 2), 16) / 255));
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [
    0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s,
    1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
    0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s,
  ];
};
const rgb = ([L, a, b]) => {
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
  const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
  const s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
  return [
    4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
    -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s,
  ].map(c => Math.round(clamp(gam(clamp(c))) * 255));
};
const mix = (a, b, t) => a.map((v, i) => lerp(v, b[i], t));
const inks = s => s.split(" ").map(lab);

const FAIR = [
  [0, "071226 11284a 1d4673 5c90ae f5e6b8"],
  [4.4, "0a142a 1a2c54 38507e 8a94ac f7e2ba"],
  [5.3, "191d3c 543158 ad4d62 ee8c6c ffe0b0"],
  [6.4, "222848 8c3d58 d4626a f8ab7c ffedc8"],
  [7.6, "1c3650 47687e 8fa79c f5c994 fff1d0"],
  [9.5, "0c3450 14699c 46a6c6 a8dcd8 fff6dc"],
  [13, "0a3150 0d619e 2c98ca 8fd6e2 fff8e0"],
  [16.4, "0f3650 1c6c96 55a8ba c8dcc0 fff3d2"],
  [17.8, "1b3248 5a5a68 c08a62 f5c37c ffeec0"],
  [18.9, "2a1a2e 93332f dc642e f7a746 ffe7a4"],
  [20, "22152e 74253f c5452f f28a3c ffdc90"],
  [20.9, "14173a 40295c 8f3f6a dc735e ffd09c"],
  [22, "0a1430 1a2a56 31507e 7492ae f6e2b8"],
  [24, "071226 11284a 1d4673 5c90ae f5e6b8"],
].map(([h, s]) => [h, inks(s)]);

const nightOf = H => 1 - smooth(4.8, 6.8, H) * (1 - smooth(19.6, 21.4, H));
const inksAt = (H, loadMode) => {
  let i = 0;
  while (i < FAIR.length - 2 && H >= FAIR[i + 1][0]) i++;
  const t = clamp((H - FAIR[i][0]) / (FAIR[i + 1][0] - FAIR[i][0]));
  const base = FAIR[i][1].map((c, k) => mix(c, FAIR[i + 1][1][k], t));
  if (loadMode === "hot") {
    const hot = inks("1c0d18 521824 9c2c30 e66e45 ffe6c2");
    return base.map((c, n) => mix(c, hot[n], 0.65));
  }
  if (loadMode === "warm") {
    const warm = inks("14192d 3a3252 7e5668 d8986c fff0ca");
    return base.map((c, n) => mix(c, warm[n], 0.35));
  }
  return base;
};

function renderPcFrame(W, H, hour, loadMode, phaseU) {
  const T = new Float32Array(W * H);
  const A = new Uint8Array(W * H); // 1 rouge, 2 jaune, 3 lampe/écran chaud, 4 ocre/bois, 5 vert
  const night = nightOf(hour);
  const low = Math.max(0, 1 - Math.abs(hour - 6.2) / 2, 1 - Math.abs(hour - 19.8) / 2);

  const inside = (x, y) => x >= 0 && y >= 0 && x < W && y < H;
  const set = (x, y, t, a = 0) => {
    x = Math.round(x); y = Math.round(y);
    if (inside(x, y)) { T[y * W + x] = clamp(t, 0, 4); A[y * W + x] = a; }
  };
  const add = (x, y, dt) => {
    x = Math.round(x); y = Math.round(y);
    if (inside(x, y)) T[y * W + x] = clamp(T[y * W + x] + dt, 0, 4);
  };
  const box = (x0, y0, w, h, t, a = 0) => {
    for (let y = Math.round(y0); y < Math.round(y0 + h); y++)
      for (let x = Math.round(x0); x < Math.round(x0 + w); x++) set(x, y, t, a);
  };

  // 1. Mur de la pièce (tons doux tramés avec halo d'écran et lumière de la fenêtre)
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const grain = (noise(x / 18, y / 10) - 0.5) * 0.25;
      let t = lerp(0.85, 1.55, y / H) - night * 0.35 + grain;
      // Halo doux autour du moniteur et de la fenêtre
      const dMon = Math.hypot((x - 114) / 55, (y - 80) / 38);
      if (dMon < 1.3) t += (1.3 - dMon) * (night > 0.4 ? 0.85 : 0.35);
      T[y * W + x] = clamp(t, 0.25, 3.4);
    }
  }

  // 2. Grande fenêtre panoramique donnant sur le ciel (x = 14..156, y = 42..100)
  // Placée sous le titre en haut à gauche pour laisser le texte parfaitement lisible !
  const wx0 = 14, wy0 = 44, ww = 140, wh = 56, whz = wy0 + 38;
  box(wx0 - 3, wy0 - 3, ww + 6, wh + 6, night > 0.5 ? 0.55 : 1.15); // cadre extérieur
  box(wx0 - 1, wy0 - 1, ww + 2, wh + 2, night > 0.5 ? 1.2 : 2.2);

  const isSun = hour >= 5.5 && hour <= 20.5;
  const kArc = isSun ? (hour - 6) / 14 : ((hour + 24 - 20.5) % 24) / 9;
  const sx = wx0 + ww * lerp(0.82, 0.18, clamp(kArc));
  const sy = whz - 6 - Math.sin(Math.PI * clamp(kArc)) * 22;

  for (let y = wy0; y < wy0 + wh; y++) {
    for (let x = wx0; x < wx0 + ww; x++) {
      if (y < whz) {
        const v = (y - wy0) / (whz - wy0);
        let t = lerp(1.05, night > 0.6 ? 2.15 : 3.05, v ** 1.5);
        const d = Math.hypot(x - sx, (y - sy) * 1.1);
        t += (isSun ? 1.4 : 0.9) * Math.exp(-d / (isSun ? 22 : 13));
        set(x, y, clamp(t, 0.4, 3.85));
      } else {
        // Reflet urbain / horizon lointain
        const v = (y - whz) / (wy0 + wh - whz);
        set(x, y, clamp(lerp(1.5, 0.9, v) - night * 0.35, 0.3, 3.0));
      }
    }
  }

  // Étoiles la nuit dans la fenêtre
  if (night > 0.35) {
    for (let i = 0; i < 28; i++) {
      const x = wx0 + 3 + Math.floor(hash(i, 11) * (ww - 6));
      const y = wy0 + 2 + Math.floor(hash(i, 22) * (whz - wy0 - 8));
      const twinkle = 0.5 + 0.5 * Math.sin(phaseU * Math.PI * 2 + i * 1.7);
      if (hash(i, 33) < night) set(x, y, 2.5 + twinkle * 1.4);
    }
  }

  // Soleil ou lune dans la fenêtre
  const rSun = isSun ? 6.5 : 5.2;
  for (let y = Math.floor(sy - rSun); y <= Math.ceil(sy + rSun); y++) {
    for (let x = Math.floor(sx - rSun); x <= Math.ceil(sx + rSun); x++) {
      if (x >= wx0 && x < wx0 + ww && y >= wy0 && y < whz && Math.hypot(x - sx, y - sy) <= rSun) {
        set(x, y, 4.0);
      }
    }
  }

  // Nuages doux qui défilent dehors
  for (const [u0, vy, cw, seed] of [[0.18, 0.48, 18, 2], [0.64, 0.36, 22, 7]]) {
    const cx = wx0 + (((u0 + phaseU * 0.08) % 1.0) * ww);
    const cy = wy0 + (whz - wy0) * vy;
    for (let y = Math.floor(cy - 5); y <= Math.ceil(cy + 2); y++) {
      for (let x = Math.floor(cx - cw * 0.6); x <= Math.ceil(cx + cw * 0.6); x++) {
        if (x < wx0 || x >= wx0 + ww || y < wy0 || y >= whz) continue;
        const dx = (x - cx) / (cw * 0.55), dy = (y - cy) / 4.2;
        const puff = Math.hypot(dx, dy) - 0.18 * Math.sin(dx * 5 + seed);
        if (puff < 1.0) set(x, y, night > 0.5 ? 2.1 : 3.6 - dy * 0.4);
      }
    }
  }

  // Skyline de ville au loin à travers la fenêtre
  for (let x = wx0, i = 0; x < wx0 + ww; i++) {
    const bw = 6 + Math.floor(hash(i, 41) * 9);
    const bh = 6 + Math.floor(hash(i, 42) * 16);
    const wEnd = Math.min(wx0 + ww, x + bw);
    box(x, whz - bh, wEnd - x, bh + 18, clamp(1.25 - night * 0.55 + hash(i, 43) * 0.4, 0.35, 2.4));
    for (let wy = whz - bh + 2; wy < whz + 8; wy += 3) {
      for (let wx = x + 1; wx < wEnd - 1; wx += 3) {
        if ((night > 0.3 || low > 0.4) && hash(wx, wy) > 0.48) set(wx, wy, 3.8, 3);
      }
    }
    x += bw;
  }

  // Croisillons de la fenêtre + rebord
  box(wx0 + Math.floor(ww * 0.5), wy0, 2, wh, night > 0.5 ? 0.6 : 1.3);
  box(wx0 - 5, wy0 + wh, ww + 10, 3, night > 0.5 ? 1.4 : 2.6, 4);

  // Petite plante verte en pot sur le rebord gauche
  box(22, 92, 9, 8, 2.3, 1);
  box(21, 91, 11, 2, 2.7, 1);
  for (const [dx, dy, r] of [[-2, -4, 3.5], [3, -5, 4], [0, -8, 3.5]]) {
    for (let b = -r; b <= r; b++)
      for (let a = -r; a <= r; a++)
        if (Math.hypot(a, b) <= r) set(26 + dx + a, 91 + dy + b, 2.2 - b * 0.2, 5);
  }

  // 3. Plateau du bureau (y = 112..134)
  for (let y = 110; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const v = (y - 110) / (H - 110);
      set(x, y, y < 114 ? (night > 0.5 ? 1.5 : 2.4) : lerp(0.8, 0.0, smooth(0.05, 0.75, v)), y < 115 ? 4 : 0);
    }
  }

  // 4. Routeur Wi-Fi à gauche (x = 38..66, y = 102..111) + ondes animées
  box(40, 104, 24, 7, 0.8);
  box(41, 105, 22, 2, 1.6);
  // Antennes
  for (let i = 0; i < 11; i++) {
    set(43 - i * 0.15, 104 - i, 0.9);
    set(61 + i * 0.15, 104 - i, 0.9);
  }
  // LEDs clignotantes du routeur
  const blink = Math.floor(phaseU * 6) % 2 === 0;
  set(45, 108, 4, 5);
  if (blink) set(49, 108, 4, 3);
  set(53, 108, 4, 2);
  // Ondes radio pixel
  const waveStep = Math.floor(phaseU * 3) % 3;
  for (let r = 3 + waveStep * 2; r <= 9; r += 4) {
    for (let a = -0.8; a <= 0.8; a += 0.25) {
      set(52 + Math.sin(a) * r, 93 - Math.cos(a) * r * 0.7, 3.6, 3);
    }
  }

  // 5. Moniteur PC central (x = 76..148, y = 62..103)
  // Pied + socle
  box(108, 102, 8, 8, 0.7);
  box(98, 109, 28, 3, 1.3);
  // Coque écran
  box(75, 61, 74, 42, 0.55);
  box(76, 62, 72, 40, 1.15);
  // Dalle lumineuse intérieure (x = 79..145, y = 65..98) -> Python y superposera aussi la vraie courbe CPU live !
  for (let y = 65; y < 98; y++) {
    for (let x = 79; x < 145; x++) {
      const grid = (x % 8 === 0 || y % 6 === 0) ? 0.22 : 0;
      set(x, y, 1.35 + grid + ((98 - y) / 33) * 0.45);
    }
  }
  // Barre de titre rétro sur le mini-écran
  box(79, 65, 66, 4, 2.8);
  set(81, 67, 4, 1); set(84, 67, 4, 2); set(87, 67, 4, 5);
  // Clavier mécanique pixel devant l'écran
  box(84, 112, 54, 4, 1.5);
  for (let kx = 86; kx < 136; kx += 3) set(kx, 113, 3.4, (kx % 9 === 0) ? 2 : 0);

  // 6. Tasse de café fumante (x = 155..166, y = 101..111)
  box(156, 102, 9, 9, 3.5);
  box(157, 103, 7, 7, 3.1, 1);
  box(165, 104, 2, 5, 3.2);
  // Vapeur animée
  for (let s = 0; s < 6; s++) {
    const sxw = 160 + Math.sin(phaseU * Math.PI * 2 + s * 0.9) * 1.6;
    set(sxw, 100 - s * 1.6, 3.5 - s * 0.35);
  }

  // 7. Tour PC vitrée à droite (x = 178..238, y = 54..112) — juste sous les grands chiffres pixel !
  box(178, 54, 60, 58, 0.55); // châssis sombre
  box(180, 56, 56, 54, 1.05); // chanfrein
  // Vitre latérale laissant voir les composants (x = 183..221, y = 59..106)
  box(183, 59, 39, 47, 0.75);
  // Carte mère + radiateur CPU + barrettes RAM RGB
  box(186, 63, 18, 16, 1.45);
  box(190, 66, 10, 10, 2.5); // waterblock CPU
  set(194, 70, 4, loadMode === "hot" ? 1 : 3);
  set(195, 70, 4, loadMode === "hot" ? 1 : 3);
  set(194, 71, 4, loadMode === "hot" ? 1 : 3);
  set(195, 71, 4, loadMode === "hot" ? 1 : 3);
  // 2 barrettes RAM lumineuses
  for (let ry = 64; ry < 77; ry++) {
    const glow = ((ry + Math.floor(phaseU * 8)) % 4 === 0) ? 2 : 3;
    set(207, ry, 3.8, glow);
    set(210, ry, 3.8, loadMode === "hot" ? 1 : 5);
  }
  // Carte graphique (GPU) horizontale avec liseré lumineux
  box(185, 83, 34, 8, 1.65);
  box(186, 85, 22, 2, 3.9, loadMode === "hot" ? 1 : 2);
  // Alimentation bas de tour
  box(185, 95, 20, 9, 0.95);

  // 2 Ventilateurs animés en façade droite de la tour (cx = 229, cy = 70 et cy = 92)
  const drawFan = (cx, cy, r, angleOffset) => {
    for (let y = -r - 1; y <= r + 1; y++) {
      for (let x = -r - 1; x <= r + 1; x++) {
        const d = Math.hypot(x, y);
        if (d <= r + 1 && d >= r - 0.3) {
          set(cx + x, cy + y, 2.9, loadMode === "hot" ? 1 : 3);
        } else if (d < r - 0.3) {
          const ang = Math.atan2(y, x) - phaseU * Math.PI * 2 + angleOffset;
          const blade = Math.sin(ang * 3 + d * 0.45);
          if (d < 2.0) set(cx + x, cy + y, 3.6);
          else if (blade > 0.25) set(cx + x, cy + y, 3.2, loadMode === "hot" ? 1 : 0);
          else set(cx + x, cy + y, 0.85);
        }
      }
    }
  };
  drawFan(228, 70, 8, 0.0);
  drawFan(228, 92, 8, 1.05);

  // Bouton power & LED disque au sommet de la tour
  set(226, 57, 4, 5);
  if (Math.floor(phaseU * 4) % 2 === 0) set(230, 57, 4, 1);

  // 8. Silhouette sombre de premier plan (y = 118..134) se fondant à 100% dans le bandeau stats (ton 0)
  for (let x = 0; x < W; x++) {
    const edge = 121 + Math.sin(x / 24) * 2.2 + Math.cos(x / 11) * 1.1;
    for (let y = Math.round(edge); y < H; y++) {
      set(x, y, 0, 0);
    }
  }

  // Palette 5 encres + accents identique à Météo pixel
  const P = inksAt(hour, loadMode);
  const dim = 0.12 + night * 0.42 + low * 0.08;
  const pal = [
    ...P,
    mix(lab("d8402c"), P[1], dim), // 5: accent 1 rouge
    mix(lab("f6c445"), P[2], dim), // 6: accent 2 jaune
    lab("ffd05a"),                 // 7: accent 3 lampe/LED chaude
    ...[[1, "7d6a52"], [2, "bd9a66"], [3, "ecd3a0"]].map(([i, c]) => mix(P[i], lab(c), 0.72 * (1 - night * 0.65))), // 8..10: accent 4 bois/ocre
    ...[[1, "1f5136"], [2, "4c8f45"], [3, "a5c764"]].map(([i, c]) => mix(P[i], lab(c), 0.80 * (1 - night * 0.55))), // 11..13: accent 5 vert
  ].map(rgb);

  const out = new Uint8Array(W * H);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const i = y * W + x;
      const v = Math.min(4, Math.floor(T[i] + BAYER[(y & 7) * 8 + (x & 7)]));
      const acc = A[i];
      out[i] = acc >= 4 ? (v > 0 && v < 4 ? (acc === 4 ? 7 : 10) + v : v) : acc ? 4 + acc : v;
    }
  }
  return { data: out, pal };
}

const [outPath, hourStr = "12", loadMode = "normal", framesStr = "12"] = ARGV;
const W = 257, H = 134;
const hour = Number(hourStr) || 12;
const numFrames = Math.max(1, Number(framesStr) || 12);

const framePixels = W * H;
const frameBytes = framePixels * 4;
const total = new Uint8Array(16 + numFrames * frameBytes);
const dv = new DataView(total.buffer);
dv.setUint32(0, W, true);
dv.setUint32(4, H, true);
dv.setUint32(8, numFrames, true);

for (let f = 0; f < numFrames; f++) {
  const u = numFrames > 1 ? f / numFrames : 0;
  const out = renderPcFrame(W, H, hour, loadMode, u);
  if (f === 0) {
    const [gr, gg, gb] = out.pal[0];
    dv.setUint32(12, (gr << 16) | (gg << 8) | gb, true);
  }
  const pal = out.pal;
  const idx = out.data;
  const baseOffset = 16 + f * frameBytes;
  for (let i = 0; i < framePixels; i++) {
    const c = pal[idx[i]];
    const o = baseOffset + i * 4;
    total[o] = c[2];     // B
    total[o + 1] = c[1]; // G
    total[o + 2] = c[0]; // R
    total[o + 3] = 255;  // A
  }
}

GLib.file_set_contents(outPath, total);
