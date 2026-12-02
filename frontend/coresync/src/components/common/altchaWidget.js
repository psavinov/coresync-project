/**
 * Registers <altcha-widget> from ALTCHA's "external" build (I-13.02): its styles come from a stylesheet and its
 * proof-of-work worker from a file we serve (BotCheck passes `workerurl`), so the strict CSP needs neither
 * 'unsafe-inline' styles nor blob: workers. Loaded lazily by BotCheck, so only forms with the widget pay for it.
 */
import 'altcha/external';
import 'altcha/altcha.css';
