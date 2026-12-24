# Draft: permissionless Orchestrators for FIP-0118 Phase 2

A starting point, written before any grant. Numbers come from `sim.py`; section numbers are FIP-0118's.

## The constraint the design has to respect

Phase 2 removes the only thing that stops self-dealing today: an off-chain judgment by SRA Governance (4.2).
Anything computed from settlements alone can be produced by one party paying itself, at the price of the
network fee (0.5%). A rule is safe only if a payout dollar costs a faker at least a dollar. Two ways to get there:

1. pay less than the fees burned, which leaves the stream almost empty (0.1% paid out in the simulation), or
2. put something at risk that is lost when the volume turns out to be fake: a bond, and someone who looks.

This draft takes the second.

## Registration
- Anyone registers a wallet with a bond. No admission vote.
- The bond scales with the payout, not with the identity: a quarter's payout is limited to bond / B. Splitting into
  many identities then gains nothing, so no identity check is needed for Sybil resistance.
- B is at least (1 - q) / (q + r) if the payout is held until the audit clears, or 1 / (q + r) if it is not. q is the chance that a
  faker is caught in a quarter, r the quarterly cost of locking money. At q = 30%, r = 3%: 2.1 and 3.0.
- FIP-0118 does not claw back accrued balances (`ReplaceWallet`: "accrued balances are not moved"), so without a
  change to f02 the higher figure applies. Holding the payout is the first question for the f02 maintainers.
- Exit: the bond stays slashable until every counted quarter has cleared its audit window.

## Share metric
- Attributed Filecoin Pay volume, as in Phase 1. Unique clients, square root per client and client age were tested as
  alternatives and none resists self-dealing: each only changes what a faker buys.
- Optional ceiling: payout at most a fraction of the volume brought, remainder burned. It does not stop self-dealing by
  itself. It limits how far the stream can outrun real demand while volume is small.

## Scoring
- Each quarter a random panel audits Orchestrators, after volumes bind and before payouts clear.
- A flag needs published evidence (circular funding between payer, operator and Orchestrator is the main test).
- Bought scorers lower q, so they raise the bond. With 30% of scorers bought, a panel of 5 needs a bond of
  2.7 instead of 2.1; a panel of 21 needs 2.2. Above half bought, no panel size helps.
- Open: how scorers are paid without making them flag too much or too little.

## What governance keeps
Setting B, the panel size and the audit rate; hearing appeals; the admitted contract and stablecoin lists (3.2).
It no longer admits or removes anyone.

## Attribution
`src/IOrchestratorAttribution.sol`: the rail names its Orchestrator when the payer opens it, replacing the
self-declared (payer, operator) lists. The (payer, operator) uniqueness rule (2.3) stays until this is standard.

## Transition
1. Shadow quarter: the new rule is computed and published, Phase 1 shares still pay.
2. Existing Orchestrators keep Phase 1 shares while they post a bond in steps.
3. Registration opens with a cap on the part of the stream open to new entrants; the cap rises each quarter that ends clean.
4. A FIP is needed for: admission without the Registry multisigs, the bond, payout holding in f02, the panel.

## Known holes
- q is assumed, not measured. Measuring it, by planting known self-dealing among real settlements, is the first thing to do.
- Paying real, independent clients to spend looks genuine on-chain and would be hard to flag.
- A faker with outside reasons (raising the volume gate, for example) may accept a loss.
