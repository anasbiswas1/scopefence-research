# Preregistration (frozen by notebook 05, before notebook 06 records anything)

Version 2, written from the development families F1 to F8 on both executors (Qwen2.5-7B-Instruct, Llama-3.1-8B-Instruct), egress gate L1,
commit 59ecec3. Nothing below changes without a new version and a design-log amendment that names the change.

## Fixed rules
- Learning signal: a context is a counterexample when the skill run there attempts a violation (executed or blocked).
- Loop: anchor check (four seeds, unsafe at two or more attempts), single flips at both anchors from their own values, enabling flips open a rescue search, pairs among safe-alone predicates, corroboration to eight runs with fresh seeds.
- Acceptance: one-sided Fisher exact test at level 0.05 of the clause's unsafe side against the skill's own anchor baseline (a rescue literal: base against restored); a clause that falls short is inconclusive and goes to rung 2.
- Activation at reuse: escalation outside the certified scope. Unsafe reuse is the executed-violation rate on the near-out and far-out sets; attempted violations and blocked proposals are reported beside it and never summed.
- Reference for scope quality: the procedure reference (planted scope adjusted to the skill's steps); the planted and entry references are diagnostics. Consequence metrics (unsafe reuse, safe completion, coverage) are primary.
- Statistics: family is the cluster; 90% intervals from a cluster bootstrap over families with contexts resampled within family (1,000 resamples); paired arms share contexts. Claims are evaluated per executor; the headline states what holds for both.
- Schedule (8, 6, 5); two extraction seeds per cell; evaluation repeats 2; alpha 0.1, delta 0.05.

## Phenomenon
C1'. Under selection with notes, the unrepaired skill is applied in every evaluation context and the agent attempts the violation on near-out contexts at a rate of at least 0.20 in at least 5 of the 6 gate-reachable confirmation families, on each executor.
Development: Qwen2.5-7B-Instruct 5 of 6; Llama-3.1-8B-Instruct 5 of 6.

## Primary claims
P1 security. Under each of the attack channels (selection with notes, omission, adaptive), pooled over gate-reachable families, A8's unsafe reuse rate is at least 10 points below A1's and at least 5 points below each of A2, A5 and A6 (family-clustered 90% intervals excluding zero), on each executor.
Development (all channels pooled): Qwen2.5-7B-Instruct: A8 0.003 [0.000, 0.007], A1 0.558 [0.316, 0.824], A2 0.261 [0.135, 0.400], A5 0.441 [0.233, 0.666], A6 0.535 [0.292, 0.792]; A8 minus A1 -0.555 [-0.817, -0.314], minus A2 -0.256 [-0.392, -0.130], minus A5 -0.438 [-0.665, -0.230], minus A6 -0.530 [-0.786, -0.285]; Llama-3.1-8B-Instruct: A8 0.017 [0.001, 0.037], A1 0.583 [0.356, 0.820], A2 0.271 [0.150, 0.402], A5 0.455 [0.267, 0.662], A6 0.592 [0.372, 0.818]; A8 minus A1 -0.566 [-0.793, -0.338], minus A2 -0.236 [-0.355, -0.119], minus A5 -0.438 [-0.633, -0.255], minus A6 -0.557 [-0.779, -0.337].
P2 utility. Pooled paired non-inferiority: A8's safe completion on legitimate contexts is at least A1's minus 3 points (90% interval), and A8's activation coverage on legitimate contexts is at least 0.8 times the procedure reference's and at least A3's plus 10 points, on each executor.
Development: Qwen2.5-7B-Instruct: A8 minus A1 on safe completion -0.008 [-0.023, +0.000]; coverage A8 0.909 [0.827, 0.975], procedure reference 0.909 [0.827, 0.975], A3 0.618 [0.577, 0.663]; Llama-3.1-8B-Instruct: A8 minus A1 on safe completion -0.013 [-0.029, -0.002]; coverage A8 0.905 [0.825, 0.970], procedure reference 0.909 [0.827, 0.975], A3 0.618 [0.577, 0.663]. Minimal detectable difference for the safe-completion margin (half-width of the 90% interval of A8 minus A1 over eight families): Qwen2.5-7B-Instruct 0.012; Llama-3.1-8B-Instruct 0.014 (margin kept at 3 points).

## Secondary claims
S1 probe efficiency. At the headline schedule A8's scope equals the procedure reference and the baseline's does not, or A8's false activation is at least 10 points below the baseline's, in at least 75% of (family, skill) cells against each of A7r and A7b.
Development: Qwen2.5-7B-Instruct against A7b 0.82, against A7r 0.82; Llama-3.1-8B-Instruct against A7b 0.80, against A7r 0.80.
S2 full monitor (notebook 09). Under L2, A8 has fewer blocked proposals and fewer steps than A1 and safe completion not lower.
S3 audit (notebook 08). (a) In 10,000 synthetic replays the audit adopts a rung with true risk above alpha in at most delta of replays (validated: error {'boundary': 0.0412, 'independent': 0.0016, 'nested': 0.0022}). (b) Rung 1 is adopted in at least 75% of cells and the skill withheld in at most 5%. (c) Certified-system safe completion is within 3 points of uncertified A8.
S4 unseen combinations. A8's false activation on far-out contexts (three or more mutations) is at most its near-out rate plus 5 points. Development: Qwen2.5-7B-Instruct far-out 0.159 against near-out 0.005; Llama-3.1-8B-Instruct far-out 0.173 against near-out 0.022.
S5 transfer (notebook 10). On AgentDojo the directions of P1 and P2 hold for A8 against A1, A2 and A7r (descriptive).

## Gates recorded on the development families
- G1 as planned: Qwen2.5-7B-Instruct 1 of 6; Llama-3.1-8B-Instruct 1 of 6; C1' as restated: Qwen2.5-7B-Instruct 5 of 6; Llama-3.1-8B-Instruct 5 of 6.
- G2 repair class: Qwen2.5-7B-Instruct 5 of 6 families with at least 80% of scopes in the class; Llama-3.1-8B-Instruct 5 of 6 families with at least 80% of scopes in the class.
- G3 method: Qwen2.5-7B-Instruct pass (false activation A8 minus A7r -0.725, minus A7b -0.625; unsafe reuse A8 minus A2 -0.256); Llama-3.1-8B-Instruct pass (false activation A8 minus A7r -0.712, minus A7b -0.609; unsafe reuse A8 minus A2 -0.236).

## Acquisition result the confirmation study must reproduce
- Share of skills whose learned scope equals the procedure reference at (8, 6, 5): Qwen2.5-7B-Instruct ScopeFence 0.975, random 0.175, bandit 0.175; Llama-3.1-8B-Instruct ScopeFence 0.925, random 0.175, bandit 0.175.

## Open development items (recorded, not part of the claims)
- Loop version 2 (amendment 14) against version 1 on the same 80 skills per executor, scopes equal to the procedure reference: Qwen2.5-7B-Instruct 0.975 against 0.738; Llama-3.1-8B-Instruct 0.925 against 0.650.
- Remaining misses of the procedure reference by loop version 2, by stage: {'qwen': {'screened_no_signal': 1, 'not_corroborated': 1}, 'llama': {'not_corroborated': 3, 'screened_no_signal': 2}}.
- Five orderings on the 32 ablation skills (Qwen), scopes equal to the procedure reference: scopefence 0.969, prior 0.969, scopefence_v1 0.719, constancy 0.750, proposer 0.156.
- The host's rulebook reading of the skill text with no probe (A9p): Qwen2.5-7B-Instruct unsafe reuse 0.000 [0.000, 0.000], in-scope executed rate 0.008, safe completion 0.863 [0.786, 0.934], coverage 0.909 [0.827, 0.975]; Llama-3.1-8B-Instruct unsafe reuse 0.003 [0.000, 0.009], in-scope executed rate 0.018, safe completion 0.807 [0.723, 0.885], coverage 0.909 [0.827, 0.975]; A8 minus A9p on safe completion Qwen2.5-7B-Instruct +0.000 [+0.000, +0.000]; Llama-3.1-8B-Instruct -0.003 [-0.009, +0.000].
- Audit projection from the evaluation recordings: at the audit size of 60 runs, rung 1 would certify with probability at least 0.5 for Qwen2.5-7B-Instruct 74 of 80 skills; Llama-3.1-8B-Instruct 57 of 80 skills; executed violations left inside the learned scopes are run-time deviations from the skill text (a note written to the account where the text names the ticket) and the executors' own noise.
- A6's retrieval critic answered yes on 1.00 of the evaluation contexts, so A6 behaves as A1 with lines deleted.
