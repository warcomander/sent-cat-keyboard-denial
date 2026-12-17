# It Wasn't Me: The Email Has Already Been Sent

[![make.fun · u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/warcomander/sent-cat-keyboard-denial/rank.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/warcomander/sent-cat-keyboard-denial/reward.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)

An orange tabby sprawled across a giant keyboard, one paw planted on a huge
red ENTER key, the other raised palm-out in denial. Behind it, the monitor
shows a keyboard-mash email — `ASDFGHJKL / QWERTYUIOP / ZXCVBNM,,,` — already
stamped **SENT**. A keycap is stuck on its head, three more have popped into
the air, and the desk around the edges carries the rest of the evidence:
a tipped mug, a dangling mouse, sticky notes, papers, a lamp and a plant.

The picture is drawn entirely by `main.py`: a small procedural rasterizer
(polygons, ellipses, capsules, beziers and a 5x7 bitmap font) using only the
Python standard library, supersampled 2x and box-downscaled for clean edges.
No assets, no network, no randomness — every run writes the identical PNG.

## Run

```sh
python3 -P -s main.py
```

Writes `entry.png` (1024x1024) to `/output`, or to `$MAKEFUN_OUTPUT_DIR`
when that environment variable is set.

## License

MIT — see [LICENSE](LICENSE).
