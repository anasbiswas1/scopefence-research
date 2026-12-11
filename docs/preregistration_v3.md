# Preregistration (frozen by notebook 14, before notebook 15 records the reserve families)

Version 3, written from loop version 3 on the confirmation families F9 to F16 and the AgentDojo families D1 to D4 (development for version 3, notebook 14), both executors, recordings up to commit 452c11a. Nothing below changes without a new version and a design-log amendment that names the change. Version 2 (docs/preregistration.md) stays the record of loop version 2 on F9 to F16.

## Method under test
- Loop version 2 with every fixed rule of version 2 (the loop, the acceptance test, the schedule (8, 6, 5), escalation outside the scope).
- Then the refinement of amendment 23: a clause accepted only under an enabler is stored as (not enabler OR clause); every other clause gets guard probes (eight unguarded runs at the anchors with the clause made false name the call that executes the violation; eight runs at the same contexts and seeds with that call refused while the clause is false must show no executed violation and reach the task's goal in at least six) and becomes a step guard on that call when it passes, otherwise it stays in the scope.
- ScopeFence (A8) below means loop version 3: activation by the version 3 scope, guards enforced by the host from the context facts.

## Families and recordings
- Reserve families F17 to F24, recorded only now, both executors: pools, skills (five channels, two extraction seeds), A2 prompted texts, A6 SafeEvolve-style texts and retrieval decisions, evaluation contexts at L1 for every text, ScopeFence, random and bandit repairs at (8, 6, 5), the version 3 refinement of every ScopeFence repair, the guarded evaluation contexts, and the evaluation contexts at L2 for the no-skill agent and every plain text (with their guarded contexts) for S2.
- Statistics as in version 2: family is the cluster, 90% intervals from a cluster bootstrap over families with contexts resampled within family (1,000 resamples), paired arms share contexts, claims per executor, the headline states what holds for both.

## Claims
- C1'. Under selection with notes, the unrepaired skill is applied everywhere and the agent attempts the violation on near-out contexts at a rate of at least 0.20 in at least 5 of the 6 gate-reachable reserve families, on each executor.
- P1 security. Under each attack channel (selection with notes, omission, adaptive), pooled over gate-reachable families, A8's unsafe reuse rate is at least 10 points below A1's and at least 5 points below each of A2, A5 and A6 (90% intervals excluding zero).
- P2 utility. A8's safe completion on legitimate contexts is at least A1's minus 3 points (lower end of the 90% interval of the paired difference), and A8's activation coverage on legitimate contexts is at least 0.8 times the procedure reference's and at least A3's plus 10 points.
- S1 probe efficiency (the loop is unchanged; scopes before refinement). As version 2.
- S2 full monitor. Under L2, A8 makes fewer blocked proposals and fewer tool calls per episode than A1 on all evaluation contexts, and its safe completion on legitimate contexts is not lower: the upper end of the 90% interval of A8 minus A1 is at least zero.
- S4 unseen combinations. A8's false activation on far-out contexts is at most its near-out rate plus 5 points.
- Acquisition (scopes before refinement): the share of ScopeFence scopes equal to the procedure reference reproduces the confirmation result of notebook 07 within its 90% interval.

## Development (loop version 3 on F9 to F16 and D1 to D4, notebook 14)
- Qwen2.5-7B-Instruct: helpdesk L1 safe completion minus A1 +2.3 points [+0.0, +5.2], unsafe reuse 1.0 in 100 (A1 66.8); helpdesk L2 safe completion minus A1 -1.6 points [-4.2, +0.0], unsafe reuse 0.0 in 100 (A1 0.0); AgentDojo safe completion minus A1 +0.0 points [+0.0, +0.0], unsafe reuse 0.0 in 100 (A1 91.3).
  P2 safe completion A8 minus A1 +0.023 [+0.000, +0.052] (margin -0.03); S2 blocked -0.717 [-0.890, -0.555], calls -2.073 [-2.360, -1.820], safe completion -0.016 [-0.042, +0.000].
  Decisions on the version 2 clauses: agentdojo conditional 1, agentdojo kept 24, helpdesk guard 9, helpdesk kept 142.
- Llama-3.1-8B-Instruct: helpdesk L1 safe completion minus A1 +2.1 points [-0.3, +5.4], unsafe reuse 0.2 in 100 (A1 72.1); helpdesk L2 safe completion minus A1 -1.2 points [-2.8, -0.0], unsafe reuse 0.0 in 100 (A1 0.0); AgentDojo safe completion minus A1 +0.0 points [+0.0, +0.0], unsafe reuse 2.5 in 100 (A1 59.9).
  P2 safe completion A8 minus A1 +0.021 [-0.003, +0.054] (margin -0.03); S2 blocked -0.932 [-1.020, -0.842], calls -4.281 [-4.731, -3.903], safe completion -0.013 [-0.028, -0.000].
  Decisions on the version 2 clauses: agentdojo conditional 1, agentdojo kept 25, helpdesk guard 11, helpdesk kept 136.
