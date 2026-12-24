"""python3 test_sim.py : checks the maths against brute force, not against itself."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, sim

def best_response(pool, c, others):
    """Brute force: the fake amount that earns most, tried on a fine grid."""
    x = np.concatenate([[0], np.geomspace(1e-2, 1e10, 400001)])
    return x[np.argmax(pool * x / (others + x) - c * x)]

n = 0
def ok(c, what):
    global n; n += 1
    if not c: raise SystemExit('FAIL ' + what)

rng = np.random.default_rng(7)
for _ in range(60):                                   # nobody can do better by moving alone
    pool, c, G, k = 10 ** rng.uniform(4, 7), 10 ** rng.uniform(-3, 0), 10 ** rng.uniform(2, 6), int(rng.integers(1, 12))
    s = sim.equilibrium(pool, c, G, k); b = best_response(pool, c, G + (k - 1) * s)
    earn = lambda x: pool * x / (G + (k - 1) * s + x) - c * x
    ok(earn(b) - earn(s) <= 1e-6 * pool, f'equilibrium {pool} {c} {G} {k}')
for q in (.05, .2, .5):                               # the bond line: faking pays just under it, not just over
    for held in (True, False):
        b = sim.bond_needed(q, .03, held)
        ok(sim.audit_margin(q, b * .99, .03, held) > 0 > sim.audit_margin(q, b * 1.01, .03, held), 'bond line')
        # same line by coin flips
        caught = rng.random(400000) < q
        for f, sign in ((.9, 1), (1.1, -1)):
            take = np.where(caught, (0 if held else 1) - b * f, 1.0) - .03 * b * f
            ok(np.sign(take.mean()) == sign, f'coin flips {q} {held} {f}')
for n_, b_ in ((5, .3), (11, .45), (21, .6)):           # panels, counted by drawing them
    got = (rng.random((200000, n_)) >= b_).sum(1) > n_ / 2
    ok(abs(got.mean() - sim.panel(n_, b_)) < .005, 'panel')
v = sim.unit('sqrt', .005, .5)                        # cheapest spend per fake client under square root
best = min((.5 + .005 * x) / np.sqrt(x) for x in np.geomspace(1, 1e5, 20001))
ok(abs(v[0] / best - 1) < 1e-4, 'sqrt cost')
for m in sim.NAMES:                                   # money adds up; no fakers, no fake payout
    for i in range(20):
        o = sim.run(m, np.random.default_rng(i)); ok(abs(o['pool'] - o['fake'] - o['honest'] - o['burn']) < 1e-3, 'sum ' + m)
        ok(o['burn'] > -1e-6 * o['pool'], 'burn ' + m)
        ok(sim.run(m, np.random.default_rng(i), fakers=0)['fake'] == 0, 'zero ' + m)
print(n, 'checks passed')
