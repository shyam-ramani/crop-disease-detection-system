# 05. Keeping research and commercial models apart

For the project lead, the AI team and Member 2. 26 December 2026. This is a plan. **The commercial track does not exist yet.**

## Two tracks

| | Research track | Commercial track |
| --- | --- | --- |
| Status | Active | **Not started and not approved** |
| Models | V1, V2, E1 to E7 | None |
| Purpose | Study, test, publish | A product, if one is approved |
| Data | Present research datasets, within their terms | Only data with the status "Approved" |
| Starting weights | ImageNet weights, for research | Random numbers, or weights on an approved list. The list is empty |
| Who may start training | AI team | AI team, after a written yes from the project lead |
| May be sold | **No** | Only after separate approvals |

Research use also has conditions. Give credit, and follow the stricter statement when two disagree, until the authors answer.

## Rules for the research track

1. Keep V1, V2 and all experiments exactly as they are. Never overwrite a weight file or its settings.
2. Keep V1 as the default, V2 off by default, and the web blotch experiment blocked.
3. Keep the training lists, results and [lineage record](02_V1_V2_TRAINING_LINEAGE_AUDIT.md).
4. Never call these models "commercial", "licensed" or "cleared".
5. If a rights holder asks for removal, stop, keep the evidence, and ask the project lead and a lawyer.

**V1 and V2 cannot be moved to the commercial track.** If every licence question had a good answer one day, a new commercial model should still be trained, with complete records from the start. This is our recommendation, not a legal rule.

## One-way wall

| From | To | Allowed? |
| --- | --- | --- |
| Research photos, labels or weights | Commercial training or testing | **No** |
| Predictions of a research model | Commercial labels | **No** |
| Limits and settings tuned on research photos | A commercial model | **No.** Tune again on approved data |
| Training code written by the team | Commercial track | Only after ownership and software licences are settled |
| Lessons, such as "split photos by farm" | Commercial track | Yes, as our working view |
| Approved commercial data | Research | Only if its permissions include research |
| One dataset with separate permission for both | Both tracks | Yes, with a separate record for each |

**A grey area for the lawyer:** choosing a design because it worked well on non-commercial data. We copy no photos or weights, but we learned something from them.

## Proposed separation

Names are examples. **None of these folders or accounts was created.**

| Item | Research | Commercial |
| --- | --- | --- |
| Data storage | Present folders | Separate storage with separate access rights |
| Dataset names | Present names | Start with `com-` |
| Model names | `v1`, `v2`, `e1` and so on | Start with `com-`, never `v1` or `v2` |
| Model list | Present [V1 list](../../../ai-service/model_registry.json) and E7 record | A new, separate list |
| Training computer or account | Present | Cannot open the research folders |
| Download of weights during training | Allowed | **Blocked.** Files come only from the approved list |

Folder names alone do not protect anything. The training program must also check each file's hash, and stop if a file is not on the approved list.

## What the commercial track needs before it starts

| # | Requirement | Responsible | Today |
| --- | --- | --- | --- |
| 1 | Approved datasets for training, tuning and testing | Member 1, lawyer, project lead | 0 |
| 2 | Approved starting weights, or a decision to use none | Lawyer, project lead | None |
| 3 | Credit file, and a check of sharing rights | Member 1, data keeper | Missing |
| 4 | Farmer, photographer, expert and laboratory permission for the exact step | Project lead, institution | None requested |
| 5 | Proof of each permission, stored safely, with a way to withdraw | Data keeper | Draft forms only |
| 6 | Complete history: data, code, settings, random seed, software versions and hashes | Member 1 | Designed in the [pipeline plan](06_COMMERCIAL_TRAINING_PIPELINE_DESIGN.md) |
| 7 | Independent test on Gujarat farms, with labels checked by experts | Experts, institution | None |
| 8 | Agreement on who owns code, models and data | Project lead, institution, lawyer | None recorded |
| 9 | Written approval to start product development | Institution, project lead | Not given |
| 10 | Separate written approval to release and to sell | Institution, project lead, lawyer | Not given |

## Version and release rules

- Each model has a fixed name, version and hash. A change makes a new version.
- Approval belongs to one version, one use and one region.
- A release needs a named person, a way back to the earlier version, and a plan for withdrawn permissions.
- An approved commercial model does not replace V1 by itself. Changing the default is a separate decision with Member 2.
