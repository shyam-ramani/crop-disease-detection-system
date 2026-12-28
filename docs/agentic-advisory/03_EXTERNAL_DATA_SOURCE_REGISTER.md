# Agentic advisory: outside sources

For: the team and the project lead. Date: 27 December 2026. All checks are from this day.

**Two free services are connected and gave real answers: Open-Meteo for weather and Europe PMC for papers. Both are off by default. No official Indian
service is connected yet.**

| Source | Access | Key, cost | Covers | State |
| --- | --- | --- | --- | --- |
| [Open-Meteo](https://open-meteo.com/en/terms) | Public API | None. Free for **non-commercial use only**, up to 10,000 calls a day. Data CC BY 4.0, must be named | Worldwide model values, not a weather station | **Connected**, tested live |
| [India Meteorological Department](https://api.imd.gov.in/) | API with registration and login. Its [reference](https://api.imd.gov.in/public/api_reference.html) lists district warnings and rain | Conditions not known without an account | India, by district | **Blocked:** somebody has to register |
| [Europe PMC](https://europepmc.org/RestfulWebService) | Public API | None. The page with the terms refused our request, so they are not confirmed | Papers in life science | **Connected**, tested live |
| [Soil Health Card](https://soilhealth.dac.gov.in/) | Website | No public API description was found | India, by farm | **Not connected.** The farmer's card values can be sent by the backend |
| [SoilGrids](https://rest.isric.org/) | Public API, answered | None | Worldwide estimate | **Not used.** An estimate must not look like a test of the farm |
| [ICAR](https://icar.org.in/), [CICR](https://cicr.org.in/) | Websites open | None | India | Documents already read are in the knowledge base |
| ICAR-DGR, `dgr.icar.gov.in` | The name could not be found on this day | None | India, groundnut | Documents read earlier stay in use. Links count as not reached |
| [JAU](https://www.jau.in/), [AAU](https://aau.in/), [NAU](https://nau.in/) | Websites open. JAU only with `www` | None | Gujarat | No API found. New documents need a person to read them |
| [Plant protection directorate](https://ppqs.gov.in/) | Website opens | None | India, product labels | Not used: products are never named |
| GeoNames, through Open-Meteo | Public API | None. CC BY 4.0 | Position of 33 district towns | Stored once, rounded to 0.1 degree |

The 67 documents behind the steps are in [sources.json](../../ml/knowledge_base/sources/sources.json).

## Known limits

- A weather value is a model value for the main town of a district. A field can be 50 km away.
- Open-Meteo gives no official warnings. The answer says so.
- The newer district Vav-Tharad has no position in the list, so it gets no weather.
- A page that opens may have new content. The link check does not compare the text.
- Official papers name both 2 and 3 years as the cycle of a Soil Health Card. We found this in search results only. The limit in the code is 3 years, and an
  expert has to confirm it.
