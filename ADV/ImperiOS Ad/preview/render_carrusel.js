// Exporta un carrusel HTML (una diapositiva por #n) a PNG 1080×1350 y, si se pide, a un PDF para LinkedIn.
// Uso: node render_carrusel.js <src/carrusel-x.html> <n_diapositivas> <out_dir> <prefijo> [pdf_salida]
// Ej.:  node render_carrusel.js src/carrusel-preguntas.html 8 out/carruseles/preguntas preguntas imperios-carrusel-preguntas-linkedin.pdf
// Variables: PW (módulo de Playwright, por defecto playwright-core), SCALE (deviceScaleFactor, por defecto 1).
const { chromium } = require(process.env.PW || 'playwright-core');
const fs = require('fs'), path = require('path');
const { execFileSync } = require('child_process');
(async () => {
  const [src, count, out, prefix, pdf] = process.argv.slice(2);
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch();
  const files = [];
  for (let i = 1; i <= +count; i++) {
    const p = await b.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: +(process.env.SCALE || 1) });
    await p.goto('file://' + path.resolve(src) + '#' + i);
    await p.evaluate(() => window.ready);
    const f = path.join(out, `${prefix}-${String(i).padStart(2, '0')}.png`);
    await p.screenshot({ path: f });
    files.push(f);
    await p.close();
  }
  await b.close();
  if (pdf) {
    // PDF de una página por diapositiva (LinkedIn lo muestra como documento deslizable)
    execFileSync('python3', ['-c', `import sys
from PIL import Image
ims=[Image.open(f).convert('RGB') for f in sys.argv[2:]]
ims[0].save(sys.argv[1], save_all=True, append_images=ims[1:], resolution=144)`, path.join(out, pdf), ...files]);
  }
  console.log(files.join('\n') + (pdf ? '\n' + path.join(out, pdf) : ''));
})();
