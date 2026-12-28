# Security and cost

For everyone who permits, runs or pays for a training.

## What the module enforces

| Risk | Protection |
|---|---|
| Training without a decision | a permit of another person, for one job, with hours and cost |
| Machine runs on and on | time limit in the program, over all restarts of a job; second limit in `run.sh`. **Neither one deletes the machine** |
| Plan costs too much | `plan-remote` compares price × hours with the permit |
| Keys in files | keys come from the environment only. Unknown fields in a source description are refused. Error messages leave out provider texts |
| Key goes to a wrong server | `https` only; the Hugging Face token is not sent on after a redirect |
| Private data on a rented machine | the bundle has a fixed file list: program files only, no `.env`, photos, models or records. The job folder holds no names of people |
| Changed job, photo or model | checksums are compared at every step |
| Program code hidden in a model file | model files are opened as plain data only |
| Test photos in training | locked list, separate purpose for evaluation data, new check before the evaluation |
| Full drive | no default folder, limit for the cache, stop below 5 GB of free space |
| Model reaches users unnoticed | the module cannot write the service's model list |

## What people must do

1. Set a spending limit at the provider before the first machine.
2. Set a stop time for the machine itself.
3. Delete the machine and its disk after copying the result. Stopped machines and network storage still cost money.
4. Use a key for one bucket with read access only, and delete it after the job.
5. Check licences and permission before any photo leaves this computer. Photos from farmers or with location data need their own decision.
6. Never write keys into `run.sh`, `plan.json`, source descriptions or Git.
7. Rent machines from the provider itself. On shared machines of private hosts, the host may be able to read the photos.

## Costs

| Item | How large |
|---|---|
| Graphics card | 0.27 to 0.89 USD per hour for the cards in [CLOUD_PROVIDER_SETUP.md](CLOUD_PROVIDER_SETUP.md) |
| X3, all trainings | about 1 to 3 USD (estimate) |
| Storage for 1.11 GB of photos | cents per month |
| Data transfer | depends on the provider. Without the cache, 12 epochs load all training and tuning photos 12 times |
| Forgotten machine at 0.27 USD | about 6.50 USD per day, 195 USD per month |

The last line is the largest risk.

## Remaining risks

- The permit's cost limit is a calculation. The module does not see the bill.
- A local file cannot prove who gave an approval.
- The packages in `ml/requirements-cloud.txt` have fixed versions, but the packages they bring along do not.
- The seal of a job folder shows accidental changes. Somebody who changes the folder on purpose can also make a new seal.
