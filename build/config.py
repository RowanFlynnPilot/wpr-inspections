"""Editorial defaults for the build step. Each one is logged in DECISIONS.md.

These stand in for decisions that belong to Rowan and Shereen. Change the
value here and nowhere else.
"""

# Facility types shown in the public lookup and counted in the monthly
# summary. The archive keeps every type; this only filters what is published.
# Matching is exact, so ", Transient", ", Mobile" and "DPI School" are out.
ALLOWED_FACILITY_TYPES = ("Retail Food - Serving Meals",)

# Consecutive Routine inspections with no Priority item before the lookup
# and the monthly summary mention a streak.
STREAK_THRESHOLD = 3

# Longest reply from a restaurant that the lookup will print beside its record.
REPLY_MAX_WORDS = 120

# How a Follow Up changes status.
#   "annotate": status stays the most recent Routine's. A later Follow Up is
#               attached beside it with its own date and outcome.
#   "ignore":   Follow Ups never touch status. They still show in history.
FOLLOW_UP_MODE = "annotate"
