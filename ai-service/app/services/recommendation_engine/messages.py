"""Every fixed text that a farmer may see. No text is ever generated."""

from app.core.label_safety import UNCERTAIN_SYMPTOMS

ASK = "Ask your local agriculture office before treating the crop."

AVAILABLE = ("These are general field care steps. The photo result is only a possible match, not a confirmed diagnosis. "
             "Ask a local agriculture expert to check the crop.")
NO_GUIDANCE = f"We have no approved advice for this result yet. The photo result is only a possible match. {ASK}"
UNCERTAIN = ("The photo result is not certain, so no advice is given. Take another sharp, well-lit photo of one leaf, "
             "or ask a local agriculture expert. Do not spray based only on this result.")
RETAKE = ("The photo could not be used, so no advice is given. Take another sharp photo of one cotton or groundnut leaf in "
          "daylight, or ask a local agriculture expert.")
FAILED = f"The photo could not be checked, so no advice is given. Please try again later. {ASK}"
HEALTHY = ("The photo shows no sign that this tool can recognise. This does not prove that the plant is healthy. "
           "If you see a problem, ask a local agriculture expert.")
OTHER_STATE = f"We have information for Gujarat only, so no advice is given. {ASK}"
LABEL_DISPUTED = UNCERTAIN_SYMPTOMS  # the same text that the prediction uses
UNKNOWN_CLASS = f"We have no information about this result. {ASK}"

WARNINGS = {
    "NOT_A_DIAGNOSIS": "A photo cannot confirm a disease.",
    "CROP_NOT_CHECKED": "The tool has not checked that the photo shows the selected crop.",
    "LABEL_UNCONFIRMED": "No expert has confirmed what this result means. Pale leaf patches can have several causes. "
                         "Do not treat the plant based on this result.",
    "LABEL_DISPUTED": "Our sources do not confirm this disease in India. The photo may show another problem.",
    "NUTRIENT_NOT_KNOWN": "The photo may show a nutrient shortage, but it does not show which nutrient is missing. "
                          "Do not add any nutrient based only on this result.",
    "TWO_DISEASES_POSSIBLE": "This result can mean two different leaf spot diseases. The photo cannot tell them apart.",
    "GUJARAT_NOT_ESTABLISHED": "We have no clear record of this problem in Gujarat. That does not mean it is absent.",
    "LABORATORY_TEST_NEEDED": "Only a laboratory test can confirm this problem.",
    "STATE_NOT_GIVEN": "The farm's state was not given. This information was checked for Gujarat only.",
}

TITLES = {
    "MONITORING": "Check the crop",
    "CULTURAL_PRACTICE": "Growing practices",
    "FIELD_SANITATION": "Keep the field clean",
    "WATER_MANAGEMENT": "Manage water",
    "NUTRITION": "Balance fertiliser",
}
REASONS = {
    "GUJARAT": "An expert approved this step. It is based on a source from Gujarat.",
    "INDIA_INCLUDING_GUJARAT": "An expert approved this step. It is based on a national source that covers Gujarat.",
}
SAFETY_NOTES = ["This is general field care. It is not promised to stop the problem.",
                "Do not use any product based only on this advice."]


def description(field: str, display_name: str) -> str:
    return f"{'Prevention' if field == 'prevention' else 'Field care'} step listed for: {display_name}."
