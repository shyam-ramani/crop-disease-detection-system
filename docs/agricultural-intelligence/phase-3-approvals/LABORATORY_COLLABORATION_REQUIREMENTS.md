# Laboratory collaboration requirements

For a plant disease laboratory that may work with us, and for the project lead. **Draft. No laboratory has been contacted or has agreed.**

## What we need

We want to know whether groundnut plants with suspected **bud necrosis** really have it. A photo cannot show this, because other viruses look similar. Without a laboratory, we will not label any photo as confirmed bud necrosis.

**Please note:** this is a research project. It may become a commercial product in the future. That has not been decided or approved. Please tell us if this changes your price, your terms or your answer.

| Stage | Plants to test (proposal) |
| --- | --- |
| Pilot | Up to 10 suspected plants, and a few healthy ones if the laboratory advises it |
| Main season | To be decided with the laboratory, after the pilot |

Other labels that need a laboratory are cotton leaf curl disease, tobacco streak virus, fungal boll rot, and groundnut rosette, stem necrosis, clump, mottle, web blotch and aflatoxin. Please tell us which of these you can test.

## What counts as confirmed

All of these must be true:

1. The report names the disease or virus. "Virus present" is not enough.
2. It is for the same plant that was photographed, on the same visit.
3. The laboratory accepted the sample's condition.
4. The report states the method, and says that the test's own controls worked.
5. A named, authorised person signed it.

- A negative result does not prove the plant is healthy. The label becomes `unknown_unresolved` until an expert decides.
- If two results differ, an expert decides, and both results are kept.

ICRISAT's [groundnut disease guide](https://oar.icrisat.org/1227/4/IBE36_Full_screen%20%282%29.pdf) says most virus diseases need laboratory tests. **We do not choose the method.** We need the laboratory's advice on a test that can separate bud necrosis from similar viruses.

## Samples

**The laboratory's written instructions decide how samples are taken, packed and sent.** We will take none before we have them. Until then we know only the guide's general advice: collect early, dig up whole plants, take more than one with a range of symptoms, keep them fresh, keep soil off the leaves, and note the field's history.

### Questions for the laboratory

| Question | Answer |
| --- | --- |
| Which tests can you do for bud necrosis? Which similar viruses can they separate? | |
| Which plant part do you need, how much, and at what stage? | |
| How should we pack, label, cool and send it? How quickly must it arrive? | |
| When would you reject a sample? | |
| Do you need healthy plants for comparison? | |
| Do you repeat a test, or keep part of the sample? For how long? | |
| How long does a result take, and what does it cost? | |
| How do you check quality? Are you accredited for this test? | |
| Do you need a permit to receive or move diseased plants? | |
| How do you destroy samples afterwards? | |
| May we use your results for research? For training a model? | |
| May we use them to develop a product? In a product that is sold? | |
| Should we name you, or must we not? | |

## Chain of custody

This is the written record of who held a sample at every step. **Draft: the laboratory and a plant pathologist must approve it.**

| Step | Who | What is recorded in `lab_samples.csv` |
| --- | --- | --- |
| 1. Farmer agrees | Collector | Consent form signed, and a spoken yes for this sample |
| 2. Photos first, then the sample | Collector | Plant, visit, part, date, collector, suspected disease |
| 3. Label the packet | Collector | Sample code only, such as `LAB_GJ_001`. No farmer name |
| 4. Store it | Collector | How it was kept |
| 5. Hand it over | Collector | Date and person |
| 6. Receive it | Laboratory | Date and condition |
| 7. Test and report | Laboratory | Method, controls, result, date and report number |
| 8. Enter the result | Data keeper | Checked against the signed report by a second person |

The [template](../field-collection/templates/LAB_SAMPLES_TEMPLATE.csv) holds these columns. The checking tool refuses a result if a handover is missing, the dates are out of order, or the plant does not match.

**Keep the laboratory unbiased.** Send the sample code, crop, date and field history. Ask the laboratory whether it also wants to know the suspected disease. Never send a model result.

## What a written agreement should cover

- [ ] Tests, price, time and number of samples
- [ ] Sample instructions and reasons for rejection
- [ ] Contents of a report, and who signs it
- [ ] Ownership and permitted use of results: research, training, developing a product, selling a product, publishing. Each is stated separately
- [ ] Privacy. The laboratory gets codes, never farmer names
- [ ] Safe storage and destruction of samples
- [ ] Who tells the farmer or the authorities about an important finding, and when
- [ ] Contact people, and how either side can stop

## Decisions still needed

| Decision | Who |
| --- | --- |
| Choose and approach a laboratory | Project lead, with the institution |
| Budget for tests and transport | Project lead |
| Approve the sample method and this custody record | Laboratory and plant pathologist |
| Is a permit needed to move diseased plants? | Laboratory or agriculture department |
