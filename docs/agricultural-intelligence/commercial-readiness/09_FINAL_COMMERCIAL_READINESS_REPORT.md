# 09. Final report on commercial readiness

For the project lead. 26 December 2026. This report is not legal advice.

> **The commercial track is not ready to begin.** No dataset, starting weight or model is approved for commercial use. V1, V2 and all experiments stay in research.
>
> The history of every model is now known. The rules, the pipeline design and the list of open questions are ready for review.

## Main findings

| # | Finding | Kind of evidence | Confidence |
| --- | --- | --- | --- |
| 1 | All 16 trained models began with ImageNet weights. The 12 EfficientNet models still contain exact, unchanged parts of them | Verified by comparing the files | High |
| 2 | The author of the EfficientNet weights says to assume that ImageNet's terms apply, and to seek legal advice for commercial use | Verified on the [author's page](https://github.com/huggingface/pytorch-image-models#licenses) | High |
| 3 | About 35% of the disease training photos in V1 and V2 come from two datasets whose articles say non-commercial, while their dataset pages say CC BY 4.0 | Verified | High that they disagree. Who is right: unresolved |
| 4 | **New:** the chilli and tomato photos in the V2 crop check have the same conflict. With finding 3, that is 39% of its training photos | Verified | High |
| 5 | A further 16% of the crop check's photos are from PlantDoc, which was collected from the web | Verified in the authors' paper | High. Rights: unresolved |
| 6 | Two datasets show no licence conflict: SAR-CLD-2024 (cotton) and 22p2vcbxfk (groundnut) | Verified | High for the statement. No legal review |
| 7 | With only those two, six disease classes would have no photos | From the repository | High |
| 8 | The five uses are separate in the Phase 3 forms, but the field data checker stores only the farmer's commercial answer | Verified | High |
| 9 | No Gujarat field photo or field test exists | From the repository | High |

Retraining V1 or V2 would not remove findings 1 to 5.

## What we counted

| Item | Count |
| --- | --- |
| Image datasets audited | 16: 12 used in V1 or V2, 1 only in a blocked experiment, 3 never trained on |
| Starting-weight files audited | 3, all trained on ImageNet |
| Trained models audited | 16 different models in 19 files, plus 3 files of computed numbers |
| Datasets approved for commercial use | **0** |
| Datasets with conflicting licence statements | 5 |
| Readiness conditions | 34: 5 met, 5 partly met, 24 not met |

## Licence questions

**Settled facts**

- What each of the 15 Mendeley, GitHub, Kaggle and Zenodo records says about its licence, and what the articles we found say.
- The non-commercial statement for t9hgvk2h9p is in the authors' own article, not only in a copy.
- The EfficientNet starting weights came from the `timm` project.
- SAR-CLD-2024 and 22p2vcbxfk carry the same licence on the dataset and in the article.

**Not settled**

- Which licence governs the photos when two statements disagree.
- What ImageNet's agreement says. Its page did not open.
- Whether ImageNet's terms bind people who use, or fine-tune, weights trained on it.
- Who owns the PlantDoc photos.
- Whether each Wikimedia photo is still under the recorded licence.
- Whether a trained model counts as a changed version of its photos.
- Who owns the project's code, which has no stated licence.

The full lists are in the [inventory](01_COMMERCIAL_DATASET_INVENTORY.md#open-questions), the [weights audit](03_PRETRAINED_WEIGHT_LICENCE_AUDIT.md#legal-questions) and the [gap register](07_PERMISSION_AND_LEGAL_GAP_REGISTER.md#questions-for-a-lawyer).

## Assumptions we made

1. A trained model carries the limits of its photos and starting weights.
2. When two licence statements disagree, the stricter one counts until the authors answer.
3. An unknown answer means no.
4. V1 used the training list that is now in the repository. Counts and class weights match, but no hash was saved at the time.

## Blockers, in order

| # | Blocker | Who can remove it | How |
| --- | --- | --- | --- |
| 1 | No approval for product development | Project lead, institution | Separate written decision |
| 2 | No lawyer has reviewed the questions | Project lead | Appoint one and share this folder |
| 3 | No approved starting weights | Lawyer, project lead | One of the [four options](03_PRETRAINED_WEIGHT_LICENCE_AUDIT.md#options-for-a-future-commercial-model) |
| 4 | Dataset conflicts | Authors, after the project lead allows contact | Written answers |
| 5 | No approved data | Lawyer, data keeper, project lead | [Acceptance policy](04_COMMERCIAL_DATA_ACCEPTANCE_POLICY.md) |
| 6 | No Gujarat photos with commercial permission | Institution, then farmers | Approved forms first |
| 7 | No independent field test | Experts, institution | After the pilot |
| 8 | Pipeline exists only on paper | Member 1, Member 2 | After blockers 1 and 2 |

## Suggested next steps

None of these has started.

1. Project lead reads this report and the [checklist](08_COMMERCIAL_READINESS_CHECKLIST.md).
2. Project lead decides whether to appoint a lawyer. The first questions should be L1, L3 and W1 to W3, because the answers affect everything else.
3. Project lead decides whether the dataset authors may be contacted.
4. A person opens the three missing pages and saves dated copies.
5. Member 1 adds fields for expert, photographer, laboratory and institution permission to the field tool, if approved.

Research can continue in the meantime.

## Checks at the end

Run on 26 December 2026.

| Check | Result |
| --- | --- |
| Weights and settings against the hashes saved earlier | 23 of 23 identical |
| Model files against the backup | 32 of 32 identical |
| Machine learning tests | 227 passed |
| AI service tests | 152 passed, 2 skipped |
| Backend tests | 127 passed |
| App tests | 7 passed |
| Knowledge base check | 38 entries, 67 sources, 0 errors |
| Example record and policy results in document 04 | Reproduced by a throwaway script |

These tests show that existing work still behaves as before. **They say nothing about legal permission or accuracy in the field.** The pipeline has no tests, because it was not built.

## What was not done

No model was trained. No dataset was downloaded. Nobody was contacted. No existing file was changed, and nothing was committed, pushed or released. Only the nine documents in this folder were added.

## The nine documents

| # | Document |
| --- | --- |
| 01 | [Dataset inventory](01_COMMERCIAL_DATASET_INVENTORY.md) |
| 02 | [What the models learned from](02_V1_V2_TRAINING_LINEAGE_AUDIT.md) |
| 03 | [Starting weights](03_PRETRAINED_WEIGHT_LICENCE_AUDIT.md) |
| 04 | [Acceptance policy](04_COMMERCIAL_DATA_ACCEPTANCE_POLICY.md) |
| 05 | [Research and commercial separation](05_RESEARCH_VS_COMMERCIAL_MODEL_SEPARATION.md) |
| 06 | [Pipeline design](06_COMMERCIAL_TRAINING_PIPELINE_DESIGN.md) |
| 07 | [Gap register](07_PERMISSION_AND_LEGAL_GAP_REGISTER.md) |
| 08 | [Checklist](08_COMMERCIAL_READINESS_CHECKLIST.md) |
| 09 | This report |
