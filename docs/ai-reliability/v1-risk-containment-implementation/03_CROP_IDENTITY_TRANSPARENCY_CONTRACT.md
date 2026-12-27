# 03. The field `crop_identity_checked`

For Member 2 and the AI team. 26 December 2026.

> **`crop_identity_checked: false` means: nobody has verified that the photo shows the selected crop.** It is always false. It is not a warning about one photo, and it is not a crop check.

## Meaning

| It says | It does not say |
| --- | --- |
| The photo could show another plant, or no plant | That the photo is wrong |
| The disease name is valid only *if* the photo shows the crop | That the crop was checked and failed |
| The farmer's choice was believed | That the farmer chose wrongly |

**These never make it true:** the farmer's choice, a crop record, a farm, a high confidence, the predicted disease, the file name, photo data, or V2's crop check, which failed its trial.

The answer type allows only `false`. It may change only together with a crop check that has passed an independent test, as described in the [plan](../generalizable-crop-check/08_FINAL_GENERALISED_CROP_CHECK_PLAN.md).

## Where it appears

| Answer | Field |
| --- | --- |
| V1: accepted, uncertain, poor photo, rosette | `false` |
| V2, off: accepted, every rejection, internal error | `false` |
| **Error answers** `4xx` and `5xx`, also refused files | **Not present** |

Error answers have their own format with `success`, `error` and `error_code`, plus `detail` for `422`. They contain no prediction. **Treat a missing field as "not checked".**

## The field beside it

| `prediction_status` | `do_not_rely_on_prediction` | Name may be shown? |
| --- | --- | --- |
| `ACCEPTED` | false | Yes |
| `LOW_CONFIDENCE`, `AMBIGUOUS`, `REVIEW_REQUIRED`, `UNKNOWN` | **true** | **No** |
| Empty (V2 internal error) | **true** | **No** |

**`false` is not a promise.** A tomato leaf sent as groundnut is still accepted as "healthy" with 0.89. The answer then holds `do_not_rely_on_prediction: false` *and* `crop_identity_checked: false`. Both must be read together.

## Example: accepted

```json
{
  "prediction_status": "ACCEPTED",
  "displayable_class": "rust",
  "crop_identity_checked": false,
  "do_not_rely_on_prediction": false,
  "low_confidence": false,
  "confidence": 0.9985,
  "advisory_message": null
}
```

The example is shortened. The full contract is in [document 67](../../ai-audit/67_FASTAPI_API_CONTRACT.md).
