#!/usr/bin/env node
// Regenerates the PNG/ICO app icons in public/ from the SVG sources in public/brand/ (I-09.13).
// Needs `rsvg-convert` (librsvg: `brew install librsvg` / `apt install librsvg2-bin`). Outputs are committed.
import { execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync, rmSync } from 'node:fs';
import { resolve } from 'node:path';

const PUBLIC = resolve(import.meta.dirname, '../public');
const render = (svg, size, out) =>
  execFileSync('rsvg-convert', ['-w', String(size), '-h', String(size), '-o', resolve(PUBLIC, out), resolve(PUBLIC, svg)]);

render('brand/icon.svg', 180, 'apple-touch-icon.png');
render('brand/icon.svg', 192, 'icon-192.png');
render('brand/icon.svg', 512, 'icon-512.png');
render('brand/icon-maskable.svg', 192, 'icon-maskable-192.png');
render('brand/icon-maskable.svg', 512, 'icon-maskable-512.png');

// favicon.ico for clients that ignore favicon.svg: one 32×32 PNG wrapped in an ICO container.
const tmp = resolve(PUBLIC, '.favicon-32.png');
render('brand/mark.svg', 32, '.favicon-32.png');
const png = readFileSync(tmp);
rmSync(tmp);
const header = Buffer.alloc(22);
header.writeUInt16LE(0, 0);          // reserved
header.writeUInt16LE(1, 2);          // type: icon
header.writeUInt16LE(1, 4);          // one image
header.writeUInt8(32, 6);            // width
header.writeUInt8(32, 7);            // height
header.writeUInt16LE(1, 10);         // colour planes
header.writeUInt16LE(32, 12);        // bits per pixel
header.writeUInt32LE(png.length, 14);
header.writeUInt32LE(22, 18);        // image data offset
writeFileSync(resolve(PUBLIC, 'favicon.ico'), Buffer.concat([header, png]));
console.log('brand icons written to public/');
