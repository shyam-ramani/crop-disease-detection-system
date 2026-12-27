# Integration — The five remaining gaps

For: Member 2 (owner), Member 1 and the project lead. Date: 27 December 2026.

**All five gaps still exist in the project. For three of them a tested change is ready and needs only the review of Member 2: request ID, photo data and
access log. The same photo used twice needs a new table, and agronomist access needs decision 4.**

| # | Gap | Solution | Needs |
| --- | --- | --- | --- |
| 1 | Request ID | [Patch](proposals/member2-trace-photo-privacy-access-log.patch), tested | Review by Member 2 |
| 2 | Same photo twice | Rules in section 2, [table](proposals/proposed_duplicate_requests.sql) | Agreement to the rules, new tables |
| 3 | Agronomist access | [Design](17_AUTHORIZATION_AND_PRIVACY_FIX_REPORT.md) | Decision 4 |
| 4 | Access log | Log lines in the same patch, tested. A table later | Review by Member 2 |
| 5 | Place in photos | Same patch, tested | Review by Member 2 |

**Order:** first `member2-held-back-results-rev2.patch`, then `member2-trace-photo-privacy-access-log.patch`. The second one needs the first.

## 1. Request ID

| Point | With the patch |
| --- | --- |
| Way | App or backend creates the ID. The backend sends it as `X-Request-ID`. The AI service writes it into its log and sends it back |
| Test | One ID was found in the logs of both real services |
| Several requests at the same time | Each keeps its own ID |
| Can it open something? | No. Another farmer who sends the owner's ID gets nothing |
| Unsafe characters | Both services already replace such an ID with a new one |

## 2. The same photo twice

Today the second prediction takes the photo away from the first. Four cases look alike, but need different answers:

| Case | What should happen |
| --- | --- |
| User presses the button twice by accident | One prediction. The second answer is the same as the first |
| The app tries again after a time-out | If the first try is stored: this result. If not: a new try |
| User wants a new prediction for the same photo | A new prediction. **Both keep the photo** |
| Same photo, other farm, crop or model | A new prediction. Never silently an old result |

**Proposed rules**

| # | Rule |
| --- | --- |
| 1 | The app creates a random key each time the button is pressed, and sends it as `Idempotency-Key`. A repeat uses the same key |
| 2 | Same user, same key, same values: the stored prediction comes back |
| 3 | Same key, other values: `409`, nothing is stored |
| 4 | Same key, first request still running: `409` with "please wait" |
| 5 | First request failed: the key is free again |
| 6 | No key: always a new prediction, as today |
| 7 | The key belongs to one user. Another user with the same key gets nothing from it |
| 8 | The photo alone never decides. The same picture is not proof of the same request |

Tested today: after a time-out, a second try stores exactly one prediction. In the temporary database, the proposed table let the same request start only
once for each user. **Not tested, because it is not built:** rules 2 to 5 in the backend. For the photo itself, the table `prediction_images` of
[page 02](02_DATABASE_AND_API_COMPATIBILITY.md) is needed.

Open question for Member 2: after how many hours is a key deleted? We suggest 24.

## 3. Database

| Check on a temporary PostgreSQL 16 | Result |
| --- | --- |
| Additions change no old row | Passed |
| Backend works with them | Passed |
| Real answers fit | Passed |
| Same request starts only once | Passed |
| Everything can be taken back | Passed |

The Prisma schema of the project is unchanged. The migration belongs to Member 2, after the question "who stores predictions?" (number 4 on
[page 10](10_PROJECT_LEAD_DECISIONS.md)) is answered. **Make a backup before it runs on real data.**

## 4. Agreement to the rules

| Question | Member 2 | Project lead | Date |
| --- | --- | --- | --- |
| Rules of section 2 accepted? | | | |
| How long does a key live? | | | |
