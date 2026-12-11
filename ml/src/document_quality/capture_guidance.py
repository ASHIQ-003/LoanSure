"""Frontend-facing capture guidance messages derived from detected image-quality conditions."""

from typing import List


def generate_capture_guidance(issues: List[str]) -> List[str]:
    mapping = {
        "LOW_RESOLUTION": "Move closer to the invoice so all text is sharp and legible.",
        "BLURRY_IMAGE": "Hold the camera steady and tap to focus before capturing.",
        "LOW_CONTRAST": "Improve lighting or place the invoice on a plain contrasting surface.",
        "OVEREXPOSED_OR_GLARE": "Avoid direct flash glare or harsh overhead reflections.",
        "UNDEREXPOSED_OR_DARK": "Capture in brighter, even lighting without heavy shadows.",
        "SKEWED_OR_TILTED": "Hold the phone parallel to the invoice and ensure all four corners are visible.",
    }
    guidance = [mapping[i] for i in issues if i in mapping]
    if not guidance:
        guidance.append("Image quality is acceptable for automated processing.")
    return guidance
