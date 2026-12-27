# 04. Keeping training and testing apart

For the AI team, the data keeper and reviewers. 26 December 2026. Proposed protocol, not in force.

> **A whole source belongs to one part, forever.** The present data cannot provide a locked test, so a trustworthy test needs new photos.

## What counts as one source

Photos stay together if they share **any** of these:

1. farm group (owner, seed or boundary)
2. photographer and phone on the same day
3. original dataset
4. dataset authors
5. a near copy

If A belongs with B, and B with C, all three stay together. A program should build these groups. People then check the borderline pairs.

## The parts

| Part | Used for | May be looked at? | Contents |
| --- | --- | --- | --- |
| **Training** | Learning | Yes | Sources with permission for training |
| **Tuning** | Choosing the model, settings and limits | Yes | Other farms and at least 1 other district |
| **Development test** | Finding mistakes while building | Yes, results give no claim | Other farms and at least 1 other district |
| **Locked test** | One final decision | **No** | See below |

### The locked test

| Set | Withheld until the end | Photos for each crop, minimum |
| --- | --- | --- |
| **L1. New places** | 30 farm groups in 3 new districts | 300 main photos |
| **L2. New phones** | 10 phone models never used in the other parts | 300, same plants as L1 |
| **L3. New photographers** | 30 farmers, own photos without instructions | 300, same plants as L1 |
| **L4. Difficult photos** | 8 kinds, same farms as L1 | 8 × 90 |
| **L5. Refuse: other crops** | 60 new fields, half with look-alikes | 600, shared |
| **L6. Refuse: non-plants** | 60 new places | 600, shared |

- **L1 to L4 use the same plants on purpose.** This shows what the phone or the photographer changes, at the lowest cost. They are therefore *not* independent confirmations of each other. Nothing in them is shared with training, tuning or development.
- L1's phones may be models that also occur in training. L2's may not.
- **The source-independent test** is L1 and L3 together: new places and other people. If another institution can one day share its own collection, it becomes a further locked set, L7.

## Rules

| # | Rule |
| --- | --- |
| 1 | A source is in one part only. The program refuses a dataset that breaks this |
| 2 | Parts are assigned by farm **before** any model sees the photos, by a fixed random number |
| 3 | The data keeper stores the locked test. The people who train have no access. If one person must do both, an outside person keeps the key |
| 4 | Before opening it, freeze the model, code, limits and this protocol, and record their hashes |
| 5 | The data keeper runs the test **once** for one candidate, and publishes every result, also a bad one |
| 6 | If anyone changes the model after seeing a locked result, that set becomes a development test. A new claim needs a **new** locked test |
| 7 | A locked source never moves into training after its result is known |
| 8 | A replacement source needs its own record: origin, date, permission, who chose it, and why |
| 9 | Choose one candidate before the test. Testing five and reporting the best is not allowed |
| 10 | A withdrawn permission removes the photos. Report how many remain, and whether the numbers in 05 are still reached |

## What the present sources can do

| Source | Best possible use now | Why not locked |
| --- | --- | --- |
| SAR-CLD, 10361 with Mendeley chilli, tomato rnbsw72zb5, wheat th422bg4yd | Training | Already used |
| Ripon, 1720, tomato rv3kxfv47y, wheat wgd66f8n6h | Tuning | Already used |
| AgML, Kenya, Kaggle chilli with PlantDoc | Development test | Results are known and led to this plan |
| – | **Locked test** | **None available** |

This is an **example for research practice only**. It keeps the linked sources together: 10361 with the Mendeley chilli set (same authors), and Kaggle with PlantDoc (shared picture).

Even this example is weak:

- One source for each crop in training and one in tuning. "Works on another source" would rest on a single case.
- Cotton in training would come from one phone.
- No real non-plants exist.
- Tuning would again have white paper only for cotton.
- The rights to these sources are unresolved for anything but research.

**So the present data do not support a valid independent test, for either crop.** A second use is still possible: train on all sources but one, test on the one left out, and repeat. This gives an early warning, not a claim. It needs permission to train.

## Checks against shortcuts

Run these on the development test first, then report them for the locked test.

| Check | How | Worrying result |
| --- | --- | --- |
| Background only | Cover the plant and ask for the crop | Better than guessing |
| Same leaf, other background | Kinds 6 and 7 against the main photo | Answer changes in more than 5 of 100 plants |
| Same plant, other phone | L2 against L1 | Same |
| Healthy against sick | Same farms | More than 5 points difference in acceptance |
| Sure but wrong | Share of wrong answers among the surest ones | Any pattern in one source |

The 5-point limits are project choices for further study, not pass limits. Outlines around the plant must be drawn by people.

## Who decides which crop it is

Naming a crop is easier than naming a disease, but it still needs evidence.

| Level | Meaning | Good enough for |
| --- | --- | --- |
| **Collector** | The person who took the photo wrote it down | Nothing alone |
| **Publisher** | A dataset says so. **Not an expert check** | Practice research only |
| **Agreed** | Two trained people named the crop separately, **and** it fits the field record (what the farmer sowed, whole-plant photo) | Training, tuning, testing of clear crops |
| **Expert** | An agronomist or botanist with checked credentials confirmed it, with a signed record | Look-alike plants and disputes. Required for every locked look-alike |
| **Laboratory** | A test named the **disease** | Not needed for the crop |
| **Uncertain** | No agreement, or not visible | Never counted as right or wrong |

All present photos are at the level **publisher**. None is agreed, expert or laboratory.

### Process

1. The collector records the crop from the field and the farmer, not from the photo.
2. Two reviewers name the crop from the photo. They see no collector's label, no model result, no farm and no answer of the other.
3. They choose cotton, groundnut, other (which?), no plant, two crops, or "cannot tell". They also mark whether the photo is good enough.
4. If both agree with the field record, the level is **agreed**.
5. If not, an agronomist decides, or the label becomes **uncertain**. All answers are kept.
6. For control, the agronomist also checks a random 1 in 10 of the agreed locked photos. If even one is wrong, all locked labels are checked again. About 30 photos for each crop cannot prove that the labels are perfect, only warn of larger problems.

| Question | Rule |
| --- | --- |
| Crop is known from the field, but reviewers cannot see it in the photo | Keep it and mark it "not visible". "Uncertain" is then the right answer. Report these apart, **with their number**, so nobody can hide failures there |
| When is a photo left out? | No permission, damaged file, private details, or wrong plant. Never because the model failed on it. The number and reason are reported |
| May a label be corrected? | Yes, before the test is opened. Keep the old label, name, date and reason, and give the dataset a new version number |
| Correction after the test? | Report both results. The first one stays the official one |
| Do reviewers see the model's answer? | No. The present blinded packages already work this way |

Report how often the two reviewers agreed, with Cohen's kappa, for each crop.

## So that others can repeat it

- Dataset version, list of photo hashes, and part of each source
- Hashes of model, code, settings and limits, recorded before opening
- One result row for each photo, with photo code, source, group and answer
- Fixed random numbers, software versions and computer
- The analysis program, written and tested **before** opening, with made-up data
- Two lists: everything that was planned, and everything that was changed later
