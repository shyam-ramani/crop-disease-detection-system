# Data protection requirements

For the project lead, the institution and a legal adviser. Sources checked on 26 December 2026.

> **This is not legal advice.** It is a project team's reading of the law. The tables separate what the law says from what we only assume. A lawyer must check both.

## In short

- India's Digital Personal Data Protection Act, 2023 (the "Act") and its 2025 Rules start in stages. **Most duties start on 13 May 2027**, before the proposed June to July season.
- **There is no blanket exemption for research.** An exemption exists, but it has conditions, and it may not cover a commercial product.
- We propose to follow the new rules from the first visit, even if that is before May 2027.
- The project may become commercial in the future. We cannot say which rules that would change, so a lawyer must answer the questions below.
- One point needs a lawyer before we promise farmers anything: deletion after withdrawal may conflict with a one-year retention rule.

## When each part starts

| Date | What starts | Matters to us |
| --- | --- | --- |
| 13 November 2025 | Rules 1, 2 and 17 to 21: definitions and the Data Protection Board | Background |
| 13 November 2026 | Rule 4: registration of consent managers | No. We do not plan to use one |
| **13 May 2027** | Rules 3, 5 to 16, 22 and 23: notice, security, breach, retention, children, rights, research | **Yes** |

The dates come from Rule 1 of the [2025 Rules](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf), which count one year and eighteen months from publication. Check them against the Gazette copy: it is dated 13 November 2025, but carries a signature of 14 November.

**Changes since then.** In January 2026 a shorter 12-month period was proposed. One [law firm tracker](https://emergelegal.in/dpdp-act-tracker/) says it was never notified, and that an order of October 2026 only corrected wording. We did not find an official page that confirms this. **Check the Gazette again before the first visit.**

Until May 2027, older rules under the Information Technology Act may apply. We did not study them. This is a question for the lawyer.

## What the law says, and what we plan

"Law" is from the [Act](https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf) or the [Rules](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf).

| Topic | Law | Our plan (project assumption) |
| --- | --- | --- |
| Which data | Digital data about an identifiable person, including paper records that are later digitised (Act, section 3) | Treat signed forms, contact details, and every table row with a farm code as personal data |
| Consent | Free, specific, informed, unconditional and unambiguous, by a clear action (section 6) | Five separate boxes, with developing and selling a product kept apart. An empty box means no |
| Notice | Understandable by itself; lists the data, the purposes, and how to withdraw, use rights and complain (Rule 3). Offered in English or a scheduled language, which includes Gujarati (sections 5 and 6) | The consent form carries the notice in both languages |
| Withdrawal | At any time, and as easy as giving consent (section 6) | A call, a message, or telling the visitor |
| Deletion | On withdrawal, or when the purpose ends, unless a law requires keeping it (section 8) | See the open conflict below |
| Security | At least encryption or masking, access control, access logs, backups, and logs kept for one year (Rule 6) | See the controls below |
| Data breach | Tell the affected people without delay, and the Board, with details within 72 hours (Rule 7) | One named person handles this |
| Children | Consent of a parent, which must be verifiable (section 9) | Adults only |
| Research | Exempt only if the data is not used for a decision about a specific person, **and** set standards are met (section 17(2)(b), Rule 16, Second Schedule) | Do not rely on it |

## Open conflict: deleting or keeping

- Section 8 of the Act says to erase data when consent is withdrawn, unless a law requires keeping it.
- Rule 8(3) says to keep personal data and logs of its processing for at least one year, for purposes in the Seventh Schedule. Those purposes concern the State's use of data.
- Our form promises to delete photos soon after withdrawal.

**Our proposal for the lawyer:** delete photos and their rows, and keep only the signed form, the withdrawal and the access log for the required period. The form leaves both periods blank until a lawyer answers.

## Retention, access and deletion controls

All periods are **proposals** for research. No one has approved them. A commercial product would need its own periods and its own decision.

| Data | Where | Who can open it | Proposed period |
| --- | --- | --- | --- |
| Signed forms, names, phone numbers | Locked cabinet, or a separate encrypted file | Project lead and data keeper | As long as the photos, plus 1 year |
| Photos and tables | Encrypted disk outside Git, with an encrypted backup | Data keeper and named developers | 3 years after the last visit. Then ask again or delete |
| Case key | Separate encrypted folder | Data keeper only | Until the review is finished and reported |
| Expert packages | The expert's computer | That expert | Delete within 30 days after the review |
| Access and withdrawal log | With the signed forms | Project lead and data keeper | At least 1 year |
| Laboratory samples and reports | The laboratory; copies with the photos | Laboratory and data keeper | As agreed in writing |

- Every deletion is logged with a date, the farm code and the person who did it. The log never holds a name.
- After a deletion, the data keeper checks the main folder, the backups and the expert packages.
- Remove a person's access on the day that they leave the project.
- **Not built yet:** automatic access logs and disk encryption. The data keeper must set them up and test them before the pilot.

## Institutional review

We do not know which approvals the institution requires. Ask:

1. Does this project need an ethics committee, given that it works with farmers but studies plants?
2. Is the institution, or the project team, the "Data Fiduciary", meaning the body that decides why and how data is used?
3. Does the institution have its own data policy, privacy officer or approved storage?
4. Who signs agreements with laboratories, experts and farmers?

## Anonymous, or only coded?

Our photos and tables are **coded, not anonymous**. A farm code replaces the name, but the signed form can match it to a person. We therefore treat them as personal data. Do not call them anonymous in any document until a lawyer agrees.

If the match is destroyed one day, we can no longer find a farmer's photos. The farmer could then no longer ask us to delete them.

## Questions for a lawyer

We have not answered these ourselves.

**Research and commercial use**

1. Does the Act apply to our photos, labels and tables, once names are kept apart?
2. Can the research exemption cover testing or training? Does a possible commercial product change that, even before one exists?
3. If research data is later used for a product, is new consent or a new notice needed?
4. Is consent for a product that does not exist yet specific enough? Or must we ask again?
5. Which rules apply to a visit before 13 May 2027?

**Withdrawal**

6. After a withdrawal, may a model that learned from the photos still be used for research? Sold? Improved further?
7. Must a product already sold be changed? What must we tell the farmer about this before signing?
8. Can a farmer withdraw one permission, such as selling, and keep the others?

**Deletion**

9. How do section 8 and Rule 8(3) fit together after a withdrawal?
10. Must labels, laboratory results, backups, expert copies and frozen dataset versions be deleted too?
11. What proof of deletion must we keep, and may it hold the farm code?

**Retention**

12. How long may we keep photos for research? Does a possible later product justify a longer time?
13. How long must we keep the signed form, and proof of consent for a product?
14. What happens to the data when the project ends, or if a company takes it over?

**Anonymisation**

15. When is a crop photo anonymous? Do date, taluka, variety and spray records still point to a farmer?
16. If we destroy the match between code and name, do the duties end? May we do this while a farmer still has the right to withdraw?
17. May anonymous photos be used for a product without a separate yes? **Until this is answered, our rule is no.**

**Sharing**

18. Must the laboratory, the experts and any cloud service sign a data processing contract?
19. What is needed before data goes to a company, a new company formed by the team, or a buyer?
20. Which duties apply if experts, storage or a company are outside India?
21. If a farmer refuses commercial use but allows publishing, which licence is safe?

**The form and the relationship**

22. Is a paper form with five boxes enough? Must we also provide a website link, as Rule 3 mentions?
23. Is payment, a gift or a share of income a problem for free consent?
24. If a product is offered to farmers later, which other laws apply to its disease or pesticide advice?
