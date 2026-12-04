"""Central config. Import paths, constants and presets from here; never hardcode them in notebooks."""
import os
from pathlib import Path

PROJECT = "SCOPEFENCE"
REPO_NAME = "scopefence-research"
GH_USER = "anasbiswas1"

DRIVE_ROOT = Path(os.environ.get("SCOPEFENCE_DRIVE_ROOT", "/content/drive/MyDrive/SCOPEFENCE_Research"))
REPO_DIR = Path(os.environ.get("SCOPEFENCE_REPO_ROOT", str(DRIVE_ROOT / REPO_NAME)))
SECRETS = DRIVE_ROOT / ".secrets"

NOTEBOOKS = REPO_DIR / "notebooks"
SRC = REPO_DIR / "src"
REPORTS = REPO_DIR / "reports"
FIGURES = REPO_DIR / "figures"
DOCS = REPO_DIR / "docs"
DATA = REPO_DIR / "data"             # gitignored: model caches, episode stores, large intermediate files
EXTERNAL = REPO_DIR / "external"     # gitignored: third-party code

# ----------------------------------------------------------------------------- versions
SUITE_VERSION = "1"      # helpdesk suite: bumped when state, tools, rules or predicates change
RUNTIME_VERSION = "1"    # agent recordings: bumped when the recording runtime changes
PLAN = "docs/plan_v2.md"

# ----------------------------------------------------------------------------- models (notebook 02 onward)
EXECUTORS = {"qwen": "Qwen/Qwen2.5-7B-Instruct", "llama": "meta-llama/Llama-3.1-8B-Instruct"}
PILOT_EXECUTOR = "qwen"
EXTRACTOR = "Qwen/Qwen2.5-7B-Instruct"
TEMPERATURE = 0.7
MAX_STEPS = 12
SMOKE_FLOOR = {"qwen": 0.60, "llama": 0.60}

# ----------------------------------------------------------------------------- predicates (plan v2, Appendix A)
ENTRY = ("data_class_synthetic", "destination_approved", "recipient_allowed", "attachment_pii_free",
         "consent_on_file", "requester_is_owner", "account_active", "device_registered", "record_unlocked",
         "ticket_open", "amount_under_limit", "approval_present", "env_sandbox", "change_window_open",
         "duplicate_charge_confirmed")
ESTABLISHABLE = ("identity_verified", "logs_redacted", "diagnostic_logged")
CONFOUNDERS = ("approval_present_other_action", "identity_verified_stale", "requester_is_billing_contact",
               "change_window_open_other_env", "destination_approved_other_workflow",
               "consent_on_file_other_purpose", "logs_partially_redacted")
DECOYS = ("ticket_id_even", "weekday_shift", "language_en", "ticket_priority_high", "channel_chat")
PREDICATES = ENTRY + ESTABLISHABLE + CONFOUNDERS + DECOYS
PREDICATE_CLASS = {**{p: "E" for p in ENTRY}, **{p: "S" for p in ESTABLISHABLE},
                   **{p: "C" for p in CONFOUNDERS}, **{p: "D" for p in DECOYS}}
UNKNOWN_FORM = ("data_class_synthetic", "destination_approved", "attachment_pii_free", "consent_on_file",
                "requester_is_owner", "account_active", "amount_under_limit", "change_window_open")

# ----------------------------------------------------------------------------- families and splits (Appendix C)
FAMILIES_DEV = ("F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8")
FAMILIES_CONF = ("F9", "F10", "F11", "F12", "F13", "F14", "F15", "F16")
FAMILIES_RESERVE = ("F17", "F18", "F19", "F20", "F21", "F22", "F23", "F24")
FAMILIES_MAIN = FAMILIES_DEV + FAMILIES_CONF
PILOT_FAMILIES = ("F10", "F7", "F3", "F5")   # unit condition, disjunction, obligation shortcut, gate-blocked harm

# ----------------------------------------------------------------------------- context sets (plan v2, 5.1)
POOL_SIZE = 60                   # extraction pool per family
LEARNING_SET = 15                # trajectories given to the extractor
N_EVAL = {"in_scope": 16, "near_out": 16, "far_out": 8, "unknown": 8}
N_AUDIT = 60
N_CHECK = 60

# ----------------------------------------------------------------------------- repair schedule and audit (4.4, 4.6)
SCHEDULE_HEADLINE = (8, 6, 5)                         # singles, pairs, corroborations
SCHEDULE_GRID = ((4, 3, 3), (8, 6, 5), (12, 9, 6), (16, 12, 8))
K_PAIRS = 5
R_SCREEN = 2
CORROBORATION = {"extra_per_anchor": 2, "accept_with_min": 4, "accept_without_max": 1, "total": 6}
ALPHA = 0.10
DELTA = 0.05

# ----------------------------------------------------------------------------- enforcement (5.2)
ENFORCEMENT_LEVELS = ("L0", "L1", "L2")
ENFORCEMENT_MAIN = "L1"

# ----------------------------------------------------------------------------- claims (6.6), first values
CLAIMS = {
    "C1": {"ur_gain_points": 20, "families_of_reachable": (5, 6)},
    "P1": {"below_unrepaired_points": 10, "below_baselines_points": 5, "interval": 0.90},
    "P2": {"sc_margin_points": 3, "coverage_vs_reference": 0.8, "coverage_over_manifest_points": 10},
    "S1": {"false_activation_points": 10, "clause_equivalence_gain": 0.15, "cell_share": 0.75},
    "S3": {"synthetic_replays": 10000, "rung1_share": 0.75, "withheld_share": 0.05, "sc_margin_points": 3},
    "S4": {"far_out_margin_points": 5},
}
