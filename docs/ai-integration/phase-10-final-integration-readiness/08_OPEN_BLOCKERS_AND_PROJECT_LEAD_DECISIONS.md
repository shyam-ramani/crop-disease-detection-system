# Phase 10 — Open blockers and decisions

For: the project lead, with Member 1 and Member 2. Date: 27 December 2026.

**Twelve decisions are open. Three come first: which engine gives advice (1), how the AI service is protected (2), and which roadmap counts (12).
We decided none of them. The suggestions are only our view as Member 1.**

## 1. Decisions

| # | Question | Who decides | What waits for it |
| --- | --- | --- | --- |
| 1 | Which advice engine is authoritative? | Project lead and both members together | Advice in the app |
| 2 | How does the backend prove itself to the AI service? | Project lead, both members | Any use outside one computer |
| 3 | How are experts and their approvals verified? | Project lead, Member 2 | The first approved advice |
| 4 | Who stores predictions? | Project lead, Member 2 | The new database fields |
| 5 | How are raw sensor readings kept? | Project lead, Member 2 | Readings and risk |
| 6 | Where do state and district of a farm come from? | Project lead, Member 2 | Risk, and the right area for advice |
| 7 | Which version of the AI interface does the backend use? | Project lead, both members | The start of the integration |
| 8 | Which speed and load are good enough? | Project lead | A pass or fail for speed |
| 9 | Who runs the service, and who allows a release? | Project lead | Every release |
| 10 | When may field collection in Gujarat begin? | Project lead, institution | Field validation |
| 11 | What happens with the licence conflicts? | Project lead, with legal advice | Training, commercial use |
| 12 | Which roadmap is binding? | Project lead | The order of all next work |

## 2. Options and our suggestions

| # | Options | Our suggestion, not a decision |
| --- | --- | --- |
| 1 | A: engine of the AI service. B: engine of the backend. C: both | A. It asks for a named expert and shows the source of each step. The price: farmers see no disease steps until an expert approves some. C would show contradicting texts. [Comparison](07_MEMBER_2_INTEGRATION_HANDOFF.md#5-two-engines-for-advice) |
| 2 | A: private network only. B: shared key. C: signed short-lived token. D: certificates on both sides | A and B together for the start. The backend can already send a key |
| 3 | A: login and signature in the backend. B: signed paper form, entered by a second person. C: a file with names | A. C proves nothing. [Proposal](../../agricultural-validation/phase-9-gujarat-field-validation/12_MEMBER_2_INTEGRATION_HANDOFF.md#3-main-contract-confirming-a-signature) |
| 4 | A: backend. B: AI service | A, as today. The AI service then needs no user data |
| 5 | A: every raw message, unchanged. B: only checked values. C: averages. Also: for how long? | A, with time, unit, origin and calibration. Raw values cannot be restored later |
| 6 | A: the farmer chooses from a list. B: worked out from coordinates | A. B needs another map source and can be wrong near borders |
| 7 | A: V1 paths `/predict/{crop}` and the `/v1/...` paths. B: V2 path | A. V2 has no approval |
| 8 | Needed: longest answer time, number of users, photos per day, memory, target computer | Set them for the real computer. [Measured values](05_PERFORMANCE_AND_RESOURCE_READINESS.md) come from one laptop |
| 9 | Needed: one owner, one person who allows a release, a way back | The person who allows it should not be the one who builds it |
| 10 | Needed first: permission, approved consent form, named experts, private storage | Start with two farms. No date from us |
| 11 | A: ask the authors for permission. B: leave the data out and train again later. C: research use only. Each needs legal advice | No release, sale or new training with these data until it is settled |
| 12 | A: name one of the four files. B: add the missing "Final Master Development Roadmap". C: write one new file together | B if the file exists, otherwise C. Then mark the others as old. [List of the files](01_INITIAL_INTEGRATION_AUDIT.md#7-which-roadmap-counts) |

**About decision 11.** Two datasets behind the models have conflicting licence information: Ripon (CC BY-NC) and Sasmal (CC BY-NC-ND). Both exclude
commercial use. We are not lawyers, so this is no legal judgement. Details:
[register of gaps](../../agricultural-intelligence/commercial-readiness/07_PERMISSION_AND_LEGAL_GAP_REGISTER.md).

## 3. Blockers

| # | Blocker | Stops | Owner | Solved when |
| --- | --- | --- | --- | --- |
| K1 | The app shows a disease name for held-back results | Safe use by farmers | Member 2 | Only `ACCEPTED` shows a name |
| K2 | "Verified" advice that no expert approved | Safe use by farmers | Decision 1, then Member 2 | The label is gone, or an expert approved the text |
| K3 | The AI service checks no caller | Use on a shared network | Decision 2, then both | A foreign call is refused |
| K4 | Compose uses made-up predictions and default secrets | Any real installation | Member 2 | The start stops without real values |
| K5 | Member 2 has not agreed to the contract | Start of the integration | Both | Written yes to [page 02](02_FINAL_AI_API_CONTRACT.md) |
| K6 | 0 of 38 entries approved | Every advice about a disease | Experts, decision 3 | Named approval for each entry |
| K7 | No field data from Gujarat | Every statement about accuracy in the field | Decision 10 | Final test of Phase 9 is done |
| K8 | V1 does not notice wrong plants and unknown diseases | Release to farmers | Project lead, Member 1 | A tested crop check, approved by the lead |
| K9 | Licence conflicts | Commercial use, new training | Decision 11 | Written permission, or other data |
| K10 | No container and no place in Compose for the AI service | Shared installation | Decision 9 | Both start together |
| K11 | GitHub does not run the Python tests | Early notice of a broken contract | Member 2, with help from Member 1 | A pull request runs them |
| K12 | No sensor history and no agreed risk rules | A real disease risk | Decision 5, experts, later hardware | Rules are tested with field records |

**K1, K4 and K11 need no decision. Work on them can begin now.** K1 is the most important one for farmers.

## 4. Small points of Member 1

We found these and changed nothing, because each one would change the behaviour or needs an answer first.

| Point | Waits for |
| --- | --- |
| Check of the key `X-API-Key` | Decision 2 |
| `/ready` does not report a missing knowledge base | Agreement with Member 2, because monitoring uses this path |
| Two empty files, `app/routes/prediction.py` and `app/services/inference.py` | A yes to delete them |
| A Dockerfile for the AI service | Decision 9 |
