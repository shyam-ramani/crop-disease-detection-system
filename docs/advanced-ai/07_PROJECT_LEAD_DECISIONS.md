# Advanced AI: decisions for the project lead

For: the project lead. Date: 27 December 2026.

**Six decisions are open. None is approved. The recommendations come from Member 1. The questions are copied word for word from the
[security page](05_SECURITY_PRIVACY_AND_LIMITS.md).**

| ID | Decision | Recommendation | Owner | Status |
| --- | --- | --- | --- | --- |
| D1 | Keep the module as an internal research tool? | Yes, switched off by default | Project Lead | PENDING |
| D2 | May it hold back results that farmers see? | Not yet. It would stop nearly every photo from a new place. First collect photos from Gujarat | Project Lead | PENDING |
| D3 | Which share of right answers may be lost to stop wrong ones? | Decide with an expert, before the next measurement | Project Lead | PENDING |
| D4 | Collect photos and labels for section 3 of the data page? | Yes, together with the planned field work | Project Lead | PENDING |
| D5 | Store plants, observations and research cases? | Only after the consent text and the time of storage are decided | Project Lead | PENDING |
| D6 | Licences of the training photos | Still open. See the earlier audit | Project Lead | PENDING |

## Details

| ID | Why it matters | Today | Risk if undecided | Alternatives | Blocks code? |
| --- | --- | --- | --- | --- | --- |
| D1 | Unused code costs care. Used without rules, it can mislead | Built, off | Somebody switches it on without protection | Remove it, or run it only on one computer | No |
| D2 | It stops wrong names, but also most right ones | It has no influence on farmers | V1 goes on naming diseases wrongly on photos from new places | Use only the unfamiliar-photo check. Hold back all results without an expert | **Yes**, any use for farmers |
| D3 | Without a target, nobody can say if a check is good | No target. Same sources: right names fall from 159 to 150 of 178. New sources: from 18 to 5 of 158 | Limits get chosen after seeing results | One target for each disease, stricter for dangerous mix-ups | **Yes**, new limits |
| D4 | Without these photos nothing can be shown to work in Gujarat | Protocols exist, no photo | Work goes on with old photos | Start with the team's own test photos ([protocol](08_TEAM_TEST_PHOTO_PROTOCOL.md)) | **Yes**, validation |
| D5 | Photos and plant histories belong to farmers | Nothing is stored | Data without consent, or no history at all | Store only results, no photos | **Yes**, tables and follow-up in the app |
| D6 | Two sources have contradicting licences | Research only | The models may not be used commercially | Ask the authors, or train without these sources | **Yes**, commercial use |

## Answer

| ID | Decision | Name | Date |
| --- | --- | --- | --- |
| D1 | | | |
| D2 | | | |
| D3 | | | |
| D4 | | | |
| D5 | | | |
| D6 | | | |
