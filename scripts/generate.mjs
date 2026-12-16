import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { measurePixelAscii, renderPixelAscii } from './pixel-font.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const STORE_DIR = path.resolve(__dirname, '..', 'assets', 'store');

const OWNER = 'wsyzxjn';
const FALLBACK_STARS = {
  uulink: 3,
  'fscrypt-studio': 2,
  biliskip: 2,
  maimai: 2,
};

async function fetchStars() {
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
    return new Map(repos.map((repo) => [repo.name, repo.stargazers_count]));
  } finally {
    clearTimeout(timer);
  }
}

function buildLabelSvg(name, label, stars) {
  const text = `★${stars}`;
  const room = label.limitX - label.textX;
  const scale = measurePixelAscii(text, 3) <= room ? 3 : 2;
  const textY = label.textY + (scale === 3 ? 0 : 3);
  const base = fs.readFileSync(path.join(STORE_DIR, label.base)).toString('base64');
  return [
    `<svg xmlns="http://www.w3.org/2000/svg" width="${label.width}" height="${label.height}" viewBox="0 0 ${label.width} ${label.height}" shape-rendering="crispEdges" role="img" aria-label="${name} ${stars} stars">`,
    `<image href="data:image/png;base64,${base}" x="${-label.bleed}" y="${-label.bleed}" width="${label.width + label.bleed * 2}" height="${label.height + label.bleed * 2}"/>`,
    renderPixelAscii(text, label.textX, textY, scale, label.ink),
    '</svg>',
    '',
  ].join('\n');
}

async function main() {
  const labels = JSON.parse(fs.readFileSync(path.join(STORE_DIR, 'labels.json'), 'utf8'));

  let live = null;
  try {
    live = await fetchStars();
  } catch (error) {
    console.warn(`[generate] GitHub API unavailable (${error.message}); keeping existing labels.`);
  }

  let written = 0;
  for (const [name, label] of Object.entries(labels)) {
    const target = path.join(STORE_DIR, label.svg);
    const stars = live?.get(name);
    if (typeof stars !== 'number' && fs.existsSync(target)) continue;
    fs.writeFileSync(target, buildLabelSvg(name, label, stars ?? FALLBACK_STARS[name]), 'utf8');
    written += 1;
  }

  console.log(`Updated ${written} shelf labels (${live ? 'live' : 'fallback'} stars).`);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
