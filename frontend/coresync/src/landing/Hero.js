import { useEffect, useMemo, useRef, useState } from 'react';
import { useTheme } from '../theme/ThemeContext';
import { heroFor, resolveHeroIndex } from './heroPicker';
import styles from './landing.module.css';

// Scrim colour = the theme's page colour (--cs-bg); its strength comes per image from the manifest (DS-16).
const SCRIM_RGB = { light: '246, 247, 249', dark: '11, 17, 28' };
const base = (id, size) => `/img/hero/${id}-${size}`;
const FORMATS = ['avif', 'webp'];   // best first

function initialIndex() {
  const params = new URLSearchParams(window.location.search);
  return resolveHeroIndex({
    fixed: import.meta.env.VITE_HERO_FIXED,
    query: params.get('hero'),
    allowQuery: import.meta.env.DEV || import.meta.env.VITE_HERO_PIN === '1',
    saveData: Boolean(navigator.connection?.saveData),
    session: window.sessionStorage,
    local: window.localStorage,
  });
}

/** One image, art-directed: portrait `sm` on phones, `md` on tablets and small laptops, `lg` above; AVIF, then WebP. */
function HeroPicture({ image, smallOnly, onLoad, visible }) {
  const [x, y] = image.focal;
  const sources = smallOnly ? [['sm', null]] : [['sm', '(max-width: 767px)'], ['md', '(max-width: 1280px)'], ['lg', null]];
  return (
    <picture className={`${styles.heroLayer} ${visible ? styles.heroVisible : ''}`} data-hero-id={image.id}>
      {sources.flatMap(([size, media]) => FORMATS.map((ext) => (
        <source key={`${size}-${ext}`} type={`image/${ext}`} media={media || undefined} srcSet={`${base(image.id, size)}.${ext}`} />
      )))}
      <img src={`${base(image.id, smallOnly ? 'sm' : 'md')}.${smallOnly ? 'webp' : 'jpg'}`} alt="" decoding="async" fetchpriority="high"
        style={{ objectPosition: `${x * 100}% ${y * 100}%` }} onLoad={onLoad} />
    </picture>
  );
}

/**
 * Landing hero background (DS-25): one random image from the active theme's set per session, only that one downloaded.
 * A theme switch keeps the index and crossfades to the paired image (reduced motion: the global rule makes it a swap).
 * Decorative (`alt=""`, `aria-hidden`): the headline carries the meaning.
 */
export default function Hero() {
  const { resolved } = useTheme();
  const theme = resolved === 'dark' ? 'dark' : 'light';
  const index = useMemo(initialIndex, []);
  const smallOnly = useMemo(() => Boolean(navigator.connection?.saveData), []);
  const image = heroFor(theme, index);
  // Layers: the current image and, while it loads, the one it replaces.
  const [layers, setLayers] = useState([{ image, loaded: false }]);
  const timer = useRef(null);

  useEffect(() => {
    setLayers((current) => (current[current.length - 1].image.id === image.id ? current
      : [...current.slice(-1), { image, loaded: false }]));
  }, [image]);
  useEffect(() => () => clearTimeout(timer.current), []);

  const loaded = (id) => {
    setLayers((current) => current.map((layer) => (layer.image.id === id ? { ...layer, loaded: true } : layer)));
    clearTimeout(timer.current);   // drop the old layer once the fade (200 ms) is over
    timer.current = setTimeout(() => setLayers((current) => current.filter((layer, i) => i === current.length - 1 || !layer.loaded)
      .slice(-1)), 400);
  };

  const top = layers[layers.length - 1];
  return (
    <div className={styles.hero} aria-hidden="true" data-hero-theme={theme}
      style={{ '--hero-scrim': `rgba(${SCRIM_RGB[theme]}, ${top.image.scrim})`, '--hero-scrim-0': `rgba(${SCRIM_RGB[theme]}, 0)` }}>
      {layers.map((layer) => (
        <HeroPicture key={layer.image.id} image={layer.image} smallOnly={smallOnly} visible={layer.loaded}
          onLoad={() => loaded(layer.image.id)} />
      ))}
      <div className={styles.heroScrim} />
    </div>
  );
}
