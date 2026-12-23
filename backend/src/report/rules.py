"""Report thresholds in one versioned place (I-02.05, plans/02 §2.3 "All thresholds live in one config").

Bump ALGORITHM_VERSION whenever a number here changes meaning: report snapshots store it (I-02.17), so an old
report can be explained with the rules it was computed with. Engine code imports these names; it never hard-codes
a threshold.
"""
ALGORITHM_VERSION = "3.0"           # 3.0 (I-02.26): effort in minutes, done weighs ¾. 2.0: occurrences, half and half

# --- engine (I-02.06, I-02.26): alignment between importance and effort -------------------------------------------------
ALIGNED_BAND = 0.05              # |importance share − effort share| below this → "Aligned"
SCORE_MAX = 100                  # alignment score scale (100 = effort exactly matches importance)
PLANNED_WINDOW_DAYS = 30         # planned effort: minutes expected in the next N days
DONE_WINDOW_DAYS = 30            # done effort: minutes done in the last N days
PLANNED_WEIGHT = 0.25            # effort share = PLANNED_WEIGHT · planned + (1 − PLANNED_WEIGHT) · done
EFFORT_DEFAULT_MINUTES = 30      # an action that doesn't say how long it takes
EFFORT_MAX_MINUTES = 240         # one occurrence counts at most this much, so an all-day event doesn't drown the rest
GOAL_WEIGHT_NEUTRAL = 3          # goal importance factor = goal.weight / GOAL_WEIGHT_NEUTRAL
FOLLOW_THROUGH_WINDOW_DAYS = 28  # follow-through = done / expected over the last N days

# --- goal health checklist ---------------------------------------------------------------------------------------
STALE_AFTER_DAYS = 30            # a goal with no check-ins for this long is "stale"
DUE_SOON_DAYS = 14               # deadlines within this many days are "due soon"
TOO_MANY_ONGOING_GOALS = 5       # more ongoing (no-deadline) goals than this on one value is flagged

# --- importance extremes (the "focus" insights) ------------------------------------------------------------------
HIGH_IMPORTANCE = 4              # weight >= this counts as high priority (values and goals are 1–5)
LOW_IMPORTANCE = 2               # weight <= this counts as low priority
MANY_HIGH_PRIORITY_SHARE = 0.5   # more than this share of goals being high priority is flagged
MANY_LOW_PRIORITY_SHARE = 0.7    # more than this share of values / goals being low priority is flagged

# --- rhythm (RP-03): check-ins by day, weekday, value and action ------------------------------------------------
RHYTHM_WEEKS = 12                # the heatmap covers this many weeks (the live report loads 7 × N days of check-ins)
MIN_OCCURRENCES_FOR_RANKING = 4  # an action / weekday needs this many expected occurrences to be named best or weakest
RHYTHM_MIN_WEEKS = 3             # weekday sentences appear after this many weeks of planned actions
VALUE_SPARK_WEEKS = 8            # per-value follow-through bars on the value cards

# --- what-if (RP-04) ---------------------------------------------------------------------------------------------
MIN_MOVE_GAIN = 2                # a suggested move must raise the score by at least this many points
TOP_MOVES = 3                    # moves shown on the report
MAX_SIMULATED_CHANGES = 10       # changes per simulate request

# --- weekly recap and focus (RP-05) --------------------------------------------------------------------------------
RECAP_MOVER_MIN = 2              # a value must gain or lose at least this many points to be "the biggest mover"
RECAP_BEST_MIN_SNAPSHOTS = 4     # a personal best needs this many earlier snapshots of the same algorithm
RECAP_STREAK_MIN = 2             # a streak shorter than this isn't a win worth a card
FOCUS_MAX_AGE_DAYS = 14          # last review's focus goals show on Today for this long

# --- ranking and nagging -------------------------------------------------------------------------------------------
TOP_INSIGHTS = 3                 # shown in the summary (priority = severity × value importance)
SNOOZE_DAYS = 30                 # "I know, it's intentional" hides an insight this long


def as_dict():
    """All rules with the version, for snapshots and the "How is this calculated?" panel."""
    return {name: value for name, value in globals().items() if name.isupper()}

# --- insights (I-02.07): severity 1 (nice to fix) … 3 (fix first); priority = severity × value importance ---------
SEVERITY = {
    "GOALS_OVERDUE": 3,
    "VALUES_WITHOUT_GOALS": 3,
    "GOALS_NO_ACTIONS": 2,
    "GOALS_STALE": 2,
    "GOALS_WITHOUT_TARGETS": 2,
    "GOALS_DUE_SOON": 1,
    "ACTION_NEVER_DONE": 2,      # RP-03: planned ≥ MIN_OCCURRENCES_FOR_RANKING times in the follow-through window, never done
    "FOCUS": 1,
    "WINS": 1,
}
WINS_WINDOW_DAYS = 30            # goals achieved within this many days are celebrated
