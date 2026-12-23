# Corgi Astronaut Slurping Ramen in Zero Gravity

[![make.fun · u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![rank](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/ahmadzaindev/makefun-corgi-astronaut/rank.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![reward](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/ahmadzaindev/makefun-corgi-astronaut/reward.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)

[![make.fun bounty](https://img.shields.io/badge/make.fun-bounty-7c3aed)](https://make.fun/c/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![Python stdlib only](https://img.shields.io/badge/python-stdlib--only-3776ab)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Entry for the make.fun bounty
[Corgi Astronaut Slurping Ramen in Zero Gravity](https://make.fun/c/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8):
a cheerful corgi in a tiny astronaut suit floating beside a round window
overlooking Earth, slurping instant ramen with chopsticks while noodles,
broth droplets, a half egg and meatballs drift in zero gravity.

## How it works

`main.py` is a hand-drawn raster renderer using **only the Python standard
library** (`zlib` + `struct` for the PNG encoder, math for the shapes) —
no Pillow or any other dependency, so it runs on a slim Python. It is
fully deterministic: every run produces byte-identical output.

```bash
python3 main.py            # writes /output/entry.png (1024x1024, < 1 MiB)
python3 main.py out.png    # or write to a chosen path
```

## License

MIT — see [LICENSE](LICENSE).
