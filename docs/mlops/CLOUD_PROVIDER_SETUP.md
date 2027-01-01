# Setting up a provider

For the person who rents a machine, after the cost is approved. Code: `ml/cloud/providers.py`.

**The module rents, starts, stops and deletes nothing.** It writes plans. No plan has been tried with a real provider yet.

## Is the cloud needed?

For X3, probably not:

| | GTX 1650 in this computer | Rented card with 24 GB |
|---|---|---|
| Photos of the locked X3 list | 5,284, together 1.11 GB | the same, after an upload |
| Graphics memory (measured, batches of 32, all blocks learn) | 2.9 of 4 GB | enough |
| One X3 training (estimate) | 10 to 20 minutes | 5 to 10 minutes |
| All 21 trainings of the plan (estimate) | 4 to 7 hours | 2 to 4 hours |
| Cost | electricity | about 1 to 3 USD, plus setup work |

The times are estimates from short measurements with synthetic pictures and from the earlier V3 trainings (7 to 9 minutes each). The cloud pays off for larger models, more photos or many experiments.

## Machine

Linux, Python 3.12, NVIDIA driver for CUDA 12.4 or newer, 8 GB graphics memory, 8 cores, 16 GB memory, 40 GB disk plus cache. The cores matter: preparing the photos can take longer than the training itself.

## Any machine with SSH (`remote-vm`)

1. Rent the machine with a spending limit.
2. Copy `program.tar.gz`, `run.sh` and `job/`.
3. Set the keys for the photo storage in the environment of the machine.
4. `bash run.sh`. It checks the program, installs the packages, gets the public ImageNet start weights from PyTorch, and trains with a time limit.
5. Copy `job/out` back.
6. Delete the machine **and its disk**.

## RunPod (`runpod`)

`plan.json` holds a request for `POST https://api.runpod.io/v2/pods`, written from RunPod's documentation. It was never sent. Check before use:

- the exact name of the card and the form of the field `args`
- how to log in: the image `python:3.12-bookworm` has no SSH server. A RunPod image with Python 3.12 may be easier
- `stopAt`, so that the pod stops by itself

Prices per hour on 15 December 2026 (runpod.io/pricing, Secure Cloud): RTX A5000 0.27 USD, RTX 3090 0.50 USD, L4 0.69 USD, RTX 4090 0.89 USD. A stopped pod still costs money for its storage. Look up today's price; `plan-remote` needs it and refuses a plan above the permitted cost.

## Photo storage

Any S3-compatible storage. Use a private bucket and two separate keys: one that can only read the photos, for training, and one that can only write below a folder for models, if `S3Artifacts` is used.

Photos are named by their checksum, for example `ab/ab12…`. The upload is a step by hand and needs an approval first, because some licences are not clear.

## Model storage

`S3Artifacts` can save a model file and read it back with a checksum. It never replaces a file; the storage must support `If-None-Match`. It was tested with a stand-in only, and no command uses it. The normal way is to copy `job/out` back.
