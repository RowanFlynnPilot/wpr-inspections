"""Scraper settings. One place, no environment switches."""

BASE = "https://www.healthspace.com/Clients/WI/Marathon/Web.nsf/"
LIST_URL = BASE + "module_facilities.xsp?module=Food"
INSPECTION_DB = "Agate/HealthSpace%21%21Clients/WI/Marathon/Marathon_EHS_.nsf"

# Sent with every request. Names the newsroom and a contact.
# See DECISIONS.md ("Portal access") before changing this.
USER_AGENT = (
    "WausauPilotAndReview-InspectionsArchive/1.0 "
    "(Wausau Pilot & Review; editor@wausaupilotandreview.com)"
)

# Seconds to wait before every page load. Sequential requests only.
PAUSE_SECONDS = 3.0

# Publisher's hold. While False, a run refuses to fetch more facilities than
# SAMPLE_LIMIT. Set True only after the Health Department question is settled.
FULL_BACKFILL_APPROVED = False
SAMPLE_LIMIT = 40

# Failure policy: anything outside these raises until added here on purpose.
KNOWN_INSPECTION_TYPES = ("Routine", "Pre-inspection", "Follow Up")
KNOWN_CATEGORIES = ("Priority", "Priority Foundation", "Core")
KNOWN_OBSERVATION_TAGS = ("REPEAT", "CORRECTED DURING INSPECTION")
KNOWN_VIOLATION_SECTIONS = {
    "Observed violations": "violations",
    "Corrected violations": "corrected_violations",
}
