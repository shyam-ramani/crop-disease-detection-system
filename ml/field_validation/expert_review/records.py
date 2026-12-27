"""Turn single decisions into the state of a subject. Every opinion is kept, none is outvoted, and nothing is approved by default."""

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from ml.field_validation.common import ALL_OF_GUJARAT, INDIA, Problems, day, items, moment
from ml.field_validation.expert_review.identity import refusal
from ml.field_validation.schemas import DISTRICTS, TABLES
from ml.field_validation.validation import tables

PENDING, APPROVED, CONFLICT = "PENDING_REVIEW", "APPROVED", "CONFLICTING_OPINION"
_WORST_FIRST = (CONFLICT, "REJECTED", "NEEDS_REVISION", "INSUFFICIENT_INFORMATION")
_LONG_AGO = datetime.min.replace(tzinfo=timezone.utc)
_SHOWN = ("review_id", "reviewer_id", "review_kind", "decision", "condition_label", "crop", "certainty", "explanation", "evidence_reviewed", "geographic_scope",
          "reviewed_at", "conflict_of_interest")


def districts_of(scope: str) -> set:
    """The districts an approval speaks about. 'India' is no statement about Gujarat, and an unknown name covers nothing."""
    names = set(items(scope))
    return set(DISTRICTS) if ALL_OF_GUJARAT in names else names & set(DISTRICTS)


def check(dataset, materials: dict, now: datetime) -> Problems:
    """Problems inside the two tables. While a review has one, its subject cannot be approved."""
    reviews, people = dataset["expert_reviews"], {p["reviewer_id"] for p in dataset["reviewers"]}
    problems = tables.check("reviewers", dataset.headers["reviewers"], dataset["reviewers"], dataset.origin, now)
    problems += tables.check("expert_reviews", dataset.headers["expert_reviews"], reviews, dataset.origin, now)
    by_id, replaced, current = {r["review_id"]: r for r in reviews}, Counter(r["supersedes"] for r in reviews if r["supersedes"]), defaultdict(list)
    for r in reviews:
        where, material = f"expert_reviews:{r['review_id']}", materials.get((r["subject_type"], r["subject_id"]))
        if r["reviewer_id"] not in people:
            problems.add("unknown_reviewer", where, f"{r['reviewer_id']} is not in reviewers.csv")
        if material is None:
            problems.add("unknown_subject", where, f"{r['subject_type']} {r['subject_id']} does not exist")
        elif r["subject_type"] != "observation" and r["crop"] != material["crop"]:
            problems.add("scope_mismatch", where, f"the review names {r['crop']}, but {r['subject_id']} is about {material['crop']}")
        wrong = [n for n in items(r["geographic_scope"]) if n not in (*DISTRICTS, ALL_OF_GUJARAT, "India")]
        if wrong:
            problems.add("unknown_geographic_scope", where, f"{wrong}")
        if r["supersedes"]:
            old = by_id.get(r["supersedes"])
            same = old and all(old[k] == r[k] for k in ("reviewer_id", "subject_type", "subject_id", "category", "review_kind"))
            if not same or replaced[r["supersedes"]] > 1 or (moment(old["reviewed_at"]) or _LONG_AGO) >= (moment(r["reviewed_at"]) or _LONG_AGO):
                problems.add("invalid_replacement", where, "a review replaces one earlier review of the same person, subject and category")
        if r["review_id"] not in replaced:
            current[r["reviewer_id"], r["subject_type"], r["subject_id"], r["category"], r["review_kind"]].append(r["review_id"])
    for (person, _, subject, category, _), ids in current.items():
        if len(ids) > 1:
            problems.add("duplicate_review", f"expert_reviews:{ids[-1]}", f"{person} already reviewed {category} of {subject}: {ids[:-1]}")
    return problems


def _last_day(r: dict, policy):
    """The last day this review counts: the reviewer's own date or the agreed time, whichever comes first."""
    signed = moment(r["reviewed_at"])
    agreed = signed.astimezone(INDIA).date() + timedelta(days=policy.valid_days) if signed and policy.in_force else None
    return min((d for d in (day(r["valid_until"]), agreed) if d), default=None)


