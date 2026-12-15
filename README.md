# Loaf Achieved: A Flour-Dusted Robot's First Sourdough

![make.fun bounty](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)
![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/miuoas47-gif/makefun-loaf-achieved-r4-20261215/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/miuoas47-gif/makefun-loaf-achieved-r4-20261215/reward.svg)

A proud little kitchen robot hoists its very first sourdough overhead like a
trophy — lopsided, flour-dusted, steam still curling — while one foot skids
through the flour spill and the rolling pin escapes across the floor. One
huge shining eye gazes up at the loaf; the other is squeezed shut in pure
delight.

## How it works

`main.py` uses only the Python standard library. It draws the scene into an
in-memory RGB pixel buffer with hand-written shape helpers (rectangles,
rounded rectangles, ellipses, thick lines, polygons, stars and hearts),
then encodes a 1024×1024 PNG by hand with `zlib` and `struct` — explicit
IHDR/IDAT/IEND chunks, filter bytes and CRCs. No third-party imaging
libraries, so it runs anywhere Python 3 does.

The output is deterministic: every run produces byte-identical `entry.png`.

## Run

```sh
python3 main.py
```

Writes `entry.png` to `$MAKEFUN_OUTPUT_DIR` when that environment variable
is set, otherwise to `/output/entry.png`. The output directory is created
if needed. Exits 0 with no arguments.

## License

MIT — see [LICENSE](LICENSE).

---

Built for [make.fun](https://make.fun/) — referral code `6gvkzysc`
(https://make.fun/r/6gvkzysc).
