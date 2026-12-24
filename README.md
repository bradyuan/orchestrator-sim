# orchestrator-sim

[FIP-0118](https://github.com/filecoin-project/FIPs/blob/master/FIPS/fip-0118.md) splits Filecoin's service stream between
Service Orchestrators by payment volume. Today a governance body decides who gets in and removes anyone paying themselves.
Phase 2 opens registration to everyone. **This asks which splitting rule still works on that day.**

## Result

Five fakers join eight honest Orchestrators for three years (12 quarters). Each faker picks whatever fake activity earns it most.
Averages of 400 runs.

| Rule | Fakers' part of the stream | Honest part | Honest part after the cost of the bond | Burned |
|---|--:|--:|--:|--:|
| Volume (the Phase 1 rule) | 99.9% | 0.1% | 0.1% | 0% |
| Unique paying clients | over 99.9% | under 0.1% | under 0.1% | 0% |
| Square root of each client's spend | over 99.9% | under 0.1% | under 0.1% | 0% |
| Volume weighted by client age | 99.9% | 0.1% | 0.1% | 0% |
| Payout capped at 0.8 x fees burned | 0% | 0.1% | 0.1% | 99.9% |
| **Volume, a bond of 4x payout, an audit that catches 30%** | **0%** | **97.9%** | **85.9%** | **2.1%** |
| The same, payout capped at half the volume brought | 0% | 8.1% | 7.1% | 91.9% |

**Changing the metric does not help.** The network fee is 0.5%, so moving fake money is nearly free, and each metric only changes
what a faker buys. At the 10% service weight the FIP starts from, a quarter's stream is about $220,000. We assume $3,500 of real volume
beside it, the FIP's target for its first gate (`VOL_TARGET_ENTRY`), not a measured figure. On that assumption, one
party paying itself $100,000 spends $500 in fees and takes 97% of the stream, about $212,000.

**A bond with an audit does help**, and the size it needs is a formula: `(1 - q) / (q + r)` times the payout, where `q` is the chance a
faker is caught in a quarter and `r` the quarterly cost of locking money. If the payout cannot be held back, it is `1 / (q + r)`.

| Caught per quarter | Bond, payout held | Bond, payout not held |
|--:|--:|--:|
| 5% | 11.9x | 12.5x |
| 10% | 6.9x | 7.7x |
| 20% | 3.5x | 4.3x |
| 30% | 2.1x | 3.0x |
| 50% | 0.9x | 1.9x |

So the useful question is how often self-dealing can be caught.

## What this does not show
- **The 30% catch rate is assumed, not measured.** The bond result depends on it: at 5% caught, a 4x bond fails and fakers take 94% again.
- "0%" for the bond rows means faking loses money for a faker who only wants the payout. Someone with another motive is not modelled.
- Paying real, independent clients to spend is not modelled, and would be harder to catch.
- Real volume is assumed, not measured: it starts at $3,500, FIP-0118's entry target for the first volume gate (`VOL_TARGET_ENTRY`,
  which the FIP says is calibrated to current Filecoin Pay values), and grows 50% a quarter. If it triples every quarter
  for three years, fakers still take about two thirds under the volume rule.
- FIL at $0.44 (2026-12-23), 20M FIL issued a year (the FIP's indicative figure), $0.50 to run one fake client. `results.json` has
  the same table at FIL $0.20 and $2, gas $0.05 and $10, a 5% fee, half the issuance, and 1 to 20 fakers. The order never changes.

## Run it
```
pip install numpy
python3 sim.py        # about 6 seconds, writes results.json
python3 test_sim.py   # 502 checks: brute-force best responses, the bond formula against coin flips, money adds up
```
`SPEC.md` is a draft design for Phase 2. `src/` is an interface sketch, not compiled.

Built with Claude Code. MIT license.
