/**
 * The inline <head> script in index.html that sets data-bs-theme before the first paint (I-09.18, plans/09 §9.7.4).
 * It reads localStorage['coresync.theme'] (light | dark | system, default system) and resolves "system" with
 * prefers-color-scheme. ThemeProvider (I-09.20) takes over after React mounts.
 *
 * The SPA CSP (I-13.02) must allow it by hash: script-src 'self' 'sha256-N2k89gz9J/B/q66AwfCLauvq/dfSSB+bv75vE3Digbk='.
 * A unit test checks that index.html, THEME_HEAD_SCRIPT and the hash stay in sync.
 */
export const THEME_STORAGE_KEY = 'coresync.theme';

export const THEME_HEAD_SCRIPT = "(function(){var p='system';try{p=localStorage.getItem('coresync.theme')||'system'}catch(e){}if(p!=='light'&&p!=='dark')p='system';var d=p==='dark'||(p==='system'&&!!window.matchMedia&&matchMedia('(prefers-color-scheme: dark)').matches);var r=document.documentElement;r.setAttribute('data-bs-theme',d?'dark':'light');r.setAttribute('data-theme-pref',p)})()";

export const THEME_SCRIPT_CSP_HASH = 'sha256-N2k89gz9J/B/q66AwfCLauvq/dfSSB+bv75vE3Digbk=';
