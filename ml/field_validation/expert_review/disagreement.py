"""The report on differing opinions. It shows every opinion with its reason. It gives no average and no majority."""

from ml.field_validation.analysis.statistics import krippendorff_alpha, two_reviewers
from ml.field_validation.expert_review.records import APPROVED, CONFLICT, PENDING


def _answer(opinion: dict) -> str:
    return opinion["condition_label"] if opinion["decision"] == APPROVED and opinion["condition_label"] else opinion["decision"]


def report(states: dict, farms: dict) -> dict:
    """`farms`: observation number -> farm group, so that the interval respects farms."""
    opinions = {key: [o for o in s["opinions"] if o["status"] == "CURRENT" and o["review_kind"] == "independent" and o["decision"] not in ("", PENDING)]
                for key, s in states.items()}
    twice = {key: found for key, found in opinions.items() if len(found) > 1}
    cases = [{k: s[k] for k in ("subject_type", "subject_id", "category", "resolved_by", "blocked_by", "opinions")}
             | {"status": "RESOLVED" if s["resolved_by"] else "ESCALATE"} for s in states.values() if s["state"] == CONFLICT or s["resolved_by"]]
    photos = {subject[1]: [_answer(o) for o in found] for (subject, category), found in twice.items() if subject[0] == "observation" and category == "disease_identity"}
    pairs = {i: tuple(p) for i, p in photos.items() if len(p) == 2}
    return {"subjects": len(states), "reviewed": sum(bool(o) for o in opinions.values()), "reviewed_by_two_or_more": len(twice),
            "disagreements": len(cases), "open": sum(c["status"] == "ESCALATE" for c in cases), "cases": cases,
            "photo_agreement": {"observations_with_two_or_more_reviews": len(photos), "all_agree": sum(len(set(p)) == 1 for p in photos.values()),
                                "krippendorff_alpha": krippendorff_alpha(list(photos.values())), "exactly_two_reviews": two_reviewers(list(pairs.values()), [farms[i] for i in pairs])},
            "note": "No disagreement was found among the reviews in the table." if twice and not cases else
                    "" if twice else "No subject has two reviews, so nothing is known about agreement. This is not agreement."}


def markdown(found: dict) -> str:
    lines = ["# Reviewer disagreements", "", f"{found['reviewed']} subjects reviewed, {found['reviewed_by_two_or_more']} of them by two or more people. "
             f"{found['disagreements']} disagreements, {found['open']} still open.", ""]
    if found["note"]:
        lines += [found["note"], ""]
    clean = lambda text: " ".join(str(text).split()).replace("|", "/")  # noqa: E731
    for c in found["cases"]:
        lines += [f"## {c['subject_id']}: {c['category']}", "", "Status: " + (f"settled by {c['resolved_by']}" if c["resolved_by"] else f"to be escalated ({', '.join(c['blocked_by'])})"), "",
                  "| Review | Reviewer | Kind | Answer | Certainty | Reason | Evidence | Counts as proof |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        lines += [f"| {o['review_id']} | {o['reviewer_id']} | {o['review_kind']} | {clean(_answer(o))} | {o['certainty']} | {clean(o['explanation'])} | {clean(o['evidence_reviewed'])} | "
                  f"{'yes' if o['status'] == 'CURRENT' and not o['not_counted_because'] else ', '.join([o['status'], *o['not_counted_because']])} |" for o in c["opinions"]] + [""]
    return "\n".join(lines)