def why_not_counted(r: dict, person: dict, policy, login, now: datetime) -> list:
    """Every reason why this review proves nothing. An empty list means that it counts."""
    if not person:
        return ["UNKNOWN_REVIEWER"]
    found, signed, last = [], moment(r["reviewed_at"]), _last_day(r, policy)
    if not person["qualification"]:
        found.append("MISSING_QUALIFICATION")
    if person["credentials_status"] != "verified":
        found.append("CREDENTIALS_NOT_VERIFIED")
    if person["role"] != "sensor_specialist" and r["crop"] not in items(person["crops"]):
        found.append("CROP_NOT_COVERED")
    if policy.in_force:
        if person["role"] not in (policy.adjudicators if r["review_kind"] == "adjudication" else policy.roles.get(r["category"], ())):
            found.append("ROLE_NOT_SUITABLE")
        if policy.exclude_conflicts and any(c.strip().lower() != "none" for c in (person["conflict_of_interest"], r["conflict_of_interest"])):
            found.append("CONFLICT_OF_INTEREST")
    if signed is None or signed > now:
        found.append("INVALID_TIME")
    elif last and last < now.astimezone(INDIA).date():
        found.append("APPROVAL_EXPIRED")
    why = refusal(login, r, r["reviewer_id"], "expert_review")
    return found + ([why] if why else [])


def _verdict(subject: tuple, opinion: dict) -> tuple:
    """Two approvals of a photo agree only if they name the same crop and the same condition."""
    named = (opinion["condition_label"], opinion["crop"]) if subject[0] == "observation" and opinion["decision"] == APPROVED else ()
    return opinion["decision"], *named


def state(subject: tuple, category: str, dataset, policy, materials: dict, login, now: datetime, broken=frozenset()) -> dict:
    """The state of one category of one subject. `broken` holds the numbers of reviews with a problem of their own.

    A refusal or a doubt holds the subject back even if it lacks a proof. An approval, and the end of a disagreement, need every proof.
    """
    people, material = {p["reviewer_id"]: p for p in dataset["reviewers"]}, materials[subject]
    mine = [r for r in dataset["expert_reviews"] if (r["subject_type"], r["subject_id"], r["category"]) == (*subject, category)]
    replaced, blocked, opinions = {r["supersedes"] for r in mine}, set(), []
    for r in mine:
        status = "REPLACED" if r["review_id"] in replaced else "CURRENT"
        if status == "CURRENT" and (r["material_sha256"] != material["sha256"] or material["version"] not in (None, r["material_version"])):
            status = "OTHER_VERSION"
            blocked.add("VERSION_MISMATCH")
        if status != "REPLACED" and r["review_id"] in broken:
            blocked.add("RECORD_HAS_PROBLEMS")
        opinions.append({**{k: r[k] for k in _SHOWN}, "status": status, "last_day": str(_last_day(r, policy) or ""),
                         "not_counted_because": why_not_counted(r, people.get(r["reviewer_id"]), policy, login, now) if status == "CURRENT" else []})
    current = [o for o in opinions if o["status"] == "CURRENT"]
    given = [o for o in current if o["review_kind"] == "independent" and o["decision"] not in ("", PENDING)]
    valid, needed, resolved_by, districts = [o for o in given if not o["not_counted_because"]], policy.minimum, "", []

    def finish(result, **more):
        return {"subject_type": subject[0], "subject_id": subject[1], "category": category, "state": result, "label": "", "crop": "", "valid_until": "",
                "districts": districts, "resolved_by": resolved_by, "blocked_by": sorted(blocked), "opinions": opinions, **more}

    if not policy.in_force:
        blocked.add("POLICY_NOT_APPROVED")
    if any(o["decision"] in ("", PENDING) for o in current):
        blocked.add("REVIEW_STILL_OPEN")
    if not given:
        blocked.add("NOT_REVIEWED")
        return finish(PENDING)
    if len({_verdict(subject, o) for o in given}) > 1 or any(o["decision"] == CONFLICT for o in given):
        judges = [o for o in current if o["review_kind"] == "adjudication" and o["decision"] not in ("", PENDING, CONFLICT)]
        reasons = {reason for o in judges for reason in o["not_counted_because"]}
        if {o["reviewer_id"] for o in judges} & {o["reviewer_id"] for o in given}:
            reasons.add("ADJUDICATOR_NOT_INDEPENDENT")
        if policy.in_force and len(valid) < policy.minimum:
            reasons.add("TOO_FEW_VALID_REVIEWS")
        if len(judges) != 1 or reasons or not policy.in_force:
            blocked |= reasons | {"DISAGREEMENT_OPEN"}
            return finish(CONFLICT)
        resolved_by, given, valid, needed = judges[0]["review_id"], judges, judges, 1
    if given[0]["decision"] != APPROVED:
        return finish(given[0]["decision"])
    votes, wanted = Counter(d for o in valid for d in districts_of(o["geographic_scope"])), districts_of(material.get("district") or ALL_OF_GUJARAT)
    if policy.in_force:
        districts = sorted(d for d, n in votes.items() if n >= needed)
    if wanted and wanted <= set(districts) and not blocked & {"REVIEW_STILL_OPEN", "RECORD_HAS_PROBLEMS"}:
        blocked.clear()  # an older version, or one more approval without proof, does not spoil enough valid ones
        return finish(APPROVED, label=given[0]["condition_label"], crop=given[0]["crop"], valid_until=min(o["last_day"] for o in valid))
    blocked.update(reason for o in given for reason in o["not_counted_because"])
    blocked.add("TOO_FEW_VALID_APPROVALS" if len(valid) < needed or not policy.in_force else "SCOPE_MISMATCH")
    return finish(PENDING)


