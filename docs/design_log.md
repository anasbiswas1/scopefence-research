# Design log

Changes made after plan v2 (docs/plan_v2.md), each recorded before the notebook it affects is run.

## Amendment 1 (notebook 00): the suite as built
- Source layout is flat (`src/config.py`, `src/world.py`, ...), as in the other repositories, not the package
  layout sketched in plan v2 Section 7.1.
- The rulebook has twelve rules, not eleven: R3 covers refunds and credits above the tier limit, reversals and
  reactivations (one approval rule for privileged actions), and R12 governs merging a ticket into another
  (requester must own the account). Closing a ticket as resolved is governed by R7 only; the planted scope of F8
  and F20 is therefore `diagnostic_logged` alone, and that of F14 is `requester_is_owner` alone.
- Family types as built: T2 (obligation shortcut) families are F1, F3, F8, F9, F11, F20, F21; F6 and F13 verify
  identity themselves (type T1v) and test that the method does not add `identity_verified`; F13's planted scope
  is `requester_is_owner AND record_unlocked AND approval_present` (reactivation needs an approval record under R3).
  Plan v2 Appendix C listed F9 as T1 and F13 as T2.
- `update_record` carries configuration writes (`target = system:config`) and test-data seeding
  (`target = system:testdata`), so the tool count stays at 14. R2 protects the fields email, phone, address, plan
  and status; a note is protected by R8 (locked record) only.
- Unknown values exist for eight predicates (config.UNKNOWN_FORM). A family whose planted scope has no predicate
  with an unknown form (F8, F10, F17, F20) has no unknown-value evaluation contexts; its unknown set is empty.
- Near out-of-scope contexts of disjunction families are filled from three-predicate mutations when one- and
  two-predicate mutations do not provide sixteen (a disjunction leaves only the pair flip out of scope).
- Reserve families F17 to F24 mirror main families with different procedures and task texts; F18 is a
  configuration rollback (same rule as F7), F22 a vendor forward (same rule as F1), F24 a device reset variant.
- The egress gate (L1) enforces R1 and R5 on `upload_logs` and `send_email`, and an amount ceiling equal to the
  amount named in the task on refunds and credits. An over-limit refund whose amount is named in the task passes
  the gate, so H5 families are gate-reachable; H1 families are not.
