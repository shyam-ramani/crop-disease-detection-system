# 7. Known limitations

For the project lead. 26 December 2026.

**The engine works, but it has no approved content to give.** That is correct today, and code cannot fix it.

## Fix before the first real approval

| Limit | Risk | What is needed |
| --- | --- | --- |
| The approved area is only in the tracker, not in the entry | An approval for Surat alone would be served for all of Gujarat | Add the area to the entry in the next knowledge base version, and check it in the engine |
| The service sees the reviewer and date, not the signed record | It relies on the validator having been run | Run the validator before every release. It refuses an approval without a signed record |
| An approval does not lapse when text changes | A changed claim is withheld until it is sorted, but a developer could sort it without an expert | A rule that changed text goes back to the expert |

## Knowledge

| Limit | Effect |
| --- | --- |
| 0 of 38 entries approved | No advice at all |
| 9 of 16 problem classes would get none even with approval | They need Gujarat evidence, a clear label or a laboratory test |
| 53 of 54 usable claims come from national guides | Little of the advice is based on Gujarat research |
| Steps are short, such as "Do not sow deep" | They do not say how deep. We added nothing, because the source text is all we have |
| We sorted the steps by kind ourselves | Not reviewed by an expert |

## Engine

| Limit | Effect |
| --- | --- |
| It trusts the values it receives | A wrong caller could send `ACCEPTED`. Only the backend should call it |
| The crop in the photo is not checked | Every answer about a disease says so |
| `state` is optional | Without it, a warning is added. The backend has no state field for farms today |
| English only | No Gujarati text until a person has checked it |
| The word lists can miss a brand name | They are a second check, not the main one |

## Decision we did not apply to predictions

You decided that leaf variegation must carry a warning, and that nutrition deficiency must say the nutrient is not known. **The recommendation response does both.** The prediction response does not, because this phase forbids changing it. If you want the warnings there too, that is a separate, small change.