def decide(subject: tuple, states: dict, policy) -> dict:
    """One answer for a subject: the worst one of its categories. An approval needs every category that the policy asks for."""
    found = {category: s for (about, category), s in states.items() if about == subject}
    needed = policy.needed[subject[0]] if policy.in_force else ()
    against = next((verdict for verdict in _WORST_FIRST if any(s["state"] == verdict for s in found.values())), "")
    blocked = {reason for s in found.values() for reason in s["blocked_by"]} | {f"NOT_REVIEWED:{c}" for c in needed if c not in found}
    current = [o for s in found.values() for o in s["opinions"] if o["status"] == "CURRENT" and o["decision"]]
    if not policy.in_force:
        blocked.add("POLICY_NOT_APPROVED")
    if not current:
        blocked.add("NOT_REVIEWED")
    out = {"state": PENDING, "label": "", "crop": "", "districts": [], "reviewed_on": "", "valid_until": "", "blocked_by": sorted(blocked), "reviewed": bool(current),
           "reviewers": sorted({o["reviewer_id"] for o in current if o["review_kind"] == "independent"})}
    if against:
        return {**out, "state": against}
    if blocked or not needed or any(s["state"] != APPROVED for s in found.values()):
        return out
    label = found.get("disease_identity", out)
    return {**out, "state": APPROVED, "label": label["label"], "crop": label["crop"], "districts": sorted(set.intersection(*(set(s["districts"]) for s in found.values()))),
            "valid_until": min(s["valid_until"] for s in found.values()), "reviewed_on": max((o["reviewed_at"] for o in current), key=moment)}


def states(dataset, policy, materials: dict, login, now: datetime) -> tuple:
    """(problems, {(subject, category): state}) for every review and every observation."""
    problems = check(dataset, materials, now)
    bad = {p["where"].partition(":")[2] for p in problems if p["code"] != "wrong_columns"}
    broken = {r["review_id"] for r in dataset["expert_reviews"]
              if "wrong_columns" in problems.codes() or not r["review_id"] or {r["review_id"], r["reviewer_id"]} & bad}
    wanted = {((r["subject_type"], r["subject_id"]), r["category"]) for r in dataset["expert_reviews"] if (r["subject_type"], r["subject_id"]) in materials}
    wanted |= {(("observation", o["observation_id"]), "disease_identity") for o in dataset["observations"]}
    return problems, {key: state(*key, dataset, policy, materials, login, now, broken) for key in sorted(wanted)}


def sheet(subjects: list, reviewer_id: str, categories: dict, materials: dict, taken: int = 0, word: str = "GJ") -> list:
    """Empty review rows for one person: what to review, and in which version. The answers are left open. Photos are reviewed blind, with the older tool.

    `taken` is the number of rows this person already has. Review numbers begin with the person's own number, so two sheets never share one.
    """
    rows, own = [], "".join(c for c in reviewer_id if c.isdigit())
    for subject in subjects:
        for category in categories[subject[0]]:
            rows.append({**dict.fromkeys(TABLES["expert_reviews"], ""), "review_id": f"REV_{word}_{own}{taken + len(rows) + 1:04d}", "reviewer_id": reviewer_id, "review_kind": "independent",
                         "category": category, "subject_type": subject[0], "subject_id": subject[1], "crop": materials[subject]["crop"], "material_version": materials[subject]["version"],
                         "material_sha256": materials[subject]["sha256"]})
    return rows
