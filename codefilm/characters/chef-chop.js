// Chef Chop + Mini-Theater Audience: original deterministic 2D SVG puppet overlay for infinite-slice.
// Pure functions of (t, state) -> crisp vector graphics, < 1 ms per frame on CPU SwiftShader.
// Expressions: 'confident' | 'focused' | 'sweat' | 'cry' | 'shock' | 'angry' | 'starry' | 'cheer'

function esc(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

// ------------------------------------------------------------------ Chef Chop SVG (viewBox 0 0 280 340)
export function renderChefSVG(t, { expr = 'confident', intensity = 0, chopPhase = 0, plasma = false } = {}) {
  const bob = Math.sin(t * (4 + 8 * intensity)) * (3 + 4 * intensity);
  const headTilt = Math.sin(t * (2.6 + 5 * intensity)) * (2.5 + 4 * intensity);
  const armSwing = Math.sin(chopPhase * Math.PI * 2) * (16 + 18 * intensity);
  const blush = expr === 'cry' ? 0.85 : (expr === 'angry' ? 0.9 : (expr === 'sweat' ? 0.5 : 0.25));
  const faceTint = expr === 'angry' ? '#ff9b82' : (expr === 'cry' ? '#ffb7a3' : '#ffd5b4');

  // eyes
  let eyes = '';
  if (expr === 'cry') {
    eyes = `
      <path d="M98,142 L118,150 L98,158" fill="none" stroke="#241b1a" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M182,142 L162,150 L182,158" fill="none" stroke="#241b1a" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M104,158 Q95,182 99,205 Q106,192 110,160 Z" fill="#5fd2ff" opacity="0.9"/>
      <path d="M176,158 Q185,182 181,205 Q174,192 170,160 Z" fill="#5fd2ff" opacity="0.9"/>
      <circle cx="${96 - (t * 25) % 10}" cy="${198 + ((t * 95) % 28)}" r="5" fill="#7be0ff"/>
      <circle cx="${184 + (t * 25) % 10}" cy="${190 + (((t + 0.3) * 95) % 28)}" r="5" fill="#7be0ff"/>`;
  } else if (expr === 'shock') {
    eyes = `
      <circle cx="110" cy="148" r="16" fill="#fff" stroke="#241b1a" stroke-width="4.5"/>
      <circle cx="170" cy="148" r="16" fill="#fff" stroke="#241b1a" stroke-width="4.5"/>
      <circle cx="111" cy="148" r="5.5" fill="#241b1a"/>
      <circle cx="171" cy="148" r="5.5" fill="#241b1a"/>
      <path d="M93,124 Q110,114 126,125" fill="none" stroke="#241b1a" stroke-width="5" stroke-linecap="round"/>
      <path d="M154,125 Q170,114 187,124" fill="none" stroke="#241b1a" stroke-width="5" stroke-linecap="round"/>`;
  } else if (expr === 'angry') {
    eyes = `
      <ellipse cx="111" cy="151" rx="11" ry="9" fill="#fff" stroke="#241b1a" stroke-width="4"/>
      <ellipse cx="169" cy="151" rx="11" ry="9" fill="#fff" stroke="#241b1a" stroke-width="4"/>
      <circle cx="113" cy="152" r="5" fill="#241b1a"/>
      <circle cx="167" cy="152" r="5" fill="#241b1a"/>
      <path d="M94,132 L126,143" stroke="#241b1a" stroke-width="6" stroke-linecap="round"/>
      <path d="M186,132 L154,143" stroke="#241b1a" stroke-width="6" stroke-linecap="round"/>`;
  } else if (expr === 'starry') {
    const sp = 1 + 0.14 * Math.sin(t * 14);
    eyes = `
      <g transform="translate(110 148) scale(${sp.toFixed(2)})"><polygon points="0,-16 4,-5 16,-5 6,3 10,15 0,7 -10,15 -6,3 -16,-5 -4,-5" fill="#ffd426" stroke="#241b1a" stroke-width="3"/></g>
      <g transform="translate(170 148) scale(${sp.toFixed(2)})"><polygon points="0,-16 4,-5 16,-5 6,3 10,15 0,7 -10,15 -6,3 -16,-5 -4,-5" fill="#ffd426" stroke="#241b1a" stroke-width="3"/></g>`;
  } else if (expr === 'cheer') {
    eyes = `
      <path d="M96,152 Q110,134 124,152" fill="none" stroke="#241b1a" stroke-width="5.5" stroke-linecap="round"/>
      <path d="M156,152 Q170,134 184,152" fill="none" stroke="#241b1a" stroke-width="5.5" stroke-linecap="round"/>`;
  } else {
    const blink = (t * 0.45) % 3.4 < 0.12 && expr === 'confident';
    if (blink) {
      eyes = `
        <path d="M98,150 Q110,156 122,150" fill="none" stroke="#241b1a" stroke-width="5" stroke-linecap="round"/>
        <path d="M158,150 Q170,156 182,150" fill="none" stroke="#241b1a" stroke-width="5" stroke-linecap="round"/>`;
    } else {
      const browTilt = expr === 'focused' || expr === 'sweat' ? 5 : 0;
      eyes = `
        <ellipse cx="111" cy="149" rx="10" ry="11" fill="#241b1a"/>
        <ellipse cx="169" cy="149" rx="10" ry="11" fill="#241b1a"/>
        <circle cx="115" cy="145" r="3.6" fill="#fff"/>
        <circle cx="173" cy="145" r="3.6" fill="#fff"/>
        <path d="M96,${131 - browTilt * 0.4} Q111,${126 + browTilt} 125,${132 + browTilt}" fill="none" stroke="#241b1a" stroke-width="4.5" stroke-linecap="round"/>
        <path d="M155,${132 + browTilt} Q169,${126 + browTilt} 184,${131 - browTilt * 0.4}" fill="none" stroke="#241b1a" stroke-width="4.5" stroke-linecap="round"/>`;
    }
  }

  // mouth
  let mouth = '';
  if (expr === 'shock') {
    mouth = `<ellipse cx="140" cy="193" rx="16" ry="20" fill="#5e1b22" stroke="#241b1a" stroke-width="4.5"/><ellipse cx="140" cy="204" rx="9" ry="6" fill="#eb6c79"/>`;
  } else if (expr === 'cry' || expr === 'angry') {
    mouth = `<rect x="115" y="182" width="50" height="22" rx="9" fill="#fff" stroke="#241b1a" stroke-width="4.5"/>
             <line x1="117" y1="193" x2="163" y2="193" stroke="#241b1a" stroke-width="3"/>
             <line x1="131" y1="182" x2="131" y2="204" stroke="#241b1a" stroke-width="2.5"/>
             <line x1="149" y1="182" x2="149" y2="204" stroke="#241b1a" stroke-width="2.5"/>`;
  } else if (expr === 'cheer' || expr === 'starry') {
    mouth = `<path d="M112,182 Q140,214 168,182 Z" fill="#5e1b22" stroke="#241b1a" stroke-width="4.5" stroke-linejoin="round"/>
             <path d="M118,184 Q140,192 162,184" fill="#fff"/>`;
  } else if (expr === 'sweat' || expr === 'focused') {
    mouth = `<path d="M122,190 Q140,183 158,191" fill="none" stroke="#241b1a" stroke-width="5" stroke-linecap="round"/>`;
  } else {
    mouth = `<path d="M118,184 Q140,202 162,184" fill="none" stroke="#241b1a" stroke-width="5" stroke-linecap="round"/>`;
  }

  // sweat drops
  const sweat = (expr === 'sweat' || intensity > 0.65)
    ? `<path d="M201,${118 + ((t * 60) % 24)} Q210,${132 + ((t * 60) % 24)} 201,${138 + ((t * 60) % 24)} Q192,${132 + ((t * 60) % 24)} 201,${118 + ((t * 60) % 24)} Z" fill="#63d8ff" stroke="#1e5e7a" stroke-width="2.5"/>`
    : '';

  // plasma aura on toque when in plasma mode
  const aura = plasma
    ? `<circle cx="140" cy="140" r="108" fill="none" stroke="#4ff4ff" stroke-width="6" stroke-dasharray="18 12" opacity="0.75" transform="rotate(${(t * 140) % 360} 140 140)"/>`
    : '';

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 280 340" width="280" height="340">
    ${aura}
    <g transform="translate(0 ${bob.toFixed(1)})">
      <!-- shadow & podium rim -->
      <ellipse cx="140" cy="316" rx="92" ry="18" fill="rgba(0,0,0,0.42)"/>
      <path d="M52,306 L228,306 L216,334 L64,334 Z" fill="#e8b236" stroke="#241b1a" stroke-width="5" stroke-linejoin="round"/>
      <rect x="46" y="294" width="188" height="18" rx="6" fill="#ffd65c" stroke="#241b1a" stroke-width="5"/>

      <!-- torso: chef double-breasted coat + red kerchief -->
      <path d="M78,220 C76,258 84,296 96,300 L184,300 C196,296 204,258 202,220 C196,204 84,204 78,220 Z" fill="#f7f5f0" stroke="#241b1a" stroke-width="5.5" stroke-linejoin="round"/>
      <path d="M104,218 L176,218 L168,298 L112,298 Z" fill="#e63e3e" opacity="0.95"/>
      <path d="M116,220 L164,220 L158,298 L122,298 Z" fill="#ffffff" stroke="#241b1a" stroke-width="3.5"/>
      <circle cx="131" cy="244" r="4" fill="#241b1a"/><circle cx="149" cy="244" r="4" fill="#241b1a"/>
      <circle cx="131" cy="264" r="4" fill="#241b1a"/><circle cx="149" cy="264" r="4" fill="#241b1a"/>
      <!-- red chef neckerchief -->
      <path d="M108,210 Q140,234 172,210 L156,232 Q140,242 124,232 Z" fill="#e63946" stroke="#241b1a" stroke-width="4.5" stroke-linejoin="round"/>

      <!-- animated arms -->
      <g transform="translate(82 232) rotate(${(-14 - armSwing * 0.4).toFixed(1)})">
        <path d="M0,0 Q-26,22 -18,48" fill="none" stroke="#241b1a" stroke-width="14" stroke-linecap="round"/>
        <path d="M0,0 Q-26,22 -18,48" fill="none" stroke="#f7f5f0" stroke-width="6" stroke-linecap="round"/>
        <circle cx="-18" cy="50" r="10" fill="${faceTint}" stroke="#241b1a" stroke-width="4"/>
      </g>
      <g transform="translate(198 232) rotate(${(12 + armSwing).toFixed(1)})">
        <path d="M0,0 Q30,-10 38,-36" fill="none" stroke="#241b1a" stroke-width="14" stroke-linecap="round"/>
        <path d="M0,0 Q30,-10 38,-36" fill="none" stroke="#f7f5f0" stroke-width="6" stroke-linecap="round"/>
        <circle cx="39" cy="-38" r="10" fill="${faceTint}" stroke="#241b1a" stroke-width="4"/>
      </g>

      <!-- head & toque -->
      <g transform="translate(140 165) rotate(${headTilt.toFixed(1)}) translate(-140 -165)">
        <!-- chef toque hat -->
        <path d="M84,104 C62,82 70,42 104,46 C116,18 164,18 176,46 C210,42 218,82 196,104 Z" fill="#ffffff" stroke="#241b1a" stroke-width="5.5" stroke-linejoin="round"/>
        <rect x="86" y="94" width="108" height="24" rx="7" fill="#f2efe9" stroke="#241b1a" stroke-width="5"/>
        <rect x="88" y="109" width="104" height="7" fill="#e63946"/>

        <!-- ears -->
        <circle cx="72" cy="158" r="13" fill="${faceTint}" stroke="#241b1a" stroke-width="4.5"/>
        <circle cx="208" cy="158" r="13" fill="${faceTint}" stroke="#241b1a" stroke-width="4.5"/>

        <!-- head -->
        <ellipse cx="140" cy="158" rx="68" ry="60" fill="${faceTint}" stroke="#241b1a" stroke-width="5.5"/>
        <!-- cheeks -->
        <ellipse cx="94" cy="172" rx="14" ry="8" fill="#ff6b72" opacity="${blush.toFixed(2)}"/>
        <ellipse cx="186" cy="172" rx="14" ry="8" fill="#ff6b72" opacity="${blush.toFixed(2)}"/>

        ${eyes}

        <!-- signature handlebar mustache -->
        <path d="M140,170 C128,160 105,164 96,176 C106,184 128,180 140,175 C152,180 174,184 184,176 C175,164 152,160 140,170 Z" fill="#2b1e1a" stroke="#1a110f" stroke-width="2.5"/>
        ${mouth}
        ${sweat}
      </g>
    </g>
  </svg>`;
}

// ------------------------------------------------------------------ Mini-Theater Crowd Strip (1080x145)
const CROWD = Array.from({ length: 15 }, (_, i) => {
  const s = ((i * 7919 + 31) % 97) / 97;
  const tones = ['#ffd5b4', '#f4be96', '#d9996b', '#a86b42', '#ffe0c7'];
  const shirts = ['#e63946', '#457b9d', '#2a9d8f', '#e9c46a', '#9b5de5', '#f4a261', '#3a86ff'];
  const hairs = ['#241b1a', '#5c3a21', '#d49a3a', '#a83226', '#3d3448'];
  return {
    x: 42 + i * 71 + (s - 0.5) * 14,
    y: 78 + (i % 2) * 12,
    skin: tones[i % tones.length],
    shirt: shirts[(i * 3) % shirts.length],
    hair: hairs[(i * 2) % hairs.length],
    phase: s * Math.PI * 2,
  };
});

export function renderAudienceSVG(t, { hype = 0, reactionEmoji = '', showEmoji = false } = {}) {
  const parts = CROWD.map((p, idx) => {
    const hop = Math.abs(Math.sin(t * (3 + 7 * hype) + p.phase)) * (2 + 12 * hype);
    const y = p.y - hop;
    const eyes = hype > 0.72
      ? `<circle cx="${p.x - 7}" cy="${y - 2}" r="3.4" fill="#1e1717"/><circle cx="${p.x + 7}" cy="${y - 2}" r="3.4" fill="#1e1717"/>
         <ellipse cx="${p.x}" cy="${y + 8}" rx="5" ry="6" fill="#4e161d"/>`
      : `<circle cx="${p.x - 7}" cy="${y - 2}" r="2.6" fill="#1e1717"/><circle cx="${p.x + 7}" cy="${y - 2}" r="2.6" fill="#1e1717"/>
         <path d="M${p.x - 6},${y + 7} Q${p.x},${y + 12} ${p.x + 6},${y + 7}" fill="none" stroke="#1e1717" stroke-width="2.4" stroke-linecap="round"/>`;
    let sign = '';
    if (showEmoji && reactionEmoji && (idx === 2 || idx === 7 || idx === 12)) {
      const sy = y - 40 - Math.sin(t * 8 + idx) * 5;
      sign = `<g transform="translate(${p.x} ${sy.toFixed(1)})">
        <line x1="0" y1="16" x2="0" y2="38" stroke="#c89a56" stroke-width="3.5"/>
        <circle cx="0" cy="0" r="22" fill="#fffdf6" stroke="#241b1a" stroke-width="3"/>
        <text x="0" y="9" text-anchor="middle" font-size="25">${esc(reactionEmoji)}</text>
      </g>`;
    }
    return `<g>
      <path d="M${p.x - 24},${y + 52} Q${p.x},${y + 12} ${p.x + 24},${y + 52} Z" fill="${p.shirt}" stroke="#1b1515" stroke-width="3"/>
      <circle cx="${p.x}" cy="${y}" r="21" fill="${p.skin}" stroke="#1b1515" stroke-width="3"/>
      <path d="M${p.x - 21},${y - 4} Q${p.x},${y - 30} ${p.x + 21},${y - 4} Q${p.x},${y - 16} ${p.x - 21},${y - 4} Z" fill="${p.hair}"/>
      ${eyes}
      ${sign}
    </g>`;
  }).join('');

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 155" width="1080" height="155">
    <rect x="0" y="132" width="1080" height="18" fill="#5e3a20" stroke="#24150c" stroke-width="4"/>
    <rect x="0" y="128" width="1080" height="7" fill="#d9a14a"/>
    ${parts}
  </svg>`;
}
