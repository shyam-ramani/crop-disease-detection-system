# Outside services: what can be used, and for what?

For: the project lead and both members. Date: 27 December 2026.

**All outside services are switched off by default. Open-Meteo and Europe PMC answered again today and are fine for research. Neither is ready for a commercial
product. The Indian weather service needs an account that somebody has to apply for.**

| Service | Works today | Research | Product |
| --- | --- | --- | --- |
| Open-Meteo, free | Yes | Yes | **No.** Free use is non-commercial only |
| Europe PMC | Yes | Yes, as a reading list for the expert | **Not decided.** Terms not confirmed |
| Pages of universities and institutes | Mostly | Yes | Permission needed for most texts |
| India Meteorological Department | Not connected | After registration | After registration and permission |
| Soil Health Card | Not connected | Values typed in by hand | No public interface found |
| Language model | Never called | Not needed | Not needed |

## 1. Open-Meteo

| Question | Answer |
| --- | --- |
| Address | `https://api.open-meteo.com/v1/forecast` |
| Data | Temperature, humidity, rain, wind, clouds now. Rain of the last 7 and next 3 days |
| Place | Main town of the district, rounded to 0.1 degree. A field can be 50 km away |
| Kind | Weather model, not a station. No official warnings |
| Time | Both the time of the value and the time of the request are in the answer. Older than 3 hours: not used |
| Missing value | Named as missing. A missing day of rain never counts as dry |
| Terms | [Non-commercial only](https://open-meteo.com/en/terms), under 10,000 calls a day, credit required |
| For a product | A paid plan of the provider or another service |

It is never used as proof of a disease and changes no step.

## 2. Europe PMC

| Question | Answer |
| --- | --- |
| Search | Crop and disease names in title or abstract, India, journal articles only. At most 5 papers |
| Read | Title, year, address and abstract. **Never the full paper** |
| Does a paper support a step? | **No.** This is not checked and not claimed. Each paper is marked `used_for_advice: false` |
| Relevance | Only words are compared. A paper can name the disease and still not fit |
| Terms | The page with the terms refused our request again. A person should read it |

## 3. Pages of universities and institutes

The program can test whether a page opens. It does not read the page and does not compare it with the step. Reading was done by the AI team
([evidence audit](13_AGRICULTURAL_EVIDENCE_AUDIT.md)). A new document must be read by a person before it can support a step.

## 4. India Meteorological Department

It offers district rain and warnings through [api.imd.gov.in](https://api.imd.gov.in/), after registration. We did not register and did not go around the login.

| Step | Who |
| --- | --- |
| 1. Decide that the project wants this service, and for which use | Project lead |
| 2. Register as an organisation with a contact person | Project lead |
| 3. Ask for the terms: commercial use, storage, credit, number of calls | Project lead |
| 4. Ask whether the server needs a fixed address. An older document of the service says so | Member 2 |
| 5. Put the key into the settings of the server, never into Git | Member 2 |
| 6. Write a connector for the existing interface and test it with recorded answers | Member 1 |

What an account costs and how long approval takes is not known to us.

## 5. Soil Health Card

We found the public [website](https://soilhealth.dac.gov.in/), but no public description of an interface for other programs. So there is **no connection**. The
advisory accepts values of a card if the backend sends them with a date. Somebody has to type them in, and a typing mistake counts as measured.

Whether the ministry gives access on request is not known. Asking is a task for the project lead.
