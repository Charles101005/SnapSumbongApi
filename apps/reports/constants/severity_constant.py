# DO 47 §4.1 response-time SLA -> report severity.
#
# Buckets follow the seeded category response times (3, 7, 10, 15, 30 days):
#   <=3 days -> P1, 4-7 -> P2, 8-14 -> P3, 15-29 -> P4, >=30 -> P5
#
# This mirrors the frontend's src/utils/sla.js severityFromSla() helper. Keep
# the two mappings in sync: the API derives severity at report creation and on
# category corrections, while the staff modal uses the same buckets to explain
# and pre-fill the verdict.
def severity_from_response_time(days) -> str | None:
    """Return the P1-P5 severity for a category's response-time SLA."""
    if days is None or days == "":
        return None

    try:
        value = int(days)
    except (TypeError, ValueError):
        return None

    if value <= 3:
        return "P1"
    if value <= 7:
        return "P2"
    if value <= 14:
        return "P3"
    if value <= 29:
        return "P4"
    return "P5"
