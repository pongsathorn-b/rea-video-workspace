// True 3D perspective theater stage for infinite-slice:
//   - Warm damask terracotta theater walls + glowing vintage brass sconces
//   - Raised wood & brass cutting counter + parquet theater floor
//   - 6 tiered 3D stadium seating rows with 70+ uniquely hand-illustrated audience members
//     (varied head shapes, 10 hairstyles, glasses, hats, scarves, organic ink outlines, staggered expressions)
//   - 3D golden pedestal podium on the stage left with in-scene illustrated Chef Chop (real perspective & shadows)
// All painted once onto CanvasTextures at startup -> fast on CPU SwiftShader, zero flat 2D DOM sticker bars!
import * as THREE from 'three';

function mkRng(seed) {
  let a = (seed >>> 0) || 1;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), a | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function makeCanvasTex(w, h, draw, { repeat = [1, 1], alpha = false } = {}) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  if (repeat[0] !== 1 || repeat[1] !== 1) {
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(...repeat);
  }
  t.anisotropy = 4;
  return { tex: t, canvas: c };
}

// ------------------------------------------------------------------ painterly theater textures
function makeWallpaperTex(seed) {
  const r = mkRng(seed + 101);
  return makeCanvasTex(512, 512, (g, w, h) => {
    const gr = g.createLinearGradient(0, 0, 0, h);
    gr.addColorStop(0, '#7c342e');
    gr.addColorStop(0.55, '#a84f44');
    gr.addColorStop(1, '#6d2a25');
    g.fillStyle = gr;
    g.fillRect(0, 0, w, h);
    // subtle vertical baroque wallpaper stripes
    for (let x = 0; x < w; x += 32) {
      g.fillStyle = (x / 32) % 2 === 0 ? 'rgba(255,214,175,0.06)' : 'rgba(40,10,8,0.08)';
      g.fillRect(x, 0, 16, h);
    }
    // subtle diamond damask motif
    g.strokeStyle = 'rgba(255,220,175,0.08)';
    g.lineWidth = 2;
    for (let y = 0; y < h; y += 64) {
      for (let x = 0; x < w; x += 64) {
        const ox = (y / 64) % 2 ? 32 : 0;
        g.beginPath();
        g.moveTo(x + ox, y - 16); g.lineTo(x + ox + 14, y);
        g.lineTo(x + ox, y + 16); g.lineTo(x + ox - 14, y); g.closePath();
        g.stroke();
      }
    }
    // warm painterly paper grain
    for (let i = 0; i < 4500; i++) {
      g.fillStyle = r() > 0.5 ? 'rgba(255,235,200,0.04)' : 'rgba(20,5,5,0.05)';
      g.fillRect(r() * w, r() * h, 2, 2);
    }
  }, { repeat: [4, 2] }).tex;
}

function makeParquetTex(seed) {
  const r = mkRng(seed + 202);
  return makeCanvasTex(1024, 1024, (g, w, h) => {
    g.fillStyle = '#5e3c24';
    g.fillRect(0, 0, w, h);
    const ph = 48;
    for (let row = 0; row < h / ph; row++) {
      const y = row * ph;
      let x = -(row % 3) * 84;
      while (x < w) {
        const pw = 180 + Math.floor(r() * 140);
        const shade = (r() - 0.5) * 26;
        g.fillStyle = `rgb(${112 + shade | 0}, ${74 + shade * 0.7 | 0}, ${46 + shade * 0.45 | 0})`;
        g.fillRect(x + 2, y + 2, pw - 4, ph - 4);
        // subtle wood grain inside each plank
        g.strokeStyle = 'rgba(42,22,10,0.16)';
        g.lineWidth = 1.5;
        for (let k = 0; k < 5; k++) {
          const gy = y + 6 + k * 8 + r() * 3;
          g.beginPath(); g.moveTo(x + 3, gy); g.lineTo(x + pw - 3, gy + (r() - 0.5) * 3); g.stroke();
        }
        x += pw;
      }
    }
  }, { repeat: [3, 3] }).tex;
}

function makeGoldPodiumTex(seed) {
  const r = mkRng(seed + 303);
  return makeCanvasTex(256, 256, (g, w, h) => {
    const gr = g.createLinearGradient(0, 0, w, h);
    gr.addColorStop(0, '#f3ca5b');
    gr.addColorStop(0.5, '#d99e32');
    gr.addColorStop(1, '#f6d573');
    g.fillStyle = gr;
    g.fillRect(0, 0, w, h);
    for (let i = 0; i < 1600; i++) {
      g.fillStyle = r() > 0.5 ? 'rgba(255,250,210,0.12)' : 'rgba(110,65,12,0.1)';
      g.fillRect(r() * w, r() * h, 3, 2);
    }
    g.strokeStyle = 'rgba(92,54,14,0.45)';
    g.lineWidth = 8;
    g.strokeRect(10, 10, w - 20, h - 20);
  }).tex;
}

// ------------------------------------------------------------------ hand-illustrated audience member painter
const SKIN_TONES = ['#fce0c8', '#f6cfa9', '#eab98c', '#d59a6e', '#b5784d', '#8c5634', '#f9d7bd', '#e4ac80'];
const HAIR_COLS = ['#261b18', '#4a2e1d', '#7a4a24', '#c9933b', '#9e3b24', '#d8d2cb', '#3c3340', '#5e3c28'];
const SHIRT_COLS = ['#8c2d38', '#3c5a78', '#35695b', '#c48f36', '#6b4c7a', '#b5573b', '#4d6b47', '#5a4e47', '#9c4152', '#3a4f66', '#d1b98e'];

