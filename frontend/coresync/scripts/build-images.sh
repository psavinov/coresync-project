#!/bin/sh
# Rebuilds the responsive landing-page backgrounds in public/img from the source JPEGs (I-09.14).
# Needs macOS `sips`, `avifenc` (libavif) and `cwebp` (libwebp). Outputs are committed.
set -eu
cd "$(dirname "$0")/../public/img"
tmp=$(mktemp -d)
for n in hero-bg call-to-action-bg; do
  sips -s format png "$n.jpg" --out "$tmp/$n-lg.png" >/dev/null
  sips -s format png -Z 1280 "$n.jpg" --out "$tmp/$n-md.png" >/dev/null
  h=$(sips -g pixelHeight "$n.jpg" | awk '/pixelHeight/{print $2}')
  sips -s format png -c "$h" $((h * 3 / 4)) "$n.jpg" --out "$tmp/$n-crop.png" >/dev/null   # portrait crop for phones
  sips -z 1000 750 "$tmp/$n-crop.png" --out "$tmp/$n-sm.png" >/dev/null
  for s in sm md lg; do
    avifenc -q 45 -s 4 "$tmp/$n-$s.png" "$n-$s.avif" >/dev/null
    cwebp -quiet -q 70 "$tmp/$n-$s.png" -o "$n-$s.webp"
  done
done
sips -s format png about-img_2.jpg --out "$tmp/about.png" >/dev/null
avifenc -q 50 -s 4 "$tmp/about.png" about.avif >/dev/null
cwebp -quiet -q 75 "$tmp/about.png" -o about.webp
rm -rf "$tmp"
