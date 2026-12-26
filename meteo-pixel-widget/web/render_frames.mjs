// Génère une séquence de trames BGRA32 (format natif Cairo ARGB32 little-endian) sur disque pour GTK3/Cairo.
// Usage : cjs -m render_frames.mjs <outPath> <formatKey> <place> <sky> <hour> <frames>
import GLib from "gi://GLib";
import { render } from "./engine/scene.mjs";
import { FORMATS } from "./engine/formats.mjs";
import { smooth, lerp } from "./engine/base.mjs";

const [outPath, fmtKey = "l", place = "campagne", sky = "clear", hourStr = "12", framesStr = "20"] = ARGV;
const fmt = FORMATS[fmtKey] || FORMATS.l;
const hour = Number(hourStr) || 0;
const numFrames = Math.max(1, Number(framesStr) || 1);

// Période de boucle fluide (4 secondes)
const period = 4.0;
const framePixels = fmt.W * fmt.H;
const frameBytes = framePixels * 4;
// Header : 16 octets [W u32, H u32, numFrames u32, groundRGB packed u32]
const total = new Uint8Array(16 + numFrames * frameBytes);
const dv = new DataView(total.buffer);
dv.setUint32(0, fmt.W, true);
dv.setUint32(4, fmt.H, true);
dv.setUint32(8, numFrames, true);

// Pré-calcul de t=0 et t=period pour fondre doucement la fin de boucle sans saut visuel
let firstOut = null;
for (let f = 0; f < numFrames; f++) {
  const u = numFrames > 1 ? f / numFrames : 0;
  const t = u * period;
  const arrive = numFrames > 1 && place === "gare" ? 0.55 + 0.45 * smooth(0, 0.5, u) : 1;
  const out = render({ ...fmt, place, sky, hour, t, arrive });
  if (f === 0) {
    firstOut = out;
    const [gr, gg, gb] = out.pal[0];
    dv.setUint32(12, (gr << 16) | (gg << 8) | gb, true);
  }

  const pal = out.pal;
  const idx = out.data;
  const baseOffset = 16 + f * frameBytes;

  // En format Cairo.FORMAT_ARGB32 sur x86_64 little-endian, chaque pixel est [B, G, R, A]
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
