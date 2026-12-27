# Integration — Which engine gives advice

For: the project lead, Member 1 and Member 2. Date: 27 December 2026.

**Status: `OPEN`. Nobody has decided yet. Until then our proposal is simple: no engine shows steps for a disease. The project does not follow this
yet, because the backend still shows "verified" steps.**

## 1. At a glance

| Item | Answer |
| --- | --- |
| Findings | Two engines contradict each other for 16 of 18 classes |
| Evidence | [Results](e2e/results_today.json), topic "advice". [Comparison](../ai-integration/phase-10-final-integration-readiness/07_MEMBER_2_INTEGRATION_HANDOFF.md#5-two-engines-for-advice) |
| Owner | Shared: project lead and both members |
| Required action | Choose A, B or C in [page 10](10_PROJECT_LEAD_DECISIONS.md) |
| Implementation status | Nothing removed, replaced or connected |
| Test evidence | All 38 entries give no advice without approval, [test](../../ai-service/tests/test_integration_resolution.py) |
| Remaining blockers | Decision 1. For the first real advice also decision 3 and a named expert |
| Approval status | None received |

## 2. The two engines

| | Engine of the AI service (Member 1) | Engine of the backend (Member 2) |
| --- | --- | --- |
| "Approved" means | Named expert, date and usable source for Gujarat | A field `isVerified: true` and a website |
| Steps today | 0 of 18 classes | 16 of 18 classes, marked "verified" |
| Held-back result | No steps | Warning, then steps for the disease |
| Values typed in by a user | Refuses unknown fields. It also needs a prediction ID, but cannot check it | Gives "verified" advice for them |
| Trace | Source, area and version for each step | Title and address |

**None of the backend texts has an expert approval that we can find.** This says nothing about whether a text is right. We cannot judge that.

## 3. Options

| | A: engine of Member 1 | B: engine of the backend | C: joint solution |
| --- | --- | --- | --- |
| How it works | The backend stores the prediction, then asks `/v1/recommendations` and shows the answer | The backend decides alone | The AI service decides what is approved. The backend adds only general help, such as "ask an expert" |
| Good | Strict approval, trace, tests exist | No second call | Clear roles, and a useful text also without advice |
| Bad | No steps until an expert approves some | Approval, trace and rules must be built again | Both must keep to the border |
| Work for Member 1 | None | Move the knowledge base and its rules | None |
| Work for Member 2 | One call, one table, one display | Large | The same as A, plus the general texts |
| Safe today | Yes | **No**, not before its approval rule is changed | Yes, if the backend gives no steps for a disease |

**Our view as Member 1, not a decision:** A, or C with exactly this border. We built the engine in A, so please weigh this view with care.

## 4. Until the decision

| Rule | State |
| --- | --- |
| No engine shows steps for a disease | Not met. The [patch](proposals/member2-held-back-results.patch) sets `ENABLE_BACKEND_DISEASE_ADVICE` to off |
| Nothing is called "verified" without a named expert | Not met. In the patch |
| General help is allowed: new photo, ask an expert | Met |
| No name of a chemical product reaches a farmer | Met in the AI service |

The switch in the patch removes nothing. Member 2 can turn it on again. This is a safety stop, and it does not decide between A, B and C.

## 5. After the decision

**If A or C is chosen**

1. Member 2 calls `/v1/recommendations` after the prediction is stored, with values from the database only.
2. Member 2 stores the full answer in its own table.
3. If the call fails, the prediction stays visible and the page says that no advice is available.
4. The app shows steps only for the status `AVAILABLE`.
5. The old disease texts stay in the database for experts, but no farmer sees them.

**If B is chosen**

1. Farmers see no steps until the backend asks for a named expert, a date and a source.
2. Member 1 hands over the rules and the 38 entries. The test for all 38 must also pass there.
3. The path `/v1/recommendations` is then not used by the app.

## 6. Record of the decision

| Field | Entry |
| --- | --- |
| Chosen option | |
| Project lead, date | |
| Member 1, date | |
| Member 2, date | |
| Conditions | |
