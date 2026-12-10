"""Conservative checks for requests the retrieved evidence cannot substantiate."""
import re


def unsupported_precision_or_term(question,hits):
    if not hits:
        return True
    # A compound metric is not established merely because its individual words
    # appear separately. This is a generic phrase check, not a question denylist.
    compounds = re.findall(r"\b([A-Za-z]+[-–][A-Za-z]+\s+[A-Z]{2,})\b",question)
    evidence = re.sub(r"[^a-z0-9]+"," "," ".join(h['text'] for h in hits).lower())
    for term in compounds:
        phrase = re.sub(r"[^a-z0-9]+"," ",term.lower())
        if phrase not in evidence:
            return True
    # Approximate chart descriptions do not authorize invented exact measurements.
    q=question.lower()
    first=hits[0]
    if (first['type']=='figure' and 'exact' in q
        and re.search(r"\b(loss|value|coordinate|minimum|threshold|epoch)\b",q)
        and re.search(r"approximate|not tabulated",first['text'],re.I)):
        return True
    return False
