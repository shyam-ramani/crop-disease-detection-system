# Gujarat field collection plan

For the project lead and the people who visit farms. It says what to collect, where, when and in what order. The [collection guide](README.md) is the step-by-step procedure for a farm visit.

**Status: preparation only. Field work is not allowed yet.** No farm, expert or laboratory has agreed to take part, and no photo has been collected.

## What to collect first

| Priority | Disease | Where to look first | When | How the label is confirmed |
| --- | --- | --- | --- | --- |
| 1 | Groundnut bud necrosis (`GROUNDNUT_BUD_NECROSIS`) | Saurashtra. One review calls it a hot spot; another leaflet does not (question 6) | At about 30 and 60 days after sowing. This is our choice, because infection in the first 60 days does the most harm | **Laboratory test needed.** A photo cannot separate it from other viruses |
| 2 | Cotton grey mildew (`COTTON_GREY_MILDEW`) | No district survey found. Ask a KVK where it occurs | Flowering to boll development, after repeated rain | Expert, with a photo of the powder under the leaf |
| 3 | Cotton target spot (`COTTON_TARGET_SPOT`) | Surat, Bharuch and Narmada, where it was found in 2021 | From 60 to 70 days after sowing; worst from August to October | Expert. It looks like Alternaria leaf spot, so ask whether a microscope check is needed |

> **Grey mildew is a cotton disease.** The project lead confirmed this on 26 December 2026, and our [audit](../phase-3-approvals/DISEASE_CLASSIFICATION_AUDIT.md) supports it. A different disease, powdery mildew, is recorded on groundnut in India. It is not in our knowledge base. If you see powdery growth on groundnut, record it as an unknown case.

The disease facts come from the [evidence matrix](../KNOWLEDGE_BASE_EVIDENCE_MATRIX.md). No expert has approved them yet.

**On every farm, also collect:**

| Group | How many | Why |
| --- | --- | --- |
| Healthy plants | About as many as sick plants, from the same field | Otherwise the model learns the farm, not the disease |
| Diseases the models already know | Any that are present | Shows how V1 and V2 perform in Gujarat |
| Look-alikes | Any that are present, above all bacterial blight, Alternaria leaf spot, and other groundnut viruses | These cause the most mistakes |
| Unknown or uncertain problems | All that you see, up to 5 plants per visit | Tests whether the model admits that it does not know |

## Targets

These are project targets, not published standards.

| Stage | For each priority disease | Farms |
| --- | --- | --- |
| Pilot | About 10 plants on each farm, to test the process. See the [pilot plan](../phase-3-approvals/TWO_FARM_PILOT_READINESS_PLAN.md) | 2 |
| Enough to try training | 100 photos from 60 plants | At least 5 unrelated farms |
| Enough to trust a result | 300 plants | 10 farms in 3 districts, 2 or more kept only for testing |

## Calendar

| When | Do this | Finished when |
| --- | --- | --- |
| January to May 2027 (proposed) | Approvals and pilot preparation. Consent form, expert, laboratory, private folder and practice | All items under "Before the first visit" are done |
| After every approval, when a suitable crop is standing | Pilot on 2 farms | The [exit criteria](../phase-3-approvals/TWO_FARM_PILOT_READINESS_PLAN.md#when-the-pilot-is-finished) are met |
| June to July 2027 (proposed main season) | Sign up farms, record sowing dates, first visits | At least 5 unrelated farms have agreed |
| July to November 2027 (to be decided with a KVK) | Return visits, timed by days after sowing | Targets are met, or the shortfall is written down |
| After each visit | Run the check, then send photos to the expert | No photo waits more than 2 weeks |
| December 2027 | Settle disagreements, choose test farms, freeze version 1.0.0 | The tool reports `training_allowed: true` |

> **June and July alone may be too early.** This is the sowing season for rain-fed crops. By our own timing above, bud necrosis visits would fall from about mid-July to early September, target spot is worst from August to October, and grey mildew comes at flowering or later. Ask a KVK before fixing the season.

The normal rain-fed sowing window in Junagadh is the second week of June to the first week of July for both crops, according to its [district contingency plan](https://icar-crida.res.in/CP/Gujarat/JAU,Junagadh/GUJ3-Junagadh%203.2.2011.pdf) from 2011. Other districts and years differ, and we did not confirm the summer season dates. Ask the local KVK.

## Before the first visit

- [ ] The institution has approved the [consent form](FARMER_CONSENT_FORM.md) and its Gujarati text
- [ ] Every photographer has signed the [collector agreement](COLLECTOR_AGREEMENT.md)
- [ ] An expert has agreed in writing, and their credentials were checked
- [ ] A laboratory has agreed to test for bud necrosis, and has explained how to take and send samples
- [ ] The dataset folder exists outside Git, on an encrypted disk, with a backup
- [ ] Each collector has practised on 5 plants and passed the check

## Who does what

| Role | Tasks |
| --- | --- |
| Project lead | Approvals, budget, farm contacts, expert and laboratory agreements |
| Collector | Consent, photos, tables, daily check |
| Data keeper | Private folder, backup, withdrawals, blinded packages. The only person who holds the case key |
| Expert | Labels, second opinions, laboratory requests |

One person may hold several roles, with one exception: the expert must not be the collector or the data keeper.

## Groups for training and testing

Whole farms go into one group. Never split a farm.

1. All photos start as `unassigned`.
2. Farms with one owner, a shared boundary or shared seed get the same `farm_group_id`.
3. When at least 5 unrelated farm groups exist, run `split`. It puts about 20% of the groups in testing (at least 2) and about 15% in validation.
4. Review the proposal, then copy it into the dataset. A farm in the test group never moves out.
5. Similar photos in different groups are an error. Someone must look at both and record a decision.

If fewer than 5 groups exist, use the photos for testing only.

The [older kit](../../ai-audit/e6-field-validation/collection/README.md) puts every farm in `field_holdout`, because it was made only for testing. That is still right for farms whose owner allows testing only.

## What must not happen

- No photo without consent. No names, phone numbers, faces or exact locations.
- No treatment advice to the farmer during a visit. Refer them to the KVK.
- No photos from the internet, and no invented rows.
- No training until the check reports `training_allowed: true`, and never a change to V1 or V2.
