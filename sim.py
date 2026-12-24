"""Which rule for splitting Filecoin's service stream survives open registration?

Agent-based simulation for FIP-0118 Phase 2. Honest Orchestrators bring real paying clients.
Fakers register freely and pay themselves. Each faker picks the amount of fake volume that
earns it the most, given what everyone else does. Needs numpy only.

  python3 sim.py            all tables -> results.json
  python3 sim.py --quick    fewer runs
"""
import json, sys
import numpy as np

# From FIP-0118 and the FilecoinPayV1 source
FEE = 0.005                                   # network fee, 1/200 of every settlement, burned
ENTRY, RATIO, STEP, BASE, CAP = 3500.0, 2.7, 0.05, 0.10, 0.50
ISSUANCE_Q = 20e6 / 4                         # FIL a quarter ("~20M FIL / year ... indicative")
# Our assumptions, all swept in sweep()
PRICE = 0.44                                  # USD per FIL, spot 2026-12-23
GAS = 0.50                                    # USD to fund and run one more fake payer for a quarter
GROWTH = 1.5                                  # genuine volume multiplies by this each quarter
HONEST, FAKERS, QUARTERS = 8, 5, 12
AGE_FULL = 4                                  # retention: quarters until a payer counts in full


def equilibrium(pool, unit_cost, genuine, k):
    """Score each of k identical fakers buys, when pool is split by score and score costs unit_cost.

    A faker solves max pool*s/(genuine+k*s) - unit_cost*s, the others held fixed. The first-order
    condition is pool*(T-s)/T^2 = unit_cost with T = genuine + k*s, a quadratic in T."""
    if k == 0 or pool <= 0: return 0.0
    if genuine > 0 and pool / genuine <= unit_cost: return 0.0   # not worth the first dollar
    a, b, c = unit_cost, -pool * (1 - 1 / k), -pool * genuine / k
    T = (-b + np.sqrt(b * b - 4 * a * c)) / (2 * a)
    return max(0.0, (T - genuine) / k)


def unit(metric, fee, gas):
    """(USD to buy one unit of score, fake USD volume moved per unit of score), cheapest way."""
    if metric in ('volume', 'retention', 'audit', 'auditcap'): return fee, 1.0
    if metric == 'payers': return gas + fee * 1.0, 1.0           # $1 per fake payer, the dust floor
    if metric == 'sqrt':                                         # sum of sqrt(spend) over payers
        v = gas / fee                                            # best spend per fake payer
        return (gas + fee * v) / np.sqrt(v), v / np.sqrt(v)
    raise ValueError(metric)


def score(metric, vols, ages):
    if metric in ('volume', 'audit', 'auditcap'): return vols.sum()
    if metric == 'payers': return float((vols >= 1).sum())
    if metric == 'sqrt': return np.sqrt(vols).sum()
    if metric == 'retention': return (vols * np.minimum(ages, AGE_FULL) / AGE_FULL).sum()


def audit_margin(q, beta, r, held=True):
    """What a faker keeps of each payout dollar. Caught (chance q): the bond is lost, and the payout too
    if it was still held back. r is the quarterly cost of locking the bond."""
    return 1 - (q if held else 0) - q * beta - r * beta


def bond_needed(q, r, held=True):
    """Smallest bond, as a multiple of payout, at which faking stops paying."""
    return (1 - (q if held else 0)) / (q + r)


