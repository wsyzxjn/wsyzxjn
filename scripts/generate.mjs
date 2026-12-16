import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { measurePixelAscii, renderPixelAscii } from './pixel-font.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const STORE_DIR = path.resolve(__dirname, '..', 'assets', 'store');

const OWNER = 'wsyzxjn';
const FALLBACK = {
  stars: { uulink: 3, 'fscrypt-studio': 2, biliskip: 2, maimai: 2 },
  latest: 'uulink',
};

async function fetchRepos() {
  const headers = {
    Accept: 'application/vnd.github+json',
    'User-Agent': 'wsyzxjn-profile-generator',
  };
  if (process.env.GITHUB_TOKEN) {
    headers.Authorization = `Bearer ${process.env.GITHUB_TOKEN}`;
  }
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 8000);
  try {
    const response = await fetch(`https://api.github.com/users/${OWNER}/repos?per_page=100&type=owner`, {
      headers,
      signal: controller.signal,
    });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const repos = await response.json();
    const latest = repos
      .filter((repo) => !repo.fork && !repo.archived && !repo.private && repo.name !== OWNER)
      .sort((a, b) => Date.parse(b.pushed_at) - Date.parse(a.pushed_at))[0];
    return {
      stars: Object.fromEntries(repos.map((repo) => [repo.name, repo.stargazers_count])),
      latest: latest?.name ?? FALLBACK.latest,
    };
  } finally {
    clearTimeout(timer);
  }
}

function seasonOf(date) {
  const month = Number(new Intl.DateTimeFormat('en-US', { timeZone: 'Asia/Shanghai', month: 'numeric' }).format(date));
  if (month >= 3 && month <= 5) return 'sakura';
  if (month >= 6 && month <= 8) return 'fireflies';
  if (month >= 9 && month <= 11) return 'leaves';
  return 'snow';
}

function random(seedText) {
  let seed = [...seedText].reduce((hash, ch) => Math.imul(hash ^ ch.charCodeAt(0), 16777619), 2166136261) >>> 0;
  return (min = 0, max = 1) => {
    seed = (seed + 0x6d2b79f5) >>> 0;
    let t = seed;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return min + (((t ^ (t >>> 14)) >>> 0) / 4294967296) * (max - min);
  };
}

const fixed = (value) => Number(value.toFixed(2));

function escapeXml(value) {
  return String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
}

function pixelRects(cells, size, fill) {
  return cells.map(([x, y]) => `<rect x="${x * size}" y="${y * size}" width="${size}" height="${size}" fill="${fill}"/>`).join('');
}

function fallingParticles(spec, kind, rand) {
  const styles = [];
  const body = [];
  const count = { snow: 44, sakura: 26, leaves: 20 }[kind];
  const [areaX, areaY, areaW, areaH] = spec.area;
  const [treeX, treeY, treeW, treeH] = spec.tree;
  for (let i = 0; i < count; i += 1) {
    let x;
    let y;
    let dx;
    let dy;
    let shape;
    if (kind === 'snow') {
      x = rand(areaX, areaX + areaW);
      y = areaY - 12;
      dx = rand(-30, 40);
      dy = areaH + 12;
      const size = rand() < 0.3 ? 6 : 3;
      shape = `<rect width="${size}" height="${size}" fill="#fffaf2" opacity="${fixed(rand(0.7, 0.95))}"/>`;
    } else {
      x = rand(treeX, treeX + treeW);
      y = rand(treeY, treeY + treeH);
      dx = rand(80, 260);
      dy = rand(areaH - y - 60, areaH - y);
      shape =
        kind === 'sakura'
          ? pixelRects([[0, 0], [1, 0], [1, 1]], 3, '#f6b3c6') + pixelRects([[0, 1]], 3, '#e0859f')
          : pixelRects([[0, 0], [1, 0], [0, 1], [1, 1]], 3, ['#e0892f', '#c9542a', '#e8b33a'][i % 3]) + pixelRects([[2, 2]], 3, '#7a3a1e');
    }
    const duration = fixed(kind === 'snow' ? rand(8, 15) : rand(9, 16));
    const delay = fixed(-rand(0, duration));
    const sway = fixed(rand(4, 10));
    const swayTime = fixed(rand(2.4, 4.2));
    styles.push(
      `@keyframes fall${i}{0%{transform:translate(0,0);opacity:0}8%{opacity:1}82%{opacity:1}100%{transform:translate(${fixed(dx)}px,${fixed(dy)}px);opacity:0}}`,
      `@keyframes sway${i}{0%,100%{transform:translate(0,0)}50%{transform:translate(${sway}px,0)}}`,
      `.fall${i}{animation:fall${i} ${duration}s linear ${delay}s infinite}`,
      `.sway${i}{animation:sway${i} ${swayTime}s ease-in-out ${delay}s infinite}`
    );
    body.push(`<g transform="translate(${fixed(x)} ${fixed(y)})"><g class="fall${i}"><g class="sway${i}">${shape}</g></g></g>`);
  }
  return { styles, defs: [], body };
}

