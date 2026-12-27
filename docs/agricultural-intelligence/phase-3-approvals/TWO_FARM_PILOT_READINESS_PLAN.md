# Two-farm pilot readiness plan

For the project lead and collectors. **Not ready to start. No farm has been approached.** No visit or photo is allowed until every item in the first list is done.

The pilot tests the process on 2 farms, with about 10 plants on each. It is too small to measure accuracy, and its photos will not train a model or help to build a product. The project may become commercial in the future, but **the pilot is research only**.

## Must be done first

| Item | Who | Status |
| --- | --- | --- |
| Written institutional approval | Project lead | Not requested |
| Approved consent form, in English and Gujarati | Institution, lawyer, fluent speaker | Draft |
| Legal answers on [retention and research](DATA_PROTECTION_REQUIREMENTS.md#questions-for-a-lawyer) | Lawyer | Open |
| Approval of the words about possible commercial use | Institution, lawyer | Draft |
| Permission to look for farmers | Project lead | Not given |
| Two experts, with checked credentials | Project lead | Not found |
| Blinded trial with the 20 public photos finished | Experts, data keeper | Ready to send |
| Laboratory agreement and sample instructions, if bud necrosis samples will be taken | Laboratory | Not found |
| Encrypted private folder, separate form storage, access log and tested backup | Data keeper | Not set up |
| Collector agreement signed, and practice finished | Collectors | Draft |
| Named contact for withdrawal, complaints and incidents | Project lead | Not named |

For the practice, use 5 plants on the institution's own land, with its permission. Delete these photos afterwards.

## Timing

| When | What |
| --- | --- |
| January to May 2027 | Approvals and preparation. Send requests in January, because replies may take weeks |
| Pilot visits | After all approvals, and only when the crop is standing and at a useful stage |
| June to July 2027 | Proposed main season. Start only if the pilot has passed |

> **Question for the KVK.** June and July are the sowing season for rain-fed cotton and groundnut. Our plan expects bud necrosis visits at about 30 and 60 days after sowing, and grey mildew at flowering or later. Is a summer crop standing before June, so that the pilot can finish first? Should the main season run until November?

If no suitable crop is standing before June, the pilot becomes the first part of the main season, and other farms wait until it has passed.

## Finding two farmers

**Start only with the project lead's written permission.** Ask a KVK or agriculture officer to introduce us.

| Requirement | Why |
| --- | --- |
| An adult who owns or works the land | Only this person can agree |
| One farm with cotton, one with groundnut, or both crops on each | Tests both crops |
| Different owners, no shared boundary or seed | Keeps the farms independent |
| Healthy and sick plants present | Tests both kinds of photo |
| Can be visited twice | Tests the plant codes |
| Free to refuse | Do not choose family, employees or anyone who may feel unable to say no |

- Say clearly that there is no payment, diagnosis or spray advice, unless the institution decides otherwise.
- Do not write down details of a farmer who says no. Record only the number of refusals.

## Consent

- Read the approved Gujarati form aloud. Leave time for questions, and leave a copy.
- Say clearly that this is research, that a product may be sold one day, and that nobody has approved one. Do not promise money or a product.
- Ask about each of the five boxes separately. Do not advise the farmer which to tick. Say that research alone is enough.
- No signature, no photos. If box 1 is empty, take no photos.
- For a plant sample or digging, ask again on the day.
- Check consent again at the start of the second visit.

## Visit checklist

**Before leaving**

- [ ] Approved form, 2 copies for each farmer, and collector's code
- [ ] Phone charged, location off, JPEG on, enough space, clock correct
- [ ] Plant tags, pen, ruler, blank paper tables and a clean cloth for the lens
- [ ] Second collector told where you are going

**At the farm**

- [ ] Consent signed, and copy given
- [ ] Sowing date, variety and recent sprays recorded
- [ ] About 10 plants chosen, at least 5 m apart: about 5 sick and 5 healthy
- [ ] Every plant tagged and coded before its photos
- [ ] Photos checked at the plant
- [ ] No people, houses, documents or number plates
- [ ] No diagnosis or spray advice given
- [ ] Rubbish and tags removed, unless the farmer agrees that tags may stay

**The same day**

- [ ] Photos copied by cable, never by a chat app
- [ ] Tables filled in, and fingerprints recorded
- [ ] Check run. Every error is explained
- [ ] Backup made, then photos deleted from the phone
- [ ] Signed form put in its separate place

## Photos

Follow the [collection guide](../field-collection/README.md#photos-for-each-plant): leaf upper side, the same leaf's lower side, close-up, whole plant, and another part if affected. At most 6 for each plant on one visit. That is about 60 for each farm.

| Quality check | Limit | If it fails |
| --- | --- | --- |
| Opens, and is JPEG or PNG | Required | Take it again |
| Size | At least 224 pixels on each side | Take it again |
| Leaf in focus and mostly in the frame | Collector looks | Take it again before leaving |
| Very blurred, dark or bright | Tool warns | A person decides, and records it |
| Private detail visible | Collector looks | Delete it at once |

## Records

| What | Where |
| --- | --- |
| Farm, consent and permissions | `farm_registry.csv` |
| Photo, plant, visit, stage, variety, sprays, severity | `image_metadata.csv` |
| Sample and every handover | `lab_samples.csv` |
| Unknown problems | `unknown_cases.csv` |

Every column is explained in the [specification](../field-collection/DATASET_METADATA_SPECIFICATION.md). All pilot photos stay `unassigned`, so they cannot be used for training.

## Expert review

1. The data keeper makes a blinded package. Experts never see the collector's guess or a model result.
2. For the pilot, both experts should review **all** plants, not only 1 in 5.
3. Bud necrosis stays "suspected" until the laboratory report arrives.
4. Disagreements are kept with both reasons. See the [workflow](../expert-validation/EXPERT_VALIDATION_WORKFLOW.md).

Normally the tool gives the second expert 1 plant in 5. For the pilot, add `--second-review-of-all` to the `blind` command.

## Privacy

- Names stay on the form. Tables hold district, taluka and a village code.
- Location is off. The tool warns if a photo holds GPS data.
- Only the data keeper and project lead can match a code to a person.
- If a phone or form is lost, tell the project lead the same day. The project lead decides with the institution who must be told.
- Practise one withdrawal: delete a farm's **test copy**, its backup and its package, and measure how long it takes.

## When the pilot is finished

**All of these must be true before the main season:**

- [ ] 2 farms visited, with about 10 plants each, or the shortfall explained
- [ ] Every photo has valid consent. None was taken before the signature
- [ ] The check reports 0 errors, and someone has read all warnings
- [ ] No face, name, exact location or other private detail in any photo or table
- [ ] At least 90% of photos are usable
- [ ] Both experts reviewed the plants, and every disagreement is recorded
- [ ] Every laboratory sample can be followed from plant to report, if samples were taken
- [ ] The withdrawal practice worked in every copy
- [ ] Farmers' and collectors' comments were written down, and the forms improved
- [ ] The project lead and the institution agreed in writing to continue

The 90% figure is a project target, not a published standard.

**Stop at once if** consent is in doubt, private data leaks, a farmer complains, a crop is harmed, or a collector gave spray advice. Tell the project lead, and continue only with their written permission.
