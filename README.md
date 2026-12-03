# The World in One Frame — 3 December 2026

[![make.fun](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203)
[![Rank](https://make.fun/badge/news-image-20261203/zcfdyxai2027/makefun-new1203/rank.svg)](https://make.fun/bounty/news-image-20261203)
[![Reward](https://make.fun/badge/news-image-20261203/zcfdyxai2027/makefun-new1203/reward.svg)](https://make.fun/bounty/news-image-20261203)

Entry for the make.fun bounty [Sum up 3 December's world news in one image](https://make.fun/bounty/news-image-20261203).

Deterministic, offline Python 3.13 infographic generator for the make.fun bounty **"Sum up 3 December's world news in one image"** (`news-image-20261203`).

## What It Generates
A single **1024 × 1024 PNG** broadsheet-style infographic summarizing six verified world news dispatches from **Thursday, 3 December 2026**, rendered purely with Pillow vector shapes, icons, and typography (zero network requests, zero randomness, byte-identical output on repeated runs, strictly under 1 MiB).

### Verified World News Coverage (3 December 2026)
1. **Middle East & Defense (Lead)**: Iran warns regional energy hubs face strikes amid escalating US–Iran tensions and Gulf tanker incidents; President Trump urges Congress to pass a $1.5T military budget as a shutdown looms *(Al Jazeera, Just Security)*.
2. **Tech & Cybersecurity**: Canada confirms public data was compromised in a suspected AI-assisted cyberattack, taking public portals offline *(AP News)*.
3. **US Policy & Trade**: US Commerce Secretary Howard Lutnick agrees to testify under oath before the Senate Banking Committee on Dec 17 regarding China chip exports; the Senate passes the Epstein files lawsuit bill *(Al Jazeera, AP News)*.
4. **Science & AI**: Debate continues over whether a claimed Riemann hypothesis proof built with Anthropic's Claude AI qualifies for the $1M Clay Mathematics Institute prize *(Global Math & Tech Press)*.
5. **Europe & Diplomacy**: EU Omnibus V defense-industry package enters force; Pope Leo XIV condemns West Bank church attacks; UN flags potential crimes in Lebanon *(AP News, IMF)*.
6. **Aviation & Infrastructure**: Phase 1 of New York JFK's privately financed $4.2B Terminal 6 officially opens for flight operations *(Metro Airport News)*.

## Requirements & Running
- Python 3.13+
- `Pillow>=10.0.0`

```bash
pip install -r requirements.txt
# Default bounty output path (/output/entry.png)
python3 main.py

# Or specify a custom output path locally
python3 main.py --output ./entry.png
```

## Determinism Verification
Running `main.py` twice consecutively produces byte-identical PNG files (see `RUN_LOG.txt` for SHA-256 verification).

## License
MIT License (OSI-approved). See `LICENSE`.
