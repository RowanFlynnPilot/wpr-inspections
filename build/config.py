"""Editorial defaults for the build step. Each one is logged in DECISIONS.md.

These stand in for decisions that belong to Rowan and Shereen. Change the
value here and nowhere else.
"""

# Facility types shown in the public lookup and counted in the monthly
# summary. The archive keeps every type; this only filters what is published.
# Matching is exact, so ", Transient", ", Mobile" and "DPI School" are out.
ALLOWED_FACILITY_TYPES = ("Retail Food - Serving Meals",)

# Consecutive Routine inspections with no Priority item before the lookup
# and the monthly summary mention a streak. Shereen approved three, 2026-12-23.
STREAK_THRESHOLD = 3

# False while the archive holds only part of the county's list (the backfill
# hold, hand-saved months). The lookup then says how many restaurants it has
# so far and that a missing one has simply not been added. Set True once a
# full pass of the county's list is archived.
LOOKUP_COMPLETE = False

# A month with fewer in-scope inspections than this is shown as a count
# ("2 of 5 inspections"), not a percentage, in the lookup, the story graphics
# and the story notes. The invented demo data is published with 0 so the demo
# can show the ordinary display from its handful of inspections. Shereen
# approved 10 on 2026-12-23.
SMALL_MONTH = 10

# Days since a record was last added before the lookup says so near the top.
# The import is monthly, so 45 days means a month was missed. The invented
# demo data is published with 0 (never), since its dates are fixed. Shereen
# approved 45 on 2026-12-23.
STALE_AFTER_DAYS = 45

# Longest reply from a restaurant that the lookup will print beside its record.
REPLY_MAX_WORDS = 200

# How a Follow Up changes status.
#   "annotate": status stays the most recent Routine's. A later Follow Up is
#               attached beside it with its own date and outcome.
#   "ignore":   Follow Ups never touch status. They still show in history.
FOLLOW_UP_MODE = "annotate"
