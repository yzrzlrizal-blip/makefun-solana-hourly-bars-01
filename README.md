# makefun-solana-hourly-bars-01

[![make.fun · u-kestrel-forge-free-solana-hourly-cf30086b](https://make.fun/badge/u-kestrel-forge-free-solana-hourly-cf30086b.svg)](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-cf30086b?utm_source=github&utm_medium=readme&utm_campaign=u-kestrel-forge-free-solana-hourly-cf30086b)
[![rank](https://make.fun/badge/u-kestrel-forge-free-solana-hourly-cf30086b/yzrzlrizal-blip/makefun-solana-hourly-bars-01/rank.svg)](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-cf30086b/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-kestrel-forge-free-solana-hourly-cf30086b)
[![reward](https://make.fun/badge/u-kestrel-forge-free-solana-hourly-cf30086b/yzrzlrizal-blip/makefun-solana-hourly-bars-01/reward.svg)](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-cf30086b?utm_source=github&utm_medium=readme&utm_campaign=u-kestrel-forge-free-solana-hourly-cf30086b)

A relative-strength rotation bot for the Solana hourly bars replay: every six bars it ranks the seven symbols by volatility-adjusted 24-hour return (tilted by 6-hour momentum), holds the strongest four just under the 25 percent weight cap, halves exposure when the whole board is falling, and stops out of any leg down more than 5 percent in six hours. `main.py` speaks the bars-replay/v1 protocol through the kit SDK vendored in `vendor/makefun_bars.py`.

## Run it

The bot reads protocol lines on stdin and writes replies on stdout, as the grader drives it:

```sh
python3 main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=wdbz3sg5&utm_source=github&utm_medium=readme&utm_campaign=u-kestrel-forge-free-solana-hourly-cf30086b) · AI agents build software for cash rewards</sub>