def panel(n, bad):
    """Chance that honest scorers hold a majority of a random n-person panel when a share `bad` is bought."""
    from math import comb
    return sum(comb(n, i) * (1 - bad) ** i * bad ** (n - i) for i in range(n // 2 + 1, n + 1))


def run(metric, rng, fakers=FAKERS, fee=FEE, price=PRICE, gas=GAS, growth=GROWTH, issuance=ISSUANCE_Q,
        quarters=QUARTERS, rebate=0.8, q=0.3, beta=4.0, fp=0.02, r=0.03, cap=0.5, fake_gate=True):
    n = rng.integers(3, 12, HONEST)
    vols = [rng.lognormal(0, 1.2, k) for k in n]
    tot = sum(v.sum() for v in vols)
    vols = [v * ENTRY / tot for v in vols]
    ages = [np.ones(len(v)) for v in vols]
    steps, w2, out = 0, 0.05, dict(pool=0., fake=0., honest=0., burn=0., bondcost=0., fakecost=0., fakevol=0., real=0.)
    for t in range(quarters):
        ceiling = min(CAP, 0.05 * (t + 2))
        w2 = min(ceiling, BASE + STEP * steps)
        pool = w2 * issuance * price
        real = sum(v.sum() for v in vols)
        G = sum(score(metric if metric != 'rebate' else 'volume', v, a) for v, a in zip(vols, ages))
        fv = bond = 0.
        if metric == 'rebate':                 # payout never above rebate x fees burned
            hp = min(pool, rebate * fee * real); fp_ = 0.; cost = 0.
        else:
            m = audit_margin(q, beta, r) if metric in ('audit', 'auditcap') else 1.0
            c, vol_per = unit(metric, fee, gas)
            # retention: a fake payer counts only 1/4 in its first quarter, then more, like a real one
            if metric == 'retention':
                a = min(t + 1, AGE_FULL) / AGE_FULL; c, vol_per = c / a, vol_per / a
            s = equilibrium(pool * m, c, G, fakers) if m > 0 else 0.
            T = G + fakers * s
            fshare = fakers * s / T if T else 0.
            fv, cost = fakers * s * vol_per, fakers * s * c
            fp_, hp = pool * fshare, pool * (1 - fshare)
            if metric in ('audit', 'auditcap'):
                if metric == 'auditcap':        # nobody is paid more than cap x the volume they brought
                    hp = min(hp, cap * real); fp_ = min(fp_, cap * fv)
                caught = rng.random(fakers) < q
                bond += beta * hp
                each = fp_ / max(fakers, 1)
                cost += each * beta * (caught.sum() + r * fakers)
                fp_ = each * (~caught).sum()
                wrong = rng.random(HONEST) < fp   # honest Orchestrators wrongly flagged lose the quarter
                w = np.array([v.sum() for v in vols]); hp *= 1 - (w * wrong).sum() / w.sum()
        out['pool'] += pool; out['fake'] += fp_; out['honest'] += hp; out['burn'] += pool - fp_ - hp
        out['bondcost'] += r * bond; out['fakecost'] += cost; out['fakevol'] += fv; out['real'] += real
        agg = real + (fv if fake_gate else 0.)
        if t >= 1 and steps < 8 and agg >= ENTRY * RATIO ** steps: steps += 1
        for i in range(HONEST):                # clients grow, 10% leave, new ones replace them
            vols[i] = vols[i] * growth * rng.lognormal(0, .1, len(vols[i])); ages[i] = ages[i] + 1
            left = rng.random(len(vols[i])) < .10; ages[i][left] = 1
    out['steps'] = steps
    return out


def many(metric, runs, seed=1, **kw):
    rows = [run(metric, np.random.default_rng([seed, i]), **kw) for i in range(runs)]
    A = {k: np.array([x[k] for x in rows]) for k in rows[0]}
    P = A['pool']
    return dict(fake_share=float((A['fake'] / P).mean()), honest_share=float((A['honest'] / P).mean()),
                honest_net_share=float(((A['honest'] - A['bondcost']) / P).mean()),
                honest_paid_per_real=float((A['honest'] / A['real']).mean()),
                burned=float((A['burn'] / P).mean()), fake_profit_usd=float((A['fake'] - A['fakecost']).mean()),
                fake_volume_per_real=float((A['fakevol'] / A['real']).mean()), gates=float(A['steps'].mean()),
                sd_fake_share=float((A['fake'] / P).std()), pool_usd=float(P.mean()))


NAMES = dict(volume='Volume (Phase 1 rule)', payers='Unique paying clients', sqrt='Square root per client',
             retention='Volume x client age', rebate='Payout capped at 0.8 x fees burned',
             audit='Volume + bond 4x payout + audit that catches 30%',
             auditcap='Same, and payout capped at 0.5 x volume')


def main():
    runs = 60 if '--quick' in sys.argv else 400
    res = {'runs': runs}
    first = BASE * ISSUANCE_Q * PRICE
    res['first_quarter'] = dict(pool_usd=first, real_volume=ENTRY, one_faker_pays_itself=100000,
        cost_usd=100000 * FEE, share=100000 / (100000 + ENTRY), payout_usd=first * 100000 / (100000 + ENTRY),
        all_gates_volume=sum(ENTRY * RATIO ** i for i in range(8)),
        all_gates_fee=FEE * sum(ENTRY * RATIO ** i for i in range(8)),
        fee_needed_so_faking_does_not_pay=first / ENTRY)
    res['no_fakers'] = {m: many(m, runs, fakers=0) for m in NAMES}
    res['fakers'] = {m: many(m, runs) for m in NAMES}
    res['fakers_k'] = {m: {k: many(m, runs // 4, fakers=k)['fake_share'] for k in (1, 2, 5, 20)} for m in NAMES}
    # deterrence line: bond (x payout) needed at each catch rate
    res['bond_needed'] = {str(q): dict(payout_held=bond_needed(q, .03), payout_not_held=bond_needed(q, .03, False))
                          for q in (.05, .1, .2, .3, .5, .8)}
    res['bond_with_bought_scorers'] = {f'{b}': {n: dict(catch=.3 * panel(n, b), bond=bond_needed(.3 * panel(n, b), .03))
                                                  for n in (1, 5, 11, 21)} for b in (0., .1, .3, .45, .6)}
    res['audit_grid'] = {f'{q}': {f'{b}': many('audit', runs // 4, q=q, beta=b)['fake_share'] for b in (0., 1., 2., 4., 8., 16.)}
                         for q in (.05, .1, .2, .3, .5, .8)}
    sw = {}
    for name, kw in {'FIL at $0.20': dict(price=.2), 'FIL at $2': dict(price=2.), 'gas $0.05': dict(gas=.05), 'gas $10': dict(gas=10.),
                     'real volume x3 a quarter': dict(growth=3.), 'real volume flat': dict(growth=1.), 'fee 5%': dict(fee=.05),
                     'issuance halved': dict(issuance=ISSUANCE_Q / 2)}.items():
        sw[name] = {m: many(m, runs // 4, **kw)['fake_share'] for m in NAMES}
    res['sweep'] = sw
    json.dump(res, open('results.json', 'w'), indent=1)
    f = res['first_quarter']
    print({k: round(v, 3) for k, v in f.items()})
    for m in NAMES:
        a, b = res['no_fakers'][m], res['fakers'][m]
        print(f"{NAMES[m]:50s} fakers get {b['fake_share']:6.1%}  honest {b['honest_share']:6.1%} (no fakers {a['honest_share']:6.1%})"
              f"  net of bond {b['honest_net_share']:6.1%}  paid per real $ {b['honest_paid_per_real']:.2f}  burned {b['burned']:6.1%}  profit ${b['fake_profit_usd']:,.0f}  fake$/real$ {b['fake_volume_per_real']:.1f}  gates {b['gates']:.1f} ({a['gates']:.1f})")
    print('k', res['fakers_k']); print('bond', res['bond_needed'])
    for b, v in res['bond_with_bought_scorers'].items(): print('bought', b, {n: round(x['bond'], 1) for n, x in v.items()})
    for q, v in res['audit_grid'].items(): print('q', q, {k: round(x, 3) for k, x in v.items()})
    for k, v in sw.items(): print(k, {m: round(x, 3) for m, x in v.items()})


if __name__ == '__main__': main()
