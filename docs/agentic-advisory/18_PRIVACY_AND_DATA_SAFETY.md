# Agentic advisory: privacy

For: the project lead and both members. Date: 27 December 2026.

**The advisory stores nothing on disk and sends no farmer, farm or soil value to anybody outside. Before farmers can use it, consent, time of storage and
deletion still have to be decided. This page is no legal statement, and no lawyer has checked it.**

| Topic | What happens | Tested | Left open |
| --- | --- | --- | --- |
| Farmer | Only an opaque id. Name, phone and free text are refused | Yes | The id is the user id of the database. A separate id would be better if logs ever leave the project |
| Farm ownership | Ids of login, prediction and farm must fit | Yes | The backend has to load the true owner |
| Soil values | Used for one answer. Not logged, not sent on | Yes | Shown in the answer, so storing the answer stores them |
| Place | State and district. Village and coordinates are refused | Yes | The backend stores exact coordinates of farms. They must not be sent |
| Earlier predictions | Not used. One prediction for each call | Yes | |
| Log | Id of the prediction and of the advisory, crop, status, reasons, tools | Yes, also for errors | With access to the database, an id leads to a farmer. Who may read logs? |
| Error messages | No value of the request | Yes. One fault found and fixed | |
| Storage | Answer in memory for up to 5 minutes, together with the ids | Yes | Emptied at a restart |
| Keys | Only in the settings. Not in log, answer or error | Yes | How often are they changed? |

## What leaves the server

Only if the service is switched on.

| Receiver | Gets | Does not get |
| --- | --- | --- |
| Open-Meteo | Rounded position of a district town, only with consent | Farmer, farm, crop |
| Europe PMC | Crop and disease names | Farmer, farm, place |
| Pages of the source register | A normal page request | Anything about the farmer |
| Language model | Crop, stage, public statements | Farmer, farm, place, soil, confidence |

Every receiver sees the address of our server. No approved plan exists for sending farmer data to a language model, so the code does not do it.

## Before farmers use it

| Decision | Who |
| --- | --- |
| Text of the consent, in Gujarati too, and how to take it back | Project lead |
| How long advisories, logs and soil values are kept | Project lead |
| Who may read drafts and logs | Project lead |
| What is deleted when a farmer deletes the account | Member 2, project lead |
| Check by somebody who knows Indian data protection law | Project lead |
