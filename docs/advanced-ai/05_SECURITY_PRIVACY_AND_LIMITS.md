# Advanced AI: security, privacy and limits

For: Member 1, Member 2 and the project lead. Date: 27 December 2026.

**Safe enough for internal tests on one computer. Not ready for the internet or for farmers. This is a review by the developer, not an independent
security audit and not a legal opinion.**

## 1. Review

| Risk | Protection today | Open |
| --- | --- | --- |
| Harmful or huge files | The same checks as `/predict`: type, size, dimensions, damage | |
| Two photos in one request | Both together must stay within the service's request limit (10 MB) | The backend should keep 5 MB per photo |
| Too many requests | One analysis at a time, 12 seconds, own lock. `/predict` has its own | **No limit of requests per user.** The backend must limit them |
| Slowing down `/predict` | Separate locks | Both use the same processor. Not load tested |
| Exchanged model file | Checksum before loading, safe loading mode | |
| Harmful text in an observation | Fixed fields, unknown fields refused, input never repeated in errors | |
| Access without login | Off by default | **The AI service has no login.** It must stay inside the private network |
| Photo of another farmer | | The backend must check the owner |
| Private data in photos | Nothing is kept after the request. Uploads above 1 MB are in a temporary file until then. New pictures carry no camera data | A photo can show people or a house. Nobody detects this |
| Logs | No photos, file names, plant or farm numbers | |
| Research cases | `consent_status` is always `NOT_RECORDED` | Consent and storage are missing in the backend |
| Invented text by a language model | None is used | |

## 2. Known limits

1. **Accepted does not mean right.** 8 of 169 accepted names on photos from known sources were wrong.
2. **On new sources, almost nothing is accepted.** For groundnut from Kenya: nothing.
3. The crop signal rejects most real photos from new sources. It may never be shown as "this is not cotton".
4. "Unknown disease" can just as well be a known disease at a new place.
5. The second model comes from the same training photos as V1 and repeats many of its mistakes. **Agreement is no confirmation.**
6. The heat map shows what V1 used, not where the disease is.
7. Several diseases on one leaf are not recognised. If two likely classes use the same area, the answer only says so.
8. The comparison of photos measures colour, not disease. It was tested only with changes made by software.
9. People, animals, vehicles, buildings and soil are not recognised as such.
10. The limits are proposals (`NOT_APPROVED`). They come from old photos, not from Gujarat.

## 3. Decisions for the project lead

| # | Decision | Our recommendation |
| ---: | --- | --- |
| 1 | Keep the module as an internal research tool? | Yes, switched off by default |
| 2 | May it hold back results that farmers see? | **Not yet.** It would stop nearly every photo from a new place. First collect photos from Gujarat |
| 3 | Which share of right answers may be lost to stop wrong ones? | Decide with an expert, before the next measurement |
| 4 | Collect photos and labels for section 3 of the [data page](02_MODEL_CARDS_AND_DATA.md)? | Yes, together with the planned field work |
| 5 | Store plants, observations and research cases? | Only after the consent text and the time of storage are decided |
| 6 | Licences of the training photos | Still open. See the [earlier audit](../agricultural-intelligence/commercial-readiness) |

## 4. What experts must do

- Check labels of the photos, and mark all diseases on a leaf and their places.
- Say when a photo is good enough to judge.
- Judge pairs of photos of the same plant: better, worse, or not to be judged.
- Confirm or reject cases called "unknown disease".

No expert has done any of this. No signed approval exists.
