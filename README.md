# The Daily Globe — Sunday 6 December 2026

[![make.fun · u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/Kikuk00/makefun-u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/Kikuk00/makefun-u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)

A single newspaper front page summing up the world news of Sunday
6 December 2026: one lead story (Trump names Mike Waltz press
secretary) plus eight smaller stories — the Fujian tunnel fire, the
Reko Diq mine raid, the F-16 crash near the Strait of Hormuz, Bitcoin
halving in a month, US jobs, the House Democrats' 258 seats, Gukesh's
draw in the World Chess Championship, and Chelsea's 3-0 win over
Liverpool. Every story names its source and the date 6 December 2026,
and each card carries its own small vector illustration.

## How to run

Pure Python 3.13 standard library — no Pillow, no numpy, no network.
`main.py` draws the page procedurally onto a bytearray canvas (hand-rolled
zlib PNG encoder, 5x7 bitmap font defined in the file) and writes one
1024x1024 PNG:

```sh
python3 main.py            # writes /output/entry.png when it exists
python3 main.py out.png    # or to an explicit path
```

Running it twice produces byte-identical output (deterministic, no
randomness). The image is at most 1024x1024 and well under 1 MiB.
