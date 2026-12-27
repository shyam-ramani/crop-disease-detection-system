# 02. What a crop check must do, and how it can fail

For the AI team, the project lead and Member 2. 26 December 2026. This is a proposal. Nothing is built.

> **The check must be allowed to say "I am not sure".** Forcing every photo into cotton, groundnut or other is how a real groundnut leaf became "cotton".

## The task

The check answers one question: **does this photo show enough of a cotton or groundnut plant to go on?**

It says nothing about diseases. "Cotton" does not mean healthy, and "not recognised" does not mean that the plant is sick, healthy or another crop.

## The five results

| Result | When | Disease model runs? |
| --- | --- | --- |
| **Cotton** | Clear cotton plant parts | Yes, if the farmer chose cotton |
| **Groundnut** | Clear groundnut plant parts | Yes, if the farmer chose groundnut |
| **Other crop** | Clearly a different plant | No |
| **Non-plant** | No plant to judge | No |
| **Uncertain** | Anything else: unfamiliar style, poor view, two crops, weak evidence | No |

### Why "uncertain" is safer

| Without it | With it |
| --- | --- |
| An unfamiliar photo gets the least wrong class | The check can ask for a better photo |
| A farmer reads "this is not cotton" about cotton | The farmer reads "we could not recognise the crop" |
| Mistakes look like sure answers | We can count how often the check does not know |

"Uncertain" is not free. A check that always says "uncertain" would be safe and useless. So it counts as **not accepted** in the [limits](05_ACCEPTANCE_LIMITS_AND_SAMPLE_SIZE.md).

It is not enough on its own either. **V2 already has it**, but only for a close race between two classes. In half of the Kenyan rejections (307 of 616), V2 was very sure and wrong. A future check must also notice that a photo is unlike everything it has learned.

## Situations

| Situation | Wanted result | Evidence today |
| --- | --- | --- |
| Single leaf on a plain sheet | Cotton or groundnut | **Fails for groundnut** |
| Leaf on the plant, close | Cotton or groundnut | Works for known sources |
| Leaf small in a field photo | Cotton or groundnut, else uncertain | **Fails for AgML cotton** |
| Several leaves, whole plant | Cotton or groundnut | Weak: 7 of 12 known-source groundnut failures |
| Field view, no clear leaf | Uncertain | Not tested |
| Close-up of a spot, leaf shape not visible | Uncertain, unless the crop is really visible | Not tested |
| Healthy or sick leaf | Same result for both | New cotton: healthy 8 of 18 rejected, sick 86 of 105 |
| Growth stages and varieties | Same result | Unknown, never recorded |
| Soil and field background | Same result as on other backgrounds | Doubtful |
| Hand holding the leaf | Cotton or groundnut | Works for 10361 |
| Tool or person beside the plant | Judge the plant | Not tested |
| Only tools, people or animals | Non-plant | **Blocked**, no photos |
| Blurry or dark | Uncertain, with a request for a new photo | **Blocked**, no real photos |
| Shadow, reflection | Same result, else uncertain | Not tested |
| Partial or damaged leaf | Crop if visible, else uncertain | Not tested |
| Two crops in one photo | Uncertain | Not tested. The present model gives one answer for the whole photo |
| No identifiable plant | Non-plant or uncertain | Partly, with drawings only |

## Ways to fail

| Code | Failure | Harm | Seen? | Tested by |
| --- | --- | --- | --- | --- |
| F1 | Real crop rejected as another crop | Farmer is told something false and gets no help | **Yes**, 32 of 58 and 468 of 500 | Locked farms |
| F2 | Real crop "uncertain" too often | No help, lost trust | **Yes**, 13 of 58 | Locked farms |
| F3 | Groundnut accepted as cotton, or the reverse | Wrong disease name, perhaps a wrong spray | **Yes**, 71 of 616 | Wrong-crop test |
| F4 | Other plant accepted | Same as F3 | Rare, 9 of 2,362 | Other-crop set, look-alikes |
| F5 | Non-plant accepted | Nonsense diagnosis | Unknown | Real non-plants |
| F6 | Decision made from the background | Fails in every new place | Suspected | Background tests in [04](04_SOURCE_SEPARATED_EVALUATION_PROTOCOL.md#checks-against-shortcuts) |
| F7 | Decision depends on the phone | Some farmers are always refused | Unknown | Second phone, same plant |
| F8 | Sick plants rejected more than healthy ones | Those who need help get none | Suspected | Healthy and sick on the same farm |
| F9 | Certain stages or varieties fail | Tool fails for weeks each season | Unknown | Stage groups |
| F10 | Sure but wrong | "Uncertain" cannot help | **Yes**, 307 of 616 | Reliability of the scores |
| F11 | Poor photo accepted | Unreliable diagnosis | Unknown | Difficult photos |
| F12 | Good average hides one bad group | A region or phone is left behind | **Yes**, V2 looked excellent on its own test | Results for each group |

## What the farmer should see

This is a proposal for Member 2, not a change. A fluent speaker must write the Gujarati text.

| Situation | Message | Next step |
| --- | --- | --- |
| **Supported crop detected**, same as chosen | None. Go on | Disease model runs |
| **Supported crop detected**, not the chosen one | "This looks like groundnut. You chose cotton. Please check." | Farmer changes the crop or takes a new photo. No automatic switch |
| **Crop uncertain** | "We could not recognise the crop in this photo. Your crop may still be cotton." | Photo tips, then a new photo |
| Still uncertain after the second photo | "We cannot help with this photo." | Way to an expert or KVK. No disease name |
| **Image quality insufficient** | "The photo is too dark or not sharp." | One concrete tip, then a new photo |
| **Unsupported image** | "We could not find a cotton or groundnut leaf." | Example of a good photo |
| **Multiple crops detected** | "Please photograph one plant only." | New photo |

Rules for every message:

- **No disease name and no "healthy"** unless the crop was confirmed.
- **Never say "this is not cotton".** The check can be wrong, and the farmer knows the field.
- Always leave a way to go on or to reach a person.
- Record the reason in the logs, without personal data.

**Multiple crops:** a model that gives one answer for the whole photo cannot detect this reliably. Until something better is tested, such photos should end as "uncertain".

**Open decision for the project lead:** may the farmer insist after "uncertain"? We propose no, because the disease model is unreliable on photos that look unfamiliar.
