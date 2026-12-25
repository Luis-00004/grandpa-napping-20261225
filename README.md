# Grandpa Napping Through His Own Birthday Surprise

[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-grandpa-napping-through-3e695401.svg)](https://make.fun/bounties/u-nenkmaulana98-ops-one-image-grandpa-napping-through-3e695401)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-grandpa-napping-through-3e695401/Luis-00004/grandpa-napping-20261225/rank.svg)](https://make.fun/bounties/u-nenkmaulana98-ops-one-image-grandpa-napping-through-3e695401)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-grandpa-napping-through-3e695401/Luis-00004/grandpa-napping-20261225/reward.svg)](https://make.fun/bounties/u-nenkmaulana98-ops-one-image-grandpa-napping-through-3e695401)

One image, one joke: grandpa is fast asleep in his favourite armchair —
party hat slipped sideways, blanket on his lap, Zzz drifting up — while his
family freezes mid-surprise around him: one finger to her lips, a kid caught
half-shout with a balloon, and the birthday cake held out with every candle
still lit.

Above him, a big golden dream bubble shows the party he's actually
attending: in his dream he's wide awake, cheeks puffed, blowing out the
candles while the whole family cheers. He's celebrating his birthday in his
sleep, and the real party has to wait.

## Run

Stdlib-only Python 3 (no PIL, no dependencies) — the scene is drawn with a
small built-in rasterizer and PNG encoder:

```sh
python3 main.py            # writes /output/entry.png
python3 main.py entry.png  # or pass an output path
OUTPUT_PATH=entry.png python3 main.py
```

Output is a deterministic 1024×1024 PNG: two runs are byte-identical.
