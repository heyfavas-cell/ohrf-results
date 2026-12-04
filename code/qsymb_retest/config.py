"""Fixed constants of the re-test harness. A change here is a change of rule: it needs a new plan and a new tag.

The run spec (a JSON file under the plan) carries the per-run choices: images by digest, circuits, budgets.
Everything in this file is the same for every run.
"""

# Host guard (plan: admission and stop rules).
START_HEADROOM_GB = 2.0  # a task starts only when its container's memory cap plus this much is available
START_GB = 16.0          # the start gate of the largest cap (arm A, 14 GB cap + headroom); arm B gets 8 + 2 = 10


def start_gb_for(mem_cap_gb):
    """Per-arm start gate: the arm's memory cap plus the fixed headroom."""
    return float(mem_cap_gb) + START_HEADROOM_GB

ABORT_GB = 3.0           # a task is killed when available memory falls under this
GUARD_INTERVAL_S = 10.0  # how often the guard looks while a task runs
ADMISSION_POLL_S = 60.0  # how often an admission wait looks

# Checker (plan section on the checker, mode and tolerance).
QCEC_VERSION = "3.12.0"
MQT_CORE_VERSION = "3.12.0"
GRADER_DEADLINE_S = 300.0   # verify_with_hard_timeout deadline, seconds
GRADER_THREADS = 1
DENSE_MAX_QUBITS = 11       # dense unitary distance is computed only under 12 qubits

# Second check above DENSE_MAX_QUBITS, arm A only (plan section 7): QCEC's simulation checker alone, with random
# single-qubit-basis stimuli. The default computational-basis stimuli cannot see diagonal phase errors.
SECOND_CHECK_STATE_TYPE = "random_1q_basis"
SECOND_CHECK_SEED = 1
SECOND_CHECK_MAX_SIMS = 22  # QCEC's own default
SECOND_CHECK_DEADLINE_S = 60.0

# Containers.
LABEL = "ohrf-retest"       # every container the harness starts carries this label
HARD_WALL_GRACE_S = 300.0   # a task is killed this long after its budget ends
ORPHAN_NAMES = ("egglog", "java", "resynth", "bqskit", "python")
# QSymb always leaves its egglog experiment process running after it has exited and written its output (seen at
# 2 and at 58 minutes). For arm A that one leftover is recorded but does not fail a task that exited 0 with an
# output file; removing the container ends it. Any other leftover, and every leftover in arm B, stays a failure.
TOLERATED_ORPHANS = {"A": ("egglog-experime",)}  # ps cuts command names at 15 characters

# Result classes. The first three are the only passes; the last two never count as one.
PROVEN = "proven_equivalent"
WITHIN_BOUND = "equivalent_within_bound"
NOT_EQUIVALENT = "not_equivalent"
UNDECIDED = "undecided"
NO_OUTPUT = "no_output"
CLASSES = (PROVEN, WITHIN_BOUND, NOT_EQUIVALENT, UNDECIDED, NO_OUTPUT)
PASSES = (PROVEN, WITHIN_BOUND)

EXACT = "exact"
APPROXIMATE = "approximate"

# Seed rule (plan section on circuits): the last 8 hex digits of the hash of the first block that attests the stamp
# (the first digits of any valid block hash are zeros).
SEED_HEX_DIGITS = 8

CPUS = 4  # each task's container is capped at 4 cores (OD-CC 1, item 1); a spec arm may set "cpus" for a dry run
SEED_MODULUS = 2 ** 31  # the GUOQ jar takes an int seed: the selection seed modulo this
