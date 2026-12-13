// Upload fixtures for picture, screenshot and import tests, generated into ./files (git-ignored).
import { mkdirSync, writeFileSync, existsSync, readFileSync } from 'node:fs';
import { randomBytes } from 'node:crypto';
import { deflateSync, crc32 } from 'node:zlib';

const DIR = new URL('./files/', import.meta.url);

function png(w, h, noise) {
  const rows = [];
  for (let y = 0; y < h; y++) rows.push(Buffer.concat([Buffer.from([0]), noise ? randomBytes(w * 3) : Buffer.alloc(w * 3, y % 256)]));
  const chunk = (type, data) => {
    const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
    const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(Buffer.concat([Buffer.from(type), data])) >>> 0);
    return Buffer.concat([len, Buffer.from(type), data, crc]);
  };
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 2;
  return Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), chunk('IHDR', ihdr), chunk('IDAT', deflateSync(Buffer.concat(rows))), chunk('IEND', Buffer.alloc(0))]);
}

// A real 200×200 JPEG (the API rejects degenerate images); 1×1 GIF.
const JPEG = readFileSync(new URL('./fixtures/small.jpg', import.meta.url));
const GIF = Buffer.from('R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw==', 'base64');

export function makeFiles() {
  mkdirSync(DIR, { recursive: true });
  const put = (name, data) => { if (!existsSync(new URL(name, DIR))) writeFileSync(new URL(name, DIR), data); };
  put('small.png', png(200, 200, false));
  put('noise.png', png(1600, 1300, true));                                  // > 2 MB
  put('small.jpg', JPEG);
  put('big.jpg', Buffer.concat([JPEG.subarray(0, -2), randomBytes(3 * 1024 * 1024), Buffer.from([0xff, 0xd9])]));   // > 2 MB
  put('small.gif', GIF);
  put('doc.pdf', Buffer.from('%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'));
}

if (import.meta.url === `file://${process.argv[1]}`) makeFiles();
