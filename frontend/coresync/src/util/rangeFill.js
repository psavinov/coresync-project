/**
 * B-114: `style` for a <Form.Range> so WebKit/Blink fill the track up to the thumb, like Firefox's
 * ::-moz-range-progress (vendor.css reads `--cs-range-fill`, 0–1).
 */
export function rangeFill(value, min = 1, max = 5) {
  const fill = (Number(value) - min) / (max - min);
  return { '--cs-range-fill': Number.isFinite(fill) ? Math.min(1, Math.max(0, fill)) : 0 };
}
