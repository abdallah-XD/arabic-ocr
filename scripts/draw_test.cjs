// node scripts/draw_test.cjs   Draws the test lines with a real browser, so the letters join the way HarfBuzz joins them and not the way the training code does.
const {readFileSync, writeFileSync} = require('node:fs');
const {resolve} = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(process.env.PLAYWRIGHT ?? 'playwright');
const folder = resolve(__dirname, '../data/test');
const fonts = {'Amiri': `${process.env.FONTS}/Amiri-Regular.ttf`, 'Cairo': `${process.env.FONTS}/Cairo-Variable.ttf`};
(async () => {
  const lines = JSON.parse(readFileSync(`${folder}/lines.json`, 'utf8'));
  const browser = await chromium.launch(); const page = await browser.newPage({viewport: {width: 1400, height: 1000}});
  const faces = Object.entries(fonts).map(([name, file]) => `@font-face{font-family:"${name}";src:url("data:font/ttf;base64,${readFileSync(file).toString('base64')}")}`).join('');
  await page.setContent(`<style>${faces}body{margin:20px;background:#fff;color:#000}div{margin-bottom:24px}span{white-space:pre;display:inline-block}</style><body dir="rtl"></body>`);
  const boxes = await page.evaluate(async (lines) => {
    const spans = lines.map(({text, family, size}) => {const row = document.createElement('div'); const span = document.createElement('span'); span.textContent = text; span.style.font = `${size}px "${family}"`; row.append(span); document.body.append(row); return span;});
    for (const family of new Set(lines.map((line) => line.family))) {await document.fonts.load(`40px "${family}"`, 'سلام'); if (!document.fonts.check(`40px "${family}"`)) throw new Error(family);}
    await document.fonts.ready; await new Promise((done) => setTimeout(done, 500));
    return spans.map((span) => {const {x, y, width, height} = span.getBoundingClientRect(); return [x, y, width, height].map(Math.round);});
  }, lines);
  await page.screenshot({path: `${folder}/sheet.png`, fullPage: true}); writeFileSync(`${folder}/boxes.json`, JSON.stringify(boxes)); console.log(boxes.length, 'drawn'); await browser.close();
})();
