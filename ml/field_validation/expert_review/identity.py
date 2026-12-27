"""Who really signed a record? A file on a computer cannot answer that, so only a login system can.

Today there is none. Member 2 has to provide it: docs/agricultural-validation/phase-9-gujarat-field-validation/12_MEMBER_2_INTEGRATION_HANDOFF.md
"""

from dataclasses import dataclass

from ml.pipeline.common import sha256_data


@dataclass(frozen=True)
class Confirmation:
    """The answer of a login system about one signed record."""

    person_id: str
    is_person: bool  # False for a program or a shared account
    may: frozenset  # what this person is allowed to decide, for example "expert_review" or "gate_5_project"


class NoLogin:
    """The state of today: nobody can be identified, so no signature is accepted."""

    def confirm(self, reference: str, record_sha256: str):
        return None


def digest(record: dict) -> str:
    """Checksum of everything that was signed. One changed letter gives another number."""
    return sha256_data({k: v for k, v in record.items() if k != "approval_reference"})


def refusal(login, record: dict, person_id: str, right: str) -> str:
    """Why this signature does not count, or an empty text."""
    if not record.get("approval_reference"):
        return "NOT_AUTHENTICATED"
    found = login.confirm(record["approval_reference"], digest(record))
    if found is None:
        return "NOT_AUTHENTICATED"
    if not found.is_person:
        return "SIGNED_BY_A_PROGRAM"
    if found.person_id != person_id:
        return "SIGNED_BY_ANOTHER_PERSON"
    return "" if right in found.may else "NOT_AUTHORISED"
