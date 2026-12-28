// node scripts/draw_training.cjs folder   Draws every batch of texts in the folder with a real browser. Only the training families are ever asked for.
const {existsSync, readFileSync, readdirSync, writeFileSync} = require('node:fs');
const {chromium} = require(process.env.PLAYWRIGHT ?? 'playwright');
const folder = process.argv[2];
// Faces that are not installed are looked for in the folders of FONTS, separated by semicolons.
const names = {300: 'Light', 400: 'Regular', 500: 'Medium', 600: 'SemiBold', 700: 'Bold', 900: 'Black'};
const loose = {'IBM Plex Sans Arabic': ['IBMPlexSansArabic', 'ttf', [400, 500, 600, 700]], 'Thmanyah Sans': ['thmanyahsans', 'otf', [300, 400, 500, 700, 900]], 'Thmanyah Serif Display': ['thmanyahserifdisplay', 'otf', [300, 400, 500, 700, 900]], 'Thmanyah Serif Text': ['thmanyahseriftext', 'otf', [300, 400, 500, 700, 900]], 'Jenine': ['Jenine', 'otf', [400]]};
const find = (file) => (process.env.FONTS ?? '').split(';').map((place) => `${place}/${file}`).find(existsSync);
const faces = Object.entries(loose).flatMap(([family, [stem, type, weights]]) => weights.map((weight) => {const file = find(`${stem}-${names[weight]}.${type}`); return file ? `@font-face{font-family:"${family}";font-weight:${weight};src:url("data:font/${type};base64,${readFileSync(file).toString('base64')}")}` : '';})).join('');
(async () => {
  const browser = await chromium.launch(); const page = await browser.newPage({viewport: {width: 1700, height: 1000}});
  await page.setContent(`<style>${faces}body{margin:20px;background:#fff;color:#000}div{margin-bottom:16px}span{white-space:pre;display:inline-block;padding:4px 10px}</style><body dir="rtl"></body>`);
  for (const file of readdirSync(folder).filter((name) => /^\d+\.json$/.test(name)).sort()) {
    const name = `${folder}/${file.slice(0, -5)}`; if (existsSync(`${name}.boxes`)) continue;
    const boxes = await page.evaluate(async (lines) => {
      document.body.replaceChildren(); const spans = lines.map(([family, weight, size, text]) => {const row = document.createElement('div'); const span = document.createElement('span'); span.textContent = text; span.style.font = `${weight} ${size}px "${family}"`; row.append(span); document.body.append(row); return span;});
      await document.fonts.ready; await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
      return spans.map((span) => {const {x, y, width, height} = span.getBoundingClientRect(); return [x, y, width, height].map(Math.round);});
    }, JSON.parse(readFileSync(`${folder}/${file}`, 'utf8')));
    await page.screenshot({path: `${name}.png`, fullPage: true}); writeFileSync(`${name}.boxes`, JSON.stringify(boxes));
  }
  await browser.close();
})();
