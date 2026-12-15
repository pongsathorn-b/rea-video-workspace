// Channel art for Gridiron Oddities, drawn as SVG and saved as PNG with Playwright:  node gridiron/branding/brand.cjs
const { chromium } = require('playwright'); const path = require('path');
const font = 'data:font/ttf;base64,' + require('fs').readFileSync(path.resolve(__dirname, '../../codefilm/fonts/Kanit-SemiBold.ttf')).toString('base64');
const ball = (cx, cy, s, rot) => `<g transform="translate(${cx} ${cy}) rotate(${rot}) scale(${s})">
  <ellipse cx="0" cy="0" rx="250" ry="150" fill="#8a4a22" stroke="#2a1408" stroke-width="16"/>
  <path d="M-250 0 Q0 -175 250 0" fill="none" stroke="#a65e2e" stroke-width="40" opacity="0.6"/>
  <path d="M-185 -100 Q-205 0 -185 100 M185 -100 Q205 0 185 100" stroke="#fff" stroke-width="18" fill="none"/>
  <rect x="-95" y="-14" width="190" height="28" rx="14" fill="#fff"/>
  ${[-70, -35, 0, 35, 70].map((x) => `<rect x="${x - 7}" y="-42" width="14" height="84" rx="7" fill="#fff"/>`).join('')}</g>`;
const avatar = `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="800" viewBox="0 0 800 800">
  <defs><radialGradient id="bg" cx="50%" cy="40%" r="70%"><stop offset="0" stop-color="#1c3b2a"/><stop offset="1" stop-color="#07140d"/></radialGradient></defs>
  <rect width="800" height="800" fill="url(#bg)"/>
  ${[150, 250, 350, 450, 550, 650].map((y) => `<line x1="0" y1="${y}" x2="800" y2="${y}" stroke="#2e5c40" stroke-width="6"/>`).join('')}
  ${ball(400, 420, 1.15, -28)}
  <g transform="translate(575 245) rotate(12)"><circle r="118" fill="#ffd400" stroke="#111" stroke-width="14"/>
    <text x="0" y="62" text-anchor="middle" font-family="K" font-size="190" fill="#111">?</text></g>
</svg>`;
const banner = `<svg xmlns="http://www.w3.org/2000/svg" width="2560" height="1440" viewBox="0 0 2560 1440">
  <rect width="2560" height="1440" fill="#0b1a12"/>
  ${Array.from({ length: 16 }, (_, i) => `<rect x="${i * 170}" y="0" width="85" height="1440" fill="#10241a"/>`).join('')}
  ${Array.from({ length: 16 }, (_, i) => `<line x1="${i * 170}" y1="0" x2="${i * 170}" y2="1440" stroke="#2e5c40" stroke-width="5"/>`).join('')}
  ${ball(820, 720, 0.55, -25)}
  <text x="1010" y="700" font-family="K" font-size="132" fill="#fff" letter-spacing="4">GRIDIRON <tspan fill="#ffd400">ODDITIES</tspan></text>
  <text x="1014" y="800" font-family="K" font-size="54" fill="#cfe3d6">The weirdest true stories in football. New Short every day.</text>
</svg>`;
(async () => {
  const b = await chromium.launch();
  for (const [name, svg, w, h] of [['avatar', avatar, 800, 800], ['banner', banner, 2560, 1440]]) {
    const pg = await b.newPage({ viewport: { width: w, height: h } });
    await pg.setContent(`<style>@font-face{font-family:K;src:url('${font}')}body{margin:0}</style>${svg}`);
    await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(300);
    await pg.screenshot({ path: path.join(__dirname, name + '.png') }); console.log(name + '.png');
  }
  await b.close();
})();