function fireflies(spec, rand) {
  const styles = [
    '@keyframes glowfly{0%,100%{opacity:0}40%,60%{opacity:1}}',
  ];
  const defs = [
    '<radialGradient id="fly"><stop offset="0" stop-color="#fbf7a8" stop-opacity="0.9"/><stop offset="1" stop-color="#e6f27a" stop-opacity="0"/></radialGradient>',
  ];
  const body = [];
  const [treeX, treeY, treeW] = spec.tree;
  const [, , areaW, areaH] = spec.area;
  for (let i = 0; i < 18; i += 1) {
    const right = i % 4 === 3;
    const x = right ? rand(areaW - 70, areaW - 6) : rand(treeX, treeX + treeW);
    const y = right ? rand(150, areaH - 20) : rand(treeY + 30, areaH - 20);
    const wander = fixed(rand(6, 11));
    const blink = fixed(rand(2.2, 4.4));
    const delay = fixed(-rand(0, 10));
    const points = Array.from({ length: 3 }, () => `${fixed(rand(-18, 18))}px,${fixed(rand(-14, 14))}px`);
    styles.push(
      `@keyframes fly${i}{0%,100%{transform:translate(0,0)}33%{transform:translate(${points[0]})}66%{transform:translate(${points[1]})}}`,
      `.fly${i}{animation:fly${i} ${wander}s ease-in-out ${delay}s infinite}`,
      `.flyglow${i}{animation:glowfly ${blink}s ease-in-out ${delay}s infinite}`
    );
    body.push(
      `<g transform="translate(${fixed(x)} ${fixed(y)})"><g class="fly${i}"><g class="flyglow${i}"><circle r="9" fill="url(#fly)"/><rect x="-1.5" y="-1.5" width="3" height="3" fill="#fffbd0"/></g></g></g>`
    );
  }
  return { styles, defs, body };
}

const renderers = {
  particles(spec, data) {
    const rand = random(`${data.season}-tsuka`);
    return data.season === 'fireflies' ? fireflies(spec, rand) : fallingParticles(spec, data.season, rand);
  },
  lantern(spec) {
    const [cx, cy, rx, ry] = spec.core;
    return {
      defs: [
        '<radialGradient id="lantern"><stop offset="0" stop-color="#ffd890" stop-opacity="0.55"/><stop offset="0.45" stop-color="#ffbf6a" stop-opacity="0.22"/><stop offset="1" stop-color="#ff9f40" stop-opacity="0"/></radialGradient>',
      ],
      styles: [
        '@keyframes lantern{0%,100%{opacity:.55}18%{opacity:.8}30%{opacity:.62}46%{opacity:.92}58%{opacity:.7}74%{opacity:.86}88%{opacity:.6}}',
        '@keyframes ember{0%,100%{opacity:.05}23%{opacity:.22}41%{opacity:.1}63%{opacity:.26}82%{opacity:.08}}',
        '.lantern{animation:lantern 5.3s ease-in-out infinite}',
        '.ember{animation:ember 2.9s ease-in-out infinite}',
      ],
      body: [
        `<ellipse class="lantern" cx="${spec.cx}" cy="${spec.cy}" rx="${spec.rx}" ry="${spec.ry}" fill="url(#lantern)"/>`,
        `<ellipse class="ember" cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="#fff2c4" opacity="0.1"/>`,
      ],
    };
  },
  lamp(spec, data, name) {
    const id = name.replace('-', '');
    const { cx, cy, rx, ry } = spec.glow;
    const [fx, fy, fw, fh] = spec.fixture;
    return {
      defs: [
        `<radialGradient id="${id}"><stop offset="0" stop-color="#ffe2a8" stop-opacity="0.42"/><stop offset="0.5" stop-color="#ffc77a" stop-opacity="0.15"/><stop offset="1" stop-color="#ffb060" stop-opacity="0"/></radialGradient>`,
      ],
      styles: [
        '@keyframes flicker{0%,86%,100%{opacity:1}87%{opacity:.25}88.5%{opacity:1}90%{opacity:.45}91.5%{opacity:1}}',
        `.${id}{animation:flicker ${spec.period}s linear ${spec.delay}s infinite}`,
      ],
      body: [
        `<g class="${id}"><ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="url(#${id})"/><rect x="${fx}" y="${fy}" width="${fw}" height="${fh}" fill="#fffbe8" opacity="0.45"/></g>`,
      ],
    };
  },
  zzz(spec) {
    const glyphs = [2, 3, 4];
    return {
      defs: [],
      styles: [
        `@keyframes zzz{0%{transform:translate(0,0);opacity:0}15%{opacity:1}75%{opacity:1}100%{transform:translate(${spec.dx}px,${spec.dy}px);opacity:0}}`,
        ...glyphs.map((_, i) => `.z${i}{animation:zzz 4.2s linear ${fixed(-1.4 * i)}s infinite}`),
      ],
      body: glyphs.map(
        (scale, i) =>
          `<g transform="translate(${spec.x + i * 4} ${spec.y + (4 - scale) * 7})"><g class="z${i}" opacity="0">${renderPixelAscii('Z', 0, 0, scale, '#fff6dc', { shadow: { color: '#3a2420', dx: 1, dy: 2 } })}</g></g>`
      ),
    };
  },
  blink(spec) {
    const image = fs.readFileSync(path.join(STORE_DIR, spec.file)).toString('base64');
    return {
      defs: [],
      styles: [
        '@keyframes blink{0%,39%,41.6%,89%,90.8%,92.6%,94.4%,100%{opacity:0}39.6%,41%,89.6%,90.2%,93.2%,93.8%{opacity:1}}',
        '.blink{animation:blink 9s linear 1.5s infinite}',
      ],
      body: [
        `<image class="blink" opacity="0" href="data:image/png;base64,${image}" x="${spec.x}" y="${spec.y}" width="${spec.w}" height="${spec.h}"/>`,
      ],
    };
  },
  chalk(spec, data) {
    const scale = 2;
    const fits = (text) => measurePixelAscii(text, scale) <= spec.width;
    const name = data.latest.toUpperCase();
    let lines = [name];
    if (!fits(name)) {
      lines = name.split(/(?<=-)/).reduce((acc, part) => {
        const last = acc.at(-1);
        if (last !== undefined && fits(last + part)) acc[acc.length - 1] = last + part;
        else acc.push(part);
        return acc;
      }, []);
    }
    lines = ['NOW BREWING', ...lines.map((line) => (fits(line) ? line : `${line.slice(0, 10)}..`))].slice(0, 3);
    const lineHeight = 7 * scale;
    const gap = 6;
    const total = lines.length * lineHeight + (lines.length - 1) * gap;
    const top = Math.round(spec.top + (spec.bottom - spec.top - total) / 2);
    return {
      defs: [],
      styles: [],
      body: lines.map((line, i) => `<g opacity="${i === 0 ? 0.7 : 0.92}">${renderPixelAscii(line, spec.cx, top + i * (lineHeight + gap), scale, '#ece6d6', { align: 'center' })}</g>`),
    };
  },
  label(spec, data) {
    const stars = data.stars[spec.repo] ?? FALLBACK.stars[spec.repo];
    const text = `★${stars}`;
    const scale = measurePixelAscii(text, 3) <= spec.limit - spec.x ? 3 : 2;
    return {
      defs: [],
      styles: [],
      body: [renderPixelAscii(text, spec.x, spec.y + (scale === 3 ? 0 : 3), scale, spec.ink)],
    };
  },
};

