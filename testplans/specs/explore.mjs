// node explore.mjs <script.mjs> : runs default export (page, fx) and prints whatever it logs
import { chromium } from '@playwright/test';
import * as fx from './fx.mjs';
const mod = await import(process.argv[2].startsWith('/') ? process.argv[2] : './' + process.argv[2]);
const browser = await chromium.launch();
const ctx = await browser.newContext({ baseURL: 'http://localhost:3100', locale: 'en-GB', timezoneId: 'Europe/Madrid', serviceWorkers: 'block', viewport: { width: 1280, height: 900 } });
const page = await ctx.newPage();
page.setDefaultTimeout(8000);
const snap = async (loc = page.locator('body')) => console.log(await loc.ariaSnapshot());
try { await mod.default(page, fx, snap, ctx, browser); } catch (e) { console.log('ERR', e.message.split('\n').slice(0, 6).join('\n')); await snap().catch(() => {}); }
await browser.close();
