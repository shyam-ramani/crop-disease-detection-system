# Phase 7 — Known limitations

For: the project team and reviewers. Date: 26 December 2026.

**The engine cannot say how high the risk of a disease is. This is a limit of the evidence, not a fault of the software.**

## Evidence

- No risk level for any of the 38 entries. Five can be compared, 33 cannot.
- The five rules use one or two values. Real disease also depends on the agent, the variety, rain, crop stage and time.
- No rule has a stated duration. "Long" and "frequent" are not numbers.
- No number was measured in Gujarat. The evidence covers India including Gujarat, which is not proof for a district such as Vadodara.
- No expert has approved a rule.
- For root rot the sources disagree about moisture, and a national source rates the disease as minor in the zone.
- Most leaf diseases that the photo model knows have no rule. Of its classes, only cotton bacterial blight has one.

## Data

- Only the newest reading counts. There is no history.
- Rain is not measured, although many sources name it.
- Leaf wetness, soil moisture and light have no effect on any result today.
- All limits of Phase 6 hold here too: calibration is believed as sent, and freshness limits are engineering defaults.

## Use

- **A match is not a warning, and no match is not an all-clear.** Values just outside a range are not safer.
- `assessment_status` hides differences between diseases. Read each disease.
- A disease ID in the answer is not a finding.
- Must not be shown to farmers, start an alarm, change a photo result, choose a product or start a machine.

## Software

- Only cotton, groundnut and Gujarat. Texts are in English.
- The classes for the 33 entries were given by hand. Tests find obvious mistakes, but an expert should check them.
- No login. Tested on Windows only.

## What would be needed for a real risk level

1. Sources with complete conditions, including hours, checked by a plant pathologist.
2. At least one season of stored readings from calibrated sensors in Gujarat, together with disease records from the same fields.
3. A method chosen before looking at the results, and a test on fields that were not used to build it.
4. Approval by an expert of the rule, the levels and the texts.
