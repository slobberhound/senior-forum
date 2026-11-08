"""Source of suggestions for the resource helper box.

For now returns fixed sample data. Later, replace get_suggestions() with the
provider database lookup (and the AI + RAG step). Keep the returned shape.
"""

SAMPLE_SUGGESTIONS = [
    {
        "name": "Sample Caregiver Support Group",
        "description": "A support group for caregivers. Meets every 2nd Tuesday.",
        "address": "123 Example St, Tuscaloosa, AL 35401",
        "phone": "(555) 010-0100",
        "phone_digits": "+15550100100",
        "verified": True,
        "updated": "Sept 2026",
    },
    {
        "name": "Sample Adult Day Care",
        "description": "Day care and respite for people with dementia.",
        "address": "456 Example Ave, Tuscaloosa, AL 35401",
        "phone": "(555) 010-0101",
        "phone_digits": "+15550100101",
        "verified": False,
        "updated": "",
    },
]


def get_suggestions(thread):
    """Return a list of suggestion dicts for this thread ([] = show nothing)."""
    return [dict(item, is_sample=True) for item in SAMPLE_SUGGESTIONS]
