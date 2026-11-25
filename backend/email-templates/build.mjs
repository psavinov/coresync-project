// Compile src/<name>/<lang>.mjml → ../src/email_delivery/compiled/<name>/<lang>.html (plans/11 I-11.02).
// Plain-text versions (<lang>.txt) are copied as they are. `--check` fails if the committed output is stale.
import fs from 'node:fs';
import path from 'node:path';
import mjml2html from 'mjml';

const SRC = path.resolve('src');
const OUT = path.resolve('../src/email_delivery/compiled');
const check = process.argv.includes('--check');
let stale = 0;
let count = 0;

function write(file, content) {
  const current = fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : null;
  if (current === content) return;
  if (check) { stale += 1; console.error(`stale: ${path.relative(OUT, file)}`); return; }
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, content);
}

for (const name of fs.readdirSync(SRC)) {
  if (name.startsWith('_')) continue;
  const dir = path.join(SRC, name);
  if (!fs.statSync(dir).isDirectory()) continue;
  for (const file of fs.readdirSync(dir)) {
    const [lang, ext] = file.split('.');
    const source = path.join(dir, file);
    if (ext === 'mjml') {
      const { html, errors } = await mjml2html(fs.readFileSync(source, 'utf8'), {
        filePath: source, validationLevel: 'strict', minify: false,
        ignoreIncludes: false,   // MJML 5 ignores mj-include by default; ours are local partials
        includePath: SRC,        // and only allows includes inside this folder
      });
      if (errors.length) {
        console.error(`${name}/${file}:`, errors.map((e) => e.formattedMessage).join('\n'));
        process.exit(1);
      }
      write(path.join(OUT, name, `${lang}.html`), html);
      count += 1;
    } else if (ext === 'txt') {
      write(path.join(OUT, name, `${lang}.txt`), fs.readFileSync(source, 'utf8'));
    }
  }
}
if (check && stale) { console.error(`${stale} compiled file(s) out of date: run npm run build`); process.exit(1); }
console.log(`${check ? 'checked' : 'compiled'} ${count} template(s)`);
