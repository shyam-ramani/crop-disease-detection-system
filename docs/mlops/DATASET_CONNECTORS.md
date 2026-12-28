# Photos from remote storage

For people who prepare datasets. Code: `ml/cloud/connectors.py`, `stream.py`, `data.py`.

## Providers

| Provider | Description | Keys from the environment | Status |
|---|---|---|---|
| `local` | `{"provider": "local", "folder": "D:/photos"}` | none | works |
| `project` | `{"provider": "project"}`: photos below `ml/datasets/`, also inside ZIP files | none | works |
| `huggingface` | `repository`, `revision` (full commit number) | `HF_TOKEN` for private repositories | tested with a local test server only |
| `s3` | `bucket`, and if needed `prefix`, `endpoint`, `region` | the normal boto3 places, such as `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` | the real boto3 was tested with a local test server only |

Another provider needs one class with one function and the approval of the project. It is added with `add_provider`.

## Rules

- A photo is requested alone and only when it is needed. A few batches wait in memory.
- Every photo is compared with its registered SHA-256 checksum. A changed photo stops the work.
- Time-outs, status 429 and server errors are tried again, 4 times by default, with growing waiting times. "Not found" and "no access" are final.
- One request may take 30 seconds without data. A photo may have up to 50 MB.
- A branch such as `main` is refused for Hugging Face, because it can change.
- Only `https` addresses are allowed. The token is not sent on when Hugging Face redirects to its file server.
- A source description with an unknown field is refused. So a password cannot slip into a record.
- Connectors only read. No function uploads photos.

## The dataset record

`register` needs a declaration and a photo list. Start from `ml/cloud/templates/dataset.json` and `photos.json`.

| Field | Meaning |
|---|---|
| `photo_id`, `path` | own number, and the name in the storage |
| `sha256`, `size` | checksum and size in bytes (`size` may be empty) |
| `label`, `crop` | such as `cotton/healthy` and `cotton` |
| `source_id`, `group_id` | the collection, and the field, plant or series |
| `part` | training: `train`, `val`, `dev_test`. Evaluation: `familiar_test`, `unseen_test`, `unknown_test`, `other_crop_test`, `non_leaf_test` |
| `augmented` | `1` for an artificially changed photo |

A version is never replaced. Changed data needs a new version. The record holds a checksum over all photos, labels, parts, sources and groups.

For X3, `register-x3` makes the list from the locked files. Photos in remote storage are then named by their checksum, for example `ab/ab12…`, so their names say nothing about the photo.

## When a copy is needed

| Case | What to do |
|---|---|
| Single photo files | nothing, they are read directly |
| Several epochs over a slow or paid connection | use the cache; otherwise every epoch loads every photo again |
| Parquet, TAR or ZIP files in remote storage | not supported. Unpack them into single files first |
| Many very small files | works, but each photo is one request |

## Storage place and cache

Set `SMART_CROP_ML_STORAGE` to a folder outside the project, for example `D:\SmartCropHealth_MLOps`. There is no default, so drive C: cannot fill up by accident.

The cache is off by default. With `cache_gb` it keeps at most this size and stops growing when less than 5 GB are free. The least used photos go first. It removes only its own files, which are named by a checksum. `clean-cache` makes it smaller. Records, models and your own files are never removed.

## Known limits

- Every photo is decoded again in every epoch, also from the cache. On this computer that takes about 34 milliseconds per photo and core. The log shows how long the training waited for photos.
- Nothing tests how fast a real provider is.
- How the photos get into remote storage is a step by hand, after approval.