function drawCrowdPerson(g, cx, cy, scale, p, mood, phase) {
  g.save();
  g.translate(cx, cy);
  g.rotate(p.tilt + Math.sin(phase) * (mood === 'hype' ? 0.08 : 0.025));
  g.scale(scale, scale);

  const ink = '#241714';
  g.lineJoin = 'round';
  g.lineCap = 'round';

  // cozy shoulders & torso (varied neckline: sweater, collar, scarf, vest)
  g.fillStyle = p.shirt;
  g.strokeStyle = ink;
  g.lineWidth = 3.2;
  g.beginPath();
  g.moveTo(-30, 52);
  g.quadraticCurveTo(-28, 12, -12, 8);
  g.lineTo(12, 8);
  g.quadraticCurveTo(28, 12, 30, 52);
  g.closePath();
  g.fill();
  g.stroke();

  // shirt detail (collar / stripes / scarf)
  if (p.detail === 0) {
    g.fillStyle = '#f4eadc';
    g.beginPath(); g.moveTo(-10, 10); g.lineTo(0, 22); g.lineTo(10, 10); g.closePath(); g.fill(); g.stroke();
  } else if (p.detail === 1) {
    g.fillStyle = p.accent;
    g.beginPath(); g.roundRect(-16, 10, 32, 11, 5); g.fill(); g.stroke();
  } else if (p.detail === 2) {
    g.strokeStyle = 'rgba(255,245,230,0.35)'; g.lineWidth = 3;
    for (let y = 22; y < 48; y += 9) { g.beginPath(); g.moveTo(-22, y); g.lineTo(22, y); g.stroke(); }
    g.strokeStyle = ink; g.lineWidth = 3.2;
  }

  // back hair (for bob / long / curly styles)
  if (p.hairStyle === 1 || p.hairStyle === 4 || p.hairStyle === 6) {
    g.fillStyle = p.hair;
    g.beginPath();
    if (p.hairStyle === 1) g.ellipse(0, -14, 30, 30, 0, 0, Math.PI * 2); // afro / curly
    else if (p.hairStyle === 4) g.roundRect(-27, -24, 54, 44, 16);        // bob cut
    else { g.ellipse(0, -10, 27, 32, 0, 0, Math.PI * 2); }                // long wavy
    g.fill(); g.stroke();
  }

  // ears
  g.fillStyle = p.skin;
  g.beginPath(); g.arc(-p.rx + 1, -14, 5.5, 0, Math.PI * 2); g.fill(); g.stroke();
  g.beginPath(); g.arc(p.rx - 1, -14, 5.5, 0, Math.PI * 2); g.fill(); g.stroke();

  // varied head shape (oval, round, slightly pear/cheeky)
  g.fillStyle = p.skin;
  g.beginPath();
  g.ellipse(0, -16, p.rx, p.ry, 0, 0, Math.PI * 2);
  g.fill();
  // soft painterly cheek & chin shadow
  g.fillStyle = 'rgba(130,55,35,0.12)';
  g.beginPath(); g.ellipse(0, -4, p.rx * 0.85, p.ry * 0.45, 0, 0.1, Math.PI - 0.1); g.fill();
  g.strokeStyle = ink; g.lineWidth = 3.2;
  g.beginPath(); g.ellipse(0, -16, p.rx, p.ry, 0, 0, Math.PI * 2); g.stroke();

  // rosy blush
  g.fillStyle = 'rgba(225,105,95,0.32)';
  g.beginPath(); g.ellipse(-11, -10, 5, 3, 0, 0, Math.PI * 2); g.fill();
  g.beginPath(); g.ellipse(11, -10, 5, 3, 0, 0, Math.PI * 2); g.fill();

  // individualized expressions (never all clones!)
  const localMood = p.reactGroup === 0 ? mood : (p.reactGroup === 1 ? (mood === 'calm' ? 'smile' : mood) : 'smile');
  g.fillStyle = ink; g.strokeStyle = ink;
  if (localMood === 'shock' || (localMood === 'hype' && p.id % 3 === 0)) {
    g.fillStyle = '#fff'; g.lineWidth = 2.4;
    g.beginPath(); g.arc(-8, -18, 4.8, 0, Math.PI * 2); g.fill(); g.stroke();
    g.beginPath(); g.arc(8, -18, 4.8, 0, Math.PI * 2); g.fill(); g.stroke();
    g.fillStyle = ink;
    g.beginPath(); g.arc(-8, -18, 2.2, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.arc(8, -18, 2.2, 0, Math.PI * 2); g.fill();
    // open O mouth
    g.fillStyle = '#5a1e24';
    g.beginPath(); g.ellipse(0, -6, 4.8, 6.2, 0, 0, Math.PI * 2); g.fill(); g.stroke();
  } else if (localMood === 'cry' && p.id % 2 === 0) {
    g.lineWidth = 2.6;
    g.beginPath(); g.moveTo(-12, -21); g.lineTo(-5, -17); g.lineTo(-12, -14); g.stroke();
    g.beginPath(); g.moveTo(12, -21); g.lineTo(5, -17); g.lineTo(12, -14); g.stroke();
    g.fillStyle = '#6ad4ff';
    g.beginPath(); g.ellipse(-9, -9, 2.6, 5.5, 0.2, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.ellipse(9, -9, 2.6, 5.5, -0.2, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.arc(0, -4, 5, Math.PI * 1.15, Math.PI * 1.85); g.stroke();
  } else if (localMood === 'cheer' || (localMood === 'hype' && p.id % 2 === 1)) {
    g.lineWidth = 2.6;
    g.beginPath(); g.arc(-8, -17, 4.5, Math.PI * 1.1, Math.PI * 1.9); g.stroke();
    g.beginPath(); g.arc(8, -17, 4.5, Math.PI * 1.1, Math.PI * 1.9); g.stroke();
    g.fillStyle = '#fff';
    g.beginPath(); g.arc(0, -9, 7, 0.05, Math.PI - 0.05); g.closePath(); g.fill(); g.stroke();
  } else {
    // warm dot eyes + varied smiles/smirks
    g.beginPath(); g.arc(-8, -18, 2.8, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.arc(8, -18, 2.8, 0, Math.PI * 2); g.fill();
    g.lineWidth = 2.4;
    if (p.id % 3 === 0) {
      g.fillStyle = '#fff';
      g.beginPath(); g.arc(0, -9, 6.2, 0.1, Math.PI - 0.1); g.closePath(); g.fill(); g.stroke();
    } else {
      g.beginPath(); g.arc(0, -10, 6, 0.2, Math.PI - 0.2); g.stroke();
    }
  }

  // optional facial hair
  if (p.beard === 1) {
    g.fillStyle = p.hair;
    g.beginPath(); g.ellipse(-5, -10, 6, 2.6, -0.2, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.ellipse(5, -10, 6, 2.6, 0.2, 0, Math.PI * 2); g.fill();
  } else if (p.beard === 2) {
    g.fillStyle = p.hair;
    g.beginPath(); g.arc(0, -11, p.rx * 0.78, 0.15, Math.PI - 0.15); g.fill();
  }

  // optional spectacles / glasses (iconic theater detail!)
  if (p.glasses) {
    g.strokeStyle = p.glasses === 2 ? '#c49438' : '#241714';
    g.lineWidth = 2.4;
    g.fillStyle = 'rgba(255,252,240,0.22)';
    g.beginPath(); g.arc(-8.5, -18, 6.8, 0, Math.PI * 2); g.fill(); g.stroke();
    g.beginPath(); g.arc(8.5, -18, 6.8, 0, Math.PI * 2); g.fill(); g.stroke();
    g.beginPath(); g.moveTo(-1.7, -18); g.lineTo(1.7, -18); g.stroke();
  }

  // 8 distinct front hairstyles & hats
  g.fillStyle = p.hair; g.strokeStyle = ink; g.lineWidth = 2.8;
  if (p.hairStyle === 0) { // swept side-part
    g.beginPath(); g.arc(0, -20, p.rx + 1, Math.PI, Math.PI * 2);
    g.quadraticCurveTo(6, -24, -p.rx - 1, -20); g.fill(); g.stroke();
  } else if (p.hairStyle === 1) { // curly top tufts
    for (const [hx, hy, hr] of [[-14, -34, 9], [0, -39, 10], [14, -34, 9]]) {
      g.beginPath(); g.arc(hx, hy, hr, 0, Math.PI * 2); g.fill(); g.stroke();
    }
  } else if (p.hairStyle === 2) { // cozy knit beanie
    g.fillStyle = p.accent;
    g.beginPath(); g.arc(0, -25, p.rx + 1, Math.PI, Math.PI * 2); g.closePath(); g.fill(); g.stroke();
    g.beginPath(); g.roundRect(-p.rx - 2, -30, (p.rx + 2) * 2, 8, 4); g.fill(); g.stroke();
    g.beginPath(); g.arc(0, -47, 5, 0, Math.PI * 2); g.fill(); g.stroke();
  } else if (p.hairStyle === 3) { // side tufts (balding grandpa)
    g.beginPath(); g.arc(-p.rx + 2, -24, 6, 0, Math.PI * 2); g.fill(); g.stroke();
    g.beginPath(); g.arc(p.rx - 2, -24, 6, 0, Math.PI * 2); g.fill(); g.stroke();
  } else if (p.hairStyle === 4 || p.hairStyle === 6) { // bangs
    g.beginPath(); g.arc(0, -21, p.rx + 1, Math.PI * 1.05, Math.PI * 1.95);
    g.lineTo(10, -25); g.lineTo(0, -29); g.lineTo(-10, -25); g.closePath(); g.fill(); g.stroke();
  } else if (p.hairStyle === 5) { // top bun
    g.beginPath(); g.arc(0, -43, 10, 0, Math.PI * 2); g.fill(); g.stroke();
    g.beginPath(); g.arc(0, -22, p.rx, Math.PI * 1.08, Math.PI * 1.92); g.closePath(); g.fill(); g.stroke();
  } else if (p.hairStyle === 7) { // theater beret / cap
    g.fillStyle = p.accent;
    g.beginPath(); g.ellipse(-2, -35, 25, 11, -0.15, 0, Math.PI * 2); g.fill(); g.stroke();
  }

  // occasional hand-drawn cardboard reaction sign (only 1-2 people in front rows during peak moments)
  if (p.signText && (mood === 'hype' || mood === 'shock' || mood === 'cry' || mood === 'cheer')) {
    g.save();
    g.translate(22, -46);
    g.rotate(0.14);
    g.strokeStyle = '#c29252'; g.lineWidth = 4;
    g.beginPath(); g.moveTo(0, 14); g.lineTo(0, 48); g.stroke();
    g.fillStyle = '#fff9ea'; g.strokeStyle = ink; g.lineWidth = 3;
    g.beginPath(); g.roundRect(-24, -18, 48, 34, 8); g.fill(); g.stroke();
    g.fillStyle = '#c92a2a'; g.font = 'bold 20px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(p.signText, 0, 0);
    g.restore();
  }

  g.restore();
}

// ------------------------------------------------------------------ in-scene Chef Chop painter (512x768)
function drawChefCanvas(g, w, h, { expr = 'confident', intensity = 0, t = 0, plasma = false } = {}) {
  g.clearRect(0, 0, w, h);
  g.save();
  const bob = Math.sin(t * (4 + 6 * intensity)) * (5 + 5 * intensity);
  const tilt = Math.sin(t * (2.5 + 4 * intensity)) * (0.03 + 0.04 * intensity);
  g.translate(w / 2, h - 42 + bob);

  const ink = '#241714';
  g.lineJoin = 'round';
  g.lineCap = 'round';

  // contact shadow on golden podium
  g.fillStyle = 'rgba(40,20,6,0.34)';
  g.beginPath(); g.ellipse(0, 8 - bob * 0.5, 86, 20, 0, 0, Math.PI * 2); g.fill();

  // thin dark cartoon legs standing firmly on the golden podium (cohesive bean-body silhouette!)
  g.strokeStyle = ink; g.lineWidth = 14;
  g.beginPath(); g.moveTo(-34, -120); g.lineTo(-36, 4 - bob * 0.7); g.stroke();
  g.beginPath(); g.moveTo(34, -120); g.lineTo(36, 4 - bob * 0.7); g.stroke();
  // tiny rounded shoes
  g.fillStyle = ink;
  g.beginPath(); g.ellipse(-42, 6 - bob * 0.7, 18, 9, 0, 0, Math.PI * 2); g.fill();
  g.beginPath(); g.ellipse(42, 6 - bob * 0.7, 18, 9, 0, 0, Math.PI * 2); g.fill();

  // left arm relaxed (right arm is a real 3D dynamic noodle arm in Three.js gripping the active knife handle!)
  g.strokeStyle = ink; g.lineWidth = 13;
  g.beginPath(); g.moveTo(-78, -245); g.quadraticCurveTo(-125, -205, -108, -145); g.stroke();

  // torso: cozy bean-shaped burgundy waistcoat + cream chef apron (painterly shading!)
  g.save();
  g.rotate(tilt * 0.6);
  const bodyGr = g.createLinearGradient(-88, -320, 88, -110);
  bodyGr.addColorStop(0, '#c43b3b');
  bodyGr.addColorStop(0.55, '#a82c2c');
  bodyGr.addColorStop(1, '#781d1d');
  g.fillStyle = bodyGr;
  g.strokeStyle = ink; g.lineWidth = 9;
  g.beginPath();
  g.moveTo(-84, -310);
  g.bezierCurveTo(-96, -220, -88, -116, 0, -112);
  g.bezierCurveTo(88, -116, 96, -220, 84, -310);
  g.closePath();
  g.fill(); g.stroke();

  // crisp cream waist apron over bottom half
  const aprGr = g.createLinearGradient(-80, -210, 80, -112);
  aprGr.addColorStop(0, '#fbf6ec');
  aprGr.addColorStop(1, '#e4d8c3');
  g.fillStyle = aprGr;
  g.beginPath();
  g.moveTo(-82, -205);
  g.quadraticCurveTo(0, -196, 82, -205);
  g.bezierCurveTo(84, -140, 62, -114, 0, -112);
  g.bezierCurveTo(-62, -114, -84, -140, -82, -205);
  g.closePath();
  g.fill(); g.stroke();

  // V-collar white shirt + brass buttons
  g.fillStyle = '#fff9f0';
  g.beginPath(); g.moveTo(-34, -310); g.lineTo(0, -252); g.lineTo(34, -310); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = '#f2c14e';
  for (const by of [-244, -220]) {
    g.beginPath(); g.arc(-14, by, 5.5, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.arc(14, by, 5.5, 0, Math.PI * 2); g.fill();
  }
  g.restore();

  // head + chef toque
  g.save();
  g.translate(0, -345);
  g.rotate(tilt);

  // plasma glow halo behind head when plasma blade active
  if (plasma) {
    g.strokeStyle = 'rgba(72,245,255,0.75)';
    g.lineWidth = 10;
    g.setLineDash([24, 16]);
    g.beginPath(); g.arc(0, -52, 146, 0, Math.PI * 2); g.stroke();
    g.setLineDash([]);
  }

  // tall pleated chef toque hat with warm paper shading
  const hatGr = g.createLinearGradient(-90, -260, 90, -100);
  hatGr.addColorStop(0, '#ffffff');
  hatGr.addColorStop(0.7, '#f5efe4');
  hatGr.addColorStop(1, '#dfd4c1');
  g.fillStyle = hatGr;
  g.strokeStyle = ink; g.lineWidth = 9;
  g.beginPath();
  g.moveTo(-82, -108);
  g.bezierCurveTo(-132, -145, -118, -224, -56, -216);
  g.bezierCurveTo(-40, -266, 40, -266, 56, -216);
  g.bezierCurveTo(118, -224, 132, -145, 82, -108);
  g.closePath();
  g.fill(); g.stroke();
  // hat band + red trim
  g.fillStyle = '#f2eadb';
  g.beginPath(); g.roundRect(-86, -124, 172, 34, 10); g.fill(); g.stroke();
  g.fillStyle = '#c43b3b';
  g.fillRect(-81, -102, 162, 10);

  // ears
  const faceTop = expr === 'angry' ? '#ff9c82' : (expr === 'cry' ? '#ffb8a0' : '#fcd8b4');
  const faceBot = expr === 'angry' ? '#e5745b' : (expr === 'cry' ? '#eb947a' : '#eab689');
  g.fillStyle = faceBot;
  g.beginPath(); g.arc(-106, -34, 18, 0, Math.PI * 2); g.fill(); g.stroke();
  g.beginPath(); g.arc(106, -34, 18, 0, Math.PI * 2); g.fill(); g.stroke();

  // big warm bean-shaped head with soft top-to-bottom painterly gradient
  const headGr = g.createRadialGradient(-24, -64, 18, 0, -28, 125);
  headGr.addColorStop(0, faceTop);
  headGr.addColorStop(1, faceBot);
  g.fillStyle = headGr;
  g.beginPath();
  g.ellipse(0, -34, 106, 92, 0, 0, Math.PI * 2);
  g.fill(); g.stroke();

  // rosy cheeks
  const blush = expr === 'cry' || expr === 'angry' ? 0.58 : 0.28;
  g.fillStyle = `rgba(226,86,82,${blush})`;
  g.beginPath(); g.ellipse(-66, -10, 22, 12, 0, 0, Math.PI * 2); g.fill();
  g.beginPath(); g.ellipse(66, -10, 22, 12, 0, 0, Math.PI * 2); g.fill();

  // eyes & brows
  g.strokeStyle = ink; g.fillStyle = ink;
  if (expr === 'cry') {
    g.lineWidth = 9;
    g.beginPath(); g.moveTo(-64, -58); g.lineTo(-32, -46); g.lineTo(-64, -34); g.stroke();
    g.beginPath(); g.moveTo(64, -58); g.lineTo(32, -46); g.lineTo(64, -34); g.stroke();
    // flowing translucent blue tears
    g.fillStyle = 'rgba(105,214,255,0.88)';
    g.beginPath(); g.moveTo(-54, -34); g.quadraticCurveTo(-72, 6, -60, 38); g.quadraticCurveTo(-46, 16, -42, -32); g.closePath(); g.fill();
    g.beginPath(); g.moveTo(54, -34); g.quadraticCurveTo(72, 6, 60, 38); g.quadraticCurveTo(46, 16, 42, -32); g.closePath(); g.fill();
  } else if (expr === 'shock') {
    g.fillStyle = '#fff'; g.lineWidth = 7;
    g.beginPath(); g.arc(-44, -48, 24, 0, Math.PI * 2); g.fill(); g.stroke();
    g.beginPath(); g.arc(44, -48, 24, 0, Math.PI * 2); g.fill(); g.stroke();
    g.fillStyle = ink;
    g.beginPath(); g.arc(-43, -48, 8.5, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.arc(45, -48, 8.5, 0, Math.PI * 2); g.fill();
    g.lineWidth = 8;
    g.beginPath(); g.moveTo(-70, -84); g.quadraticCurveTo(-44, -98, -20, -82); g.stroke();
    g.beginPath(); g.moveTo(20, -82); g.quadraticCurveTo(44, -98, 70, -84); g.stroke();
  } else if (expr === 'angry') {
    g.fillStyle = '#fff'; g.lineWidth = 7;
    g.beginPath(); g.ellipse(-44, -44, 18, 14, 0, 0, Math.PI * 2); g.fill(); g.stroke();
    g.beginPath(); g.ellipse(44, -44, 18, 14, 0, 0, Math.PI * 2); g.fill(); g.stroke();
    g.fillStyle = ink;
    g.beginPath(); g.arc(-40, -44, 7.5, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.arc(40, -44, 7.5, 0, Math.PI * 2); g.fill();
    g.lineWidth = 10;
    g.beginPath(); g.moveTo(-72, -74); g.lineTo(-18, -56); g.stroke();
    g.beginPath(); g.moveTo(72, -74); g.lineTo(18, -56); g.stroke();
  } else if (expr === 'starry') {
    for (const sx of [-44, 44]) {
      g.save(); g.translate(sx, -48);
      g.fillStyle = '#ffd43b'; g.strokeStyle = ink; g.lineWidth = 5;
      g.beginPath();
      for (let i = 0; i < 10; i++) {
        const rad = i % 2 === 0 ? 25 : 10, ang = i * Math.PI / 5 - Math.PI / 2;
        if (i === 0) g.moveTo(Math.cos(ang) * rad, Math.sin(ang) * rad);
        else g.lineTo(Math.cos(ang) * rad, Math.sin(ang) * rad);
      }
      g.closePath(); g.fill(); g.stroke(); g.restore();
    }
  } else if (expr === 'cheer') {
    g.lineWidth = 9;
    g.beginPath(); g.arc(-44, -44, 20, Math.PI * 1.12, Math.PI * 1.88); g.stroke();
    g.beginPath(); g.arc(44, -44, 20, Math.PI * 1.12, Math.PI * 1.88); g.stroke();
  } else {
    // charming relaxed half-closed / confident eyes
    g.lineWidth = 8.5;
    if (expr === 'confident') {
      g.beginPath(); g.arc(-44, -46, 18, Math.PI * 1.15, Math.PI * 1.85); g.stroke();
      g.beginPath(); g.arc(44, -46, 18, Math.PI * 1.15, Math.PI * 1.85); g.stroke();
      g.lineWidth = 7;
      g.beginPath(); g.moveTo(-66, -72); g.quadraticCurveTo(-44, -82, -22, -72); g.stroke();
      g.beginPath(); g.moveTo(22, -72); g.quadraticCurveTo(44, -82, 66, -72); g.stroke();
    } else {
      g.beginPath(); g.ellipse(-44, -46, 14, 16, 0, 0, Math.PI * 2); g.fill();
      g.beginPath(); g.ellipse(44, -46, 14, 16, 0, 0, Math.PI * 2); g.fill();
      g.fillStyle = '#fff';
      g.beginPath(); g.arc(-38, -52, 5.5, 0, Math.PI * 2); g.fill();
      g.beginPath(); g.arc(50, -52, 5.5, 0, Math.PI * 2); g.fill();
      g.lineWidth = 8;
      g.beginPath(); g.moveTo(-68, -74); g.lineTo(-22, -66); g.stroke();
      g.beginPath(); g.moveTo(68, -74); g.lineTo(22, -66); g.stroke();
    }
  }

  // lush dark handlebar mustache
  g.fillStyle = '#241714';
  g.beginPath();
  g.moveTo(0, -16);
  g.bezierCurveTo(-22, -32, -56, -24, -74, -4);
  g.bezierCurveTo(-56, 10, -22, 2, 0, -6);
  g.bezierCurveTo(22, 2, 56, 10, 74, -4);
  g.bezierCurveTo(56, -24, 22, -32, 0, -16);
  g.closePath();
  g.fill();

  // mouth
  g.strokeStyle = ink; g.lineWidth = 7;
  if (expr === 'shock') {
    g.fillStyle = '#5c1a22';
    g.beginPath(); g.ellipse(0, 22, 22, 26, 0, 0, Math.PI * 2); g.fill(); g.stroke();
  } else if (expr === 'cry' || expr === 'angry') {
    g.fillStyle = '#fff';
    g.beginPath(); g.roundRect(-38, 8, 76, 32, 12); g.fill(); g.stroke();
    g.lineWidth = 4;
    g.beginPath(); g.moveTo(-36, 24); g.lineTo(36, 24); g.stroke();
    g.beginPath(); g.moveTo(-14, 8); g.lineTo(-14, 40); g.stroke();
    g.beginPath(); g.moveTo(14, 8); g.lineTo(14, 40); g.stroke();
  } else if (expr === 'cheer' || expr === 'starry') {
    g.fillStyle = '#5c1a22';
    g.beginPath(); g.moveTo(-42, 8); g.quadraticCurveTo(0, 56, 42, 8); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = '#fff';
    g.beginPath(); g.moveTo(-34, 11); g.quadraticCurveTo(0, 22, 34, 11); g.closePath(); g.fill();
  } else {
    g.beginPath(); g.moveTo(-28, 14); g.quadraticCurveTo(0, 34, 28, 14); g.stroke();
  }

  // sweat drop on high intensity
  if (expr === 'sweat' || intensity > 0.65) {
    g.fillStyle = '#6ad4ff'; g.strokeStyle = '#1b5875'; g.lineWidth = 4;
    g.beginPath(); g.moveTo(88, -74); g.quadraticCurveTo(106, -48, 88, -38); g.quadraticCurveTo(70, -48, 88, -74); g.closePath(); g.fill(); g.stroke();
  }

  g.restore();
  g.restore();
}

// ------------------------------------------------------------------ main 3D theater builder
export function buildTheaterStage(scene, frame, FIT, SEED) {
  const r = mkRng(SEED + 777);
  const group = new THREE.Group();
  scene.add(group);

  // warm theater ambient + sconce fill lights
  const warmFill = new THREE.PointLight('#ffbb70', 14 * FIT, 22 * FIT, 1.5);
  warmFill.position.set(0, 4.8 * FIT, -2.5 * FIT);
  group.add(warmFill);

  const wallTex = makeWallpaperTex(SEED);
  const parquetTex = makeParquetTex(SEED);
  const goldTex = makeGoldPodiumTex(SEED);

  // 1. Back & angled side theater walls (warm burgundy damask)
  const wallMat = new THREE.MeshStandardMaterial({ map: wallTex, roughness: 0.88 });
  const backWall = new THREE.Mesh(new THREE.PlaneGeometry(24 * FIT, 14 * FIT), wallMat);
  backWall.position.set(0, 4.2 * FIT, -6.4 * FIT);
  backWall.receiveShadow = true;
  group.add(backWall);

  for (const sx of [-1, 1]) {
    const sw = new THREE.Mesh(new THREE.PlaneGeometry(16 * FIT, 14 * FIT), wallMat);
    sw.position.set(sx * 7.2 * FIT, 4.6 * FIT, -2.2 * FIT);
    sw.rotation.y = -sx * 0.42;
    sw.receiveShadow = true;
    group.add(sw);
  }

  // glowing vintage brass wall sconces positioned cleanly in view on the upper warm theater wall
  const sconceGlowMat = new THREE.MeshBasicMaterial({ color: '#fff8dc' });
  const sconceHaloMat = new THREE.MeshBasicMaterial({ color: '#ffb44c', transparent: true, opacity: 0.36, depthWrite: false });
  const brassMat = new THREE.MeshStandardMaterial({ color: '#d49d3a', metalness: 0.72, roughness: 0.28 });
  for (const [sx, sy, sz] of [
    [-2.05, 3.05, -5.8], [-0.75, 3.15, -5.8], [0.75, 3.15, -5.8], [2.05, 3.05, -5.8],
  ]) {
    const sg = new THREE.Group();
    sg.position.set(sx * FIT, sy * FIT, sz * FIT);
    sg.add(new THREE.Mesh(new THREE.CylinderGeometry(0.045 * FIT, 0.06 * FIT, 0.26 * FIT, 10), brassMat));
    const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.095 * FIT, 10, 10), sconceGlowMat);
    bulb.position.y = 0.17 * FIT;
    sg.add(bulb);
    const halo = new THREE.Mesh(new THREE.CircleGeometry(0.46 * FIT, 20), sconceHaloMat);
    halo.position.set(0, 0.17 * FIT, 0.04 * FIT);
    sg.add(halo);
    group.add(sg);
  }

  // 2. Warm parquet wooden theater floor below the cutting stage
  const floor = new THREE.Mesh(
    new THREE.PlaneGeometry(24 * FIT, 18 * FIT),
    new THREE.MeshStandardMaterial({ map: parquetTex, roughness: 0.65 })
  );
  floor.rotation.x = -Math.PI / 2;
  floor.position.set(0, -1.08 * FIT, 0.5 * FIT);
  floor.receiveShadow = true;
  group.add(floor);

  // 3. Raised theater counter / table apron (inside `frame` so it aligns perfectly with the cutting board!)
  const apronMat = new THREE.MeshStandardMaterial({ color: '#5b3925', roughness: 0.68 });
  const apron = new THREE.Mesh(new THREE.BoxGeometry(11.8 * FIT, 0.96 * FIT, 3.3 * FIT), apronMat);
  apron.position.set(0, -0.58 * FIT, 0);
  apron.receiveShadow = true;
  apron.castShadow = true;
  frame.add(apron);

  // brass trim bar & vintage drawer knobs along the front of the cutting counter
  const trim = new THREE.Mesh(new THREE.BoxGeometry(11.9 * FIT, 0.055 * FIT, 0.08 * FIT), brassMat);
  trim.position.set(0, -0.14 * FIT, 1.66 * FIT);
  frame.add(trim);
  for (const kx of [-1.2, 0.4, 2.0]) {
    const knob = new THREE.Mesh(new THREE.SphereGeometry(0.06 * FIT, 10, 10), brassMat);
    knob.position.set(kx * FIT, -0.54 * FIT, 1.69 * FIT);
    frame.add(knob);
  }

  // 4. Packed 7-row 3D stadium seating behind the stage (shoulder-to-shoulder, real 3D depth & lighting!)
  const ROWS = 7;
  const riserMat = new THREE.MeshStandardMaterial({ color: '#3b1518', roughness: 0.9 });
  const railMat = new THREE.MeshStandardMaterial({ color: '#5c331c', roughness: 0.6 });
  const crowdRows = [];

  // sleek low theater orchestra divider rail right behind the cutting counter
  const rail = new THREE.Mesh(new THREE.BoxGeometry(14 * FIT, 0.22 * FIT, 0.14 * FIT), railMat);
  rail.position.set(0, 0.22 * FIT, -1.78 * FIT);
  group.add(rail);
  const railBrass = new THREE.Mesh(new THREE.BoxGeometry(14 * FIT, 0.055 * FIT, 0.17 * FIT), brassMat);
  railBrass.position.set(0, 0.35 * FIT, -1.78 * FIT);
  group.add(railBrass);

  // low dark floor behind the rail (never covering rows 0-6!)
  const riser = new THREE.Mesh(new THREE.BoxGeometry(20 * FIT, 0.8 * FIT, 4.8 * FIT), riserMat);
  riser.position.set(0, -0.35 * FIT, -4.1 * FIT);
  riser.receiveShadow = true;
  group.add(riser);

  let pid = 0;
  for (let row = 0; row < ROWS; row++) {
    const z = (-2.05 - row * 0.56) * FIT;
    const baseY = (0.14 + row * 0.38) * FIT;
    const width = (6.8 + row * 0.58) * FIT;

    // pack 17-21 unique hand-illustrated audience members shoulder-to-shoulder per row!
    const count = 17 + Math.floor(row * 0.7);
    const people = [];
    for (let i = 0; i < count; i++) {
      const signChoices = ['', '', '', '', '', '', '', '🔥', 'WOAH'];
      people.push({
        id: pid++,
        xFrac: (i + 0.5 + (r() - 0.5) * 0.34) / count,
        yOff: (r() - 0.5) * 14,
        scale: 0.78 + r() * 0.22,
        tilt: (r() - 0.5) * 0.16,
        rx: 18 + r() * 5,
        ry: 17 + r() * 5,
        skin: SKIN_TONES[Math.floor(r() * SKIN_TONES.length)],
        hair: HAIR_COLS[Math.floor(r() * HAIR_COLS.length)],
        hairStyle: Math.floor(r() * 8),
        shirt: SHIRT_COLS[Math.floor(r() * SHIRT_COLS.length)],
        accent: SHIRT_COLS[Math.floor(r() * SHIRT_COLS.length)],
        detail: Math.floor(r() * 4),
        glasses: r() < 0.24 ? (r() < 0.5 ? 1 : 2) : 0,
        beard: r() < 0.18 ? (r() < 0.6 ? 1 : 2) : 0,
        reactGroup: Math.floor(r() * 3),
        phase0: r() * Math.PI * 2,
        signText: (row === 0 && (i === 4 || i === 12)) ? signChoices[Math.floor(r() * signChoices.length)] : '',
      });
    }

    const cw = 1600, ch = 192;
    const canvas = document.createElement('canvas');
    canvas.width = cw; canvas.height = ch;
    const tex = new THREE.CanvasTexture(canvas);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = 4;

    // real 3D plane tilted slightly toward the camera with warm depth attenuation
    const depthShade = 1.0 - row * 0.065;
    const mat = new THREE.MeshStandardMaterial({
      map: tex,
      transparent: true,
      alphaTest: 0.15,
      roughness: 0.86,
      color: new THREE.Color(depthShade, depthShade * 0.96, depthShade * 0.92),
    });
    const planeW = width;
    const planeH = planeW * (ch / cw) * 1.15;
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(planeW, planeH), mat);
    mesh.position.set(0, baseY + planeH * 0.44, z);
    mesh.rotation.x = -0.22;
    mesh.receiveShadow = true;
    group.add(mesh);

    crowdRows.push({ row, canvas, ctx: canvas.getContext('2d'), tex, people, baseY: baseY + planeH * 0.44, mesh });
  }

  // 5. Real 3D Golden Podium + In-Scene Chef Chop (cleanly in front of the brass counter rail, zero clipping!)
  const podiumGroup = new THREE.Group();
  podiumGroup.position.set(-1.14 * FIT, -0.44 * FIT, 1.66 * FIT);
  podiumGroup.rotation.y = 0.22;
  group.add(podiumGroup);

  const podBase = new THREE.Mesh(
    new THREE.BoxGeometry(0.96 * FIT, 0.68 * FIT, 0.96 * FIT),
    new THREE.MeshStandardMaterial({ color: '#4a2b1c', roughness: 0.7 })
  );
  podBase.position.y = -0.34 * FIT;
  podBase.castShadow = true; podBase.receiveShadow = true;
  podiumGroup.add(podBase);

  const podTop = new THREE.Mesh(
    new THREE.BoxGeometry(1.06 * FIT, 0.11 * FIT, 1.06 * FIT),
    new THREE.MeshStandardMaterial({ map: goldTex, metalness: 0.35, roughness: 0.36 })
  );
  podTop.position.y = 0.05 * FIT;
  podTop.castShadow = true; podTop.receiveShadow = true;
  podiumGroup.add(podTop);

  // Chef Chop 3D lit standee standing squarely head-to-toe ON the golden podium!
  const chefCanvas = document.createElement('canvas');
  chefCanvas.width = 512; chefCanvas.height = 768;
  const chefCtx = chefCanvas.getContext('2d');
  const chefTex = new THREE.CanvasTexture(chefCanvas);
  chefTex.colorSpace = THREE.SRGBColorSpace;
  chefTex.anisotropy = 4;
  const chefMat = new THREE.MeshStandardMaterial({
    map: chefTex,
    transparent: true,
    alphaTest: 0.2,
    roughness: 0.72,
    side: THREE.DoubleSide,
  });
  const chefH = 1.88 * FIT, chefW = chefH * (512 / 768);
  const chefMesh = new THREE.Mesh(new THREE.PlaneGeometry(chefW, chefH), chefMat);
  chefMesh.position.set(0, 0.1 * FIT + chefH * 0.46, 0.02 * FIT);
  chefMesh.rotation.y = -0.22;
  chefMesh.rotation.x = -0.14;
  chefMesh.castShadow = true;
  podiumGroup.add(chefMesh);

  // 6. Real 3D slim curved cartoon right arm & hand gripping the active knife handle!
  const ARM_SEGS = 12;
  const armMat = new THREE.MeshBasicMaterial({ color: '#241714' });
  const handMat = new THREE.MeshStandardMaterial({ color: '#f8cea8', roughness: 0.65 });
  const armSegGeo = new THREE.CylinderGeometry(0.022 * FIT, 0.022 * FIT, 1, 8);
  const armGroup = new THREE.Group();
  group.add(armGroup);
  const armSegs = Array.from({ length: ARM_SEGS }, () => {
    const m = new THREE.Mesh(armSegGeo, armMat);
    m.castShadow = true;
    armGroup.add(m);
    return m;
  });
  const handMesh = new THREE.Mesh(new THREE.SphereGeometry(0.068 * FIT, 12, 10), handMat);
  handMesh.castShadow = true;
  armGroup.add(handMesh);
  // shoulder anchor in podiumGroup local space (right edge of Chef Chop's burgundy vest)
  const shoulderLocal = new THREE.Vector3(0.22 * FIT, 0.1 * FIT + chefH * 0.34, 0.06 * FIT);
  const restHandLocal = new THREE.Vector3(0.46 * FIT, 0.1 * FIT + chefH * 0.24, 0.15 * FIT);

  return {
    group, podiumGroup, crowdRows, FIT,
    chefCanvas, chefCtx, chefTex, chefMesh,
    armGroup, armSegs, handMesh, shoulderLocal, restHandLocal,
    lastCrowdKey: '', lastChefKey: '',
    setVisible(v) { group.visible = v; apron.visible = v; trim.visible = v; },
  };
}

const _p0 = new THREE.Vector3(), _p1 = new THREE.Vector3(), _p2 = new THREE.Vector3();
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _mid = new THREE.Vector3(), _dir = new THREE.Vector3();
const _up = new THREE.Vector3(0, 1, 0), _qArm = new THREE.Quaternion();

function poseArm3D(stage, handlePos, t, intensity) {
  stage.podiumGroup.updateMatrixWorld(true);
  _p0.copy(stage.shoulderLocal).applyMatrix4(stage.podiumGroup.matrixWorld);
  const bobY = Math.sin(t * (4 + 6 * intensity)) * (0.012 + 0.012 * intensity) * stage.FIT;
  _p0.y -= bobY;

  if (handlePos) {
    _p2.copy(handlePos);
    // natural bent cartoon elbow: hangs gently down & slightly forward so the arm curves smoothly, never a stiff broomstick!
    _p1.lerpVectors(_p0, _p2, 0.45);
    _p1.y = Math.min(_p0.y, _p2.y) - 0.26 * stage.FIT;
    _p1.z += 0.24 * stage.FIT;
  } else {
    _p2.copy(stage.restHandLocal).applyMatrix4(stage.podiumGroup.matrixWorld);
    _p1.lerpVectors(_p0, _p2, 0.5);
    _p1.y -= 0.12 * stage.FIT;
  }

  const N = stage.armSegs.length;
  for (let i = 0; i < N; i++) {
    const u0 = i / N, u1 = (i + 1) / N;
    // quadratic bezier: (1-u)^2 p0 + 2(1-u)u p1 + u^2 p2
    const c00 = (1 - u0) * (1 - u0), c01 = 2 * (1 - u0) * u0, c02 = u0 * u0;
    const c10 = (1 - u1) * (1 - u1), c11 = 2 * (1 - u1) * u1, c12 = u1 * u1;
    _a.set(c00 * _p0.x + c01 * _p1.x + c02 * _p2.x, c00 * _p0.y + c01 * _p1.y + c02 * _p2.y, c00 * _p0.z + c01 * _p1.z + c02 * _p2.z);
    _b.set(c10 * _p0.x + c11 * _p1.x + c12 * _p2.x, c10 * _p0.y + c11 * _p1.y + c12 * _p2.y, c10 * _p0.z + c11 * _p1.z + c12 * _p2.z);
    _mid.addVectors(_a, _b).multiplyScalar(0.5);
    _dir.subVectors(_b, _a);
    const len = _dir.length();
    const seg = stage.armSegs[i];
    seg.position.copy(_mid);
    seg.scale.set(1, Math.max(0.001, len * 1.12), 1);
    if (len > 1e-5) { _qArm.setFromUnitVectors(_up, _dir.divideScalar(len)); seg.quaternion.copy(_qArm); }
  }
  stage.handMesh.position.copy(_p2);
}

export function updateTheaterStage(stage, t, { expr = 'confident', mood = 'calm', intensity = 0, plasma = false, clean = false, handlePos = null } = {}) {
  stage.setVisible(!clean);
  if (clean) return;
  poseArm3D(stage, handlePos, t, intensity);

  // quantize crowd redraws to 6 Hz (snappy cartoon motion, tiny CPU cost)
  const cq = Math.round(t * 6) / 6;
  const crowdKey = `${cq}|${mood}`;
  if (crowdKey !== stage.lastCrowdKey) {
    stage.lastCrowdKey = crowdKey;
    for (const row of stage.crowdRows) {
      const { ctx, canvas, people, tex } = row;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      for (const p of people) {
        const x = 44 + p.xFrac * (canvas.width - 88);
        const hop = Math.abs(Math.sin(cq * (3.2 + (mood === 'hype' || mood === 'cheer' ? 5.5 : 1.5)) + p.phase0))
          * (mood === 'calm' ? 3 : 11);
        const y = canvas.height - 54 + p.yOff - hop;
        drawCrowdPerson(ctx, x, y, p.scale * 1.15, p, mood, cq * 4 + p.phase0);
      }
      tex.needsUpdate = true;
    }
  }

  // quantize Chef Chop canvas redraws to 10 Hz
  const tq = Math.round(t * 10) / 10;
  const chefKey = `${tq}|${expr}|${intensity.toFixed(2)}|${plasma}`;
  if (chefKey !== stage.lastChefKey) {
    stage.lastChefKey = chefKey;
    drawChefCanvas(stage.chefCtx, stage.chefCanvas.width, stage.chefCanvas.height, { expr, intensity, t: tq, plasma });
    stage.chefTex.needsUpdate = true;
  }
}
