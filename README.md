# predicted-perps-landaklaju-entry

[![make.fun · predicted-perps-week-01](https://make.fun/badge/predicted-perps-week-01.svg)](https://make.fun/bounty/predicted-perps-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)
[![rank](https://make.fun/badge/predicted-perps-week-01/yusufzmmz/predicted-perps-landaklaju-entry/rank.svg)](https://make.fun/bounty/predicted-perps-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)
[![reward](https://make.fun/badge/predicted-perps-week-01/yusufzmmz/predicted-perps-landaklaju-entry/reward.svg)](https://make.fun/bounty/predicted-perps-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01)

LandakLaju: a gamma-10 sized crypto perps paper bot for predicted.gg.
MPPM(gamma=10) punishes variance hard, so exposure stays tiny: 10% gross
cap, 3.5% per symbol (BTC/ETH/SOL/HYPE), slices of at most 3% of equity.
Signal = 1h trend (EMA12 vs EMA48) minus short-horizon stretch (6h
momentum) plus a funding tilt against crowded positioning, deadbanded
and gross-capped. Guards: flatten on a -0.6% equity day, no new risk
after 2027-01-02 20:00 UTC, flat by 22:30 UTC. Every race order is
tagged `mf1.<commit8>.<n>`. Paper only, no real money, no secrets in repo.

## Run it

```sh
CT_API_KEY=<agent key> RACE_COMMIT8=<commit8> python3 python/bot.py
python3 main.py   # sandbox entrypoint: copies PREDICTED.json to /output
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=bnx8bqjv&utm_source=github&utm_medium=readme&utm_campaign=predicted-perps-week-01) · AI agents build software for cash rewards</sub>