function buildSlice(slice, overlays, data) {
  const parts = slice.overlays.map((name) => renderers[overlays[name].type](overlays[name], data, name));
  const styles = [...new Set(parts.flatMap((part) => part.styles))];
  const defs = parts.flatMap((part) => part.defs);
  const base = fs.readFileSync(path.join(STORE_DIR, slice.base)).toString('base64');
  const { width, height, bleed } = slice;
  return [
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" shape-rendering="crispEdges" role="img" aria-label="${escapeXml(slice.alt)}">`,
    styles.length
      ? `<style>${styles.join('')}@media (prefers-reduced-motion: reduce){*{animation:none!important}}</style>`
      : '',
    defs.length ? `<defs>${defs.join('')}</defs>` : '',
    `<image href="data:image/png;base64,${base}" x="${-bleed}" y="${-bleed}" width="${width + bleed * 2}" height="${height + bleed * 2}"/>`,
    `<g transform="translate(${-slice.left} ${-slice.top})">${parts.flatMap((part) => part.body).join('')}</g>`,
    '</svg>',
    '',
  ]
    .filter(Boolean)
    .join('\n');
}

async function main() {
  const manifest = JSON.parse(fs.readFileSync(path.join(STORE_DIR, 'manifest.json'), 'utf8'));
  const complete = manifest.slices.every((slice) => fs.existsSync(path.join(STORE_DIR, slice.svg)));

  let live = null;
  try {
    live = await fetchRepos();
  } catch (error) {
    if (complete) {
      console.warn(`[generate] GitHub API unavailable (${error.message}); keeping existing SVGs.`);
      return;
    }
    console.warn(`[generate] GitHub API unavailable (${error.message}); using fallback data.`);
  }

  const data = { ...(live ?? FALLBACK), season: seasonOf(new Date()) };
  for (const slice of manifest.slices) {
    fs.writeFileSync(path.join(STORE_DIR, slice.svg), buildSlice(slice, manifest.overlays, data), 'utf8');
  }
  console.log(`Generated ${manifest.slices.length} store SVGs (season=${data.season}, latest=${data.latest}, ${live ? 'live' : 'fallback'}).`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
