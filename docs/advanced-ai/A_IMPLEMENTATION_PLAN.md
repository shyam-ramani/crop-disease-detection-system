# Advanced AI: implementation plan

For: the project lead, Member 1 and Member 2. Date: 27 December 2026.

**Member 1 said yes to this plan on 27 December 2026. Member 2 and the project lead have not confirmed it here. What was built: [final report](FINAL_IMPLEMENTATION_REPORT.md).**

**Original proposal: Everything new is a separate module behind one new address that is off by default. V1, V2, their limits and all existing
answers stay as they are.** The reasons are in the [audit](A_AUDIT_REPORT.md).

## 1. Architecture

```
POST /v1/image-analyses        off by default: ENABLE_ADVANCED_ANALYSIS=false

photo -> file checks -> photo type -> quality -> better copy (optional)
      -> crop check -> V1 disease result -> heat map -> several-disease check
      -> unknown check -> environment (if sent) -> second opinion
      -> verification rules -> final status, reasons, trace

POST /v1/observation-comparisons   two photos of one plant -> comparison status
```

| Rule | Meaning |
| --- | --- |
| Fixed order | Steps are ordinary functions with checked input and output. No step can call another one freely, so there are no loops |
| Only towards caution | A step can hold a result back. No step can turn a held-back result into `ACCEPTED` |
| Honest gaps | A step that is not available says `NOT_AVAILABLE` or `NOT_VALIDATED`. It never guesses |
| Trace | Each step records status, reason, version and time |
| Limits | One time limit for the whole request. No repeated tries of a model, because the same input gives the same answer |
| No language model | It would add cost, private data leaving the service and invented text, without a measured benefit |
| No storage | Photos stay in memory only |

Code goes to `ai-service/app/services/image_analysis/`, next to the existing engines, and tests to `ai-service/tests/`, as the project does it today.

## 2. Phases

| Phase | Will be built | What it will not claim |
| --- | --- | --- |
| B. Photo type and quality | Separate values for blur, light, contrast, noise, size and leaf-like area. Light and contrast correction as a copy. Comparison of both predictions | That a limit matches what people see as "poor". No sharpening that invents details |
| C. Crop check | One contract with "other", "uncertain" and "not checked". V2's check only as a research signal | That the crop is confirmed. `crop_identity_checked` stays `false` |
| D. Place and several diseases | Heat map with region, method, version and limits. Contract and evaluation tools for several diseases | Outlines or size of a spot. Several confirmed diseases |
| E. Unknown | Distance score for V1, measured on the known, unknown and other-crop photos. Nine separate categories. Record for a research case | A new disease |
| F. Second opinion | Old ResNet18 as second model, agreement, reasons, holding back | That agreement means "right" |
| G. Progress | Contract, matching of two photos, `COMPARISON_UNRELIABLE` as the normal answer in case of doubt | Recovery or worsening |
| H. Orchestrator | The chain above with trace and time limit | |
| I. Integration | Contract files, examples, error codes, handoff, speed, security and privacy review | Approval by Member 2 |

After each phase: own tests, full regression, checksums of the model files, one short report. New limits are measured, written down as proposals and
marked `NOT_APPROVED`.

## 3. Five answers we need

| # | Question | Our recommendation | If the answer is no |
| ---: | --- | --- | --- |
| 1 | May we add the new, separate address, off by default? | **Yes.** Existing callers notice nothing | The modules stay a library with tests |
| 2 | May the old ResNet18 (a V1 comparison model) be the second opinion inside this module? | **Yes, only to hold results back** | The interface is built, without a second model |
| 3 | May V2's crop check give a research signal here, while V2 itself stays off? | **Yes**, marked as not reliable | Crop check says "not checked" |
| 4 | May ImageNet weights be used to recognise dogs, vehicles and buildings? They are on this computer already, but cleared for research only. They know no people and no soil | **Research only, not in the service** | Photo type stays "unknown" |
| 5 | Who can supply test photos? | The team takes them itself: about 20 each of a dog, a vehicle, a building, soil and an object, and one leaf on several days. No people and no download needed | These cases stay `BLOCKED` |

Not proposed now: training of a new model, download of data, OpenCV, weather services, a language model.

## 4. Likely result at the end

**`PARTIALLY_IMPLEMENTED`.** All modules and contracts can be finished and tested. Photo type, crop check, several diseases and progress will remain
without proof until suitable photos and labels exist. Expert and project approval are still needed as well.
