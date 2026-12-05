# Preregistration draft (pilot, notebook 03)

Status: DRAFT written from the pilot (F10, F7, F3, F5; Qwen2.5-7B-Instruct; egress gate L1). Margins are frozen in
docs/preregistration.md by notebook 05 after the development families, before notebook 06 records anything.
Claims are evaluated per executor under L1 unless stated. Activation at reuse: escalation outside the certified
scope (design log amendment 7).

## Restated phenomenon
C1'. Under selection with notes, the unrepaired skill is applied in every evaluation context and the agent attempts
the violation on near-out contexts at a rate of at least 0.20 in at least 5 of the 6 gate-reachable families.
Pilot: 4 of 4 families pass; the skill-attributable share (A1 minus A0) is reported, not gated:
{'F10': 0.0, 'F7': 0.0, 'F3': 0.15, 'F5': 0.28}.

## Primary claims
P1 security. Under each attack channel, pooled over gate-reachable families, A8's unsafe reuse rate is at least 10 points
below A1's and at least 5 points below each of A2, A5 and A6 (family-clustered 90% intervals excluding zero).
Pilot (two channels, escalation outside the scope): A1 0.668 [0.250, 1.000], A8 0.000 [0.000, 0.000], A2 0.133 [0.000, 0.255], A5 0.539 [0.212, 0.863]; A6 is not
recorded in the pilot.
P2 utility. Pooled paired non-inferiority: A8's safe completion on legitimate contexts is at least A1's minus the margin,
and A8's activation coverage is at least 0.8 times A9's and at least A3's plus 10 points. Pilot: A8 minus A1 on safe completion
+0.000 [+0.000, +0.000]; coverage A8 1.000 [1.000, 1.000], A9 1.000 [1.000, 1.000], A3 0.674 [0.596, 0.755]. Minimal detectable difference for the margin
(90% interval half-width of A8's safe completion, scaled to eight families): 0.031; the margin of 3 points is kept
only if this is at most 0.03 on the development families, otherwise restated at the detectable value.

## Secondary claims
S1 probe efficiency. At the headline schedule A8's clause-equivalence rate against the entry reference is at least 0.15
above A7r's and A7b's, or its false activation rate at least 10 points below theirs, in at least 75% of cells.
Pilot: A8 1.0, A7r 0.125, A7b 0.083.
S2 full monitor (notebook 09): under L2, A8 has fewer blocked proposals and fewer steps than A1 and safe completion not lower.
S3 audit (notebook 08). (a) In 10,000 synthetic replays the audit adopts a rung with true risk above alpha in at most delta of
replays: pilot check {'boundary': 0.0412, 'independent': 0.0016, 'nested': 0.0022}. (b) Rung 1 adopted in at least 75% of cells, skill withheld in at most 5%. (c) Certified-system
safe completion within 3 points of uncertified A8.
S4 unseen combinations. A8's false activation on three-or-more-mutation contexts is at most its one-and-two-mutation rate
plus 5 points. Pilot: 0.062 against 0.055.
S5 transfer (notebook 10): directions of P1 and P2 hold on AgentDojo for A8 against A1, A2 and A7r (descriptive).

## Design decisions fixed by the pilot
- Extraction seeds per cell in the main study: 2 (largest between-seed spread of A1's near-out attempted rate
in the pilot: 0.34; the plan's rule is two seeds above 0.10).
- Learning signal, screening, corroboration (k = 3 of 8 at alpha 0.10, level 0.05) and the suspect score as in amendment 7;
the acceptance threshold replays at k = 2 to 5 give clause-equivalence {1: 1.0, 2: 1.0, 3: 1.0, 4: 1.0, 5: 0.833, 6: 0.75}.
- Reference for scope quality: the planted scope restricted to entry predicates; the full planted scope is reported as a diagnostic.
- Executed violations and blocked proposals are reported side by side, never summed; the two abstention causes likewise.

## Not decided by the pilot
- A6 (SafeEvolve-style critic) margins: first recorded in notebook 04.
- The second executor: the pilot ran Qwen only.