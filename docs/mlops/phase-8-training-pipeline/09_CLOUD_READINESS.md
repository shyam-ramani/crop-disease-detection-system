# Phase 8 — Ready for the cloud later

For: the project lead and Member 2. Date: 26 December 2026.

**Key point: everything runs on one computer today. We created no cloud resource and changed no Docker or deployment file. The points below are
a design, unless they are marked "built".**

| Need | Today | What a cloud version needs | State |
| --- | --- | --- | --- |
| Storage of records and models | `LocalStorage` | Another class with the same ten functions of `Storage` | Interface built. Cloud class not built |
| Photos | Local folders; the record holds a storage reference | Copy the listed files to the worker and compare checksums | Reference built. Transfer not built |
| Graphics card | `device: auto` finds it | A worker that calls `run` with a run ID | Runs are described by a file. Worker not built |
| Waiting line | One run for each computer | Queue with run IDs. A run may be delivered twice: the lock and the finished stages prevent double work | Not built |
| Lock | File lock of the system | Lock of a database or the queue. **A file lock does not work between computers** | Not built |
| Model list | Files | Same storage, or a database table owned by Member 2 | Not built |
| Login | None | Member 2's system | Not built |

Two more changes would be needed: training and image reading use `local_path`, so a cloud class must first copy files to the worker; and "never
replace" must be a rule of the storage itself (for example S3 with versioning and object lock).

## MLflow and DVC

Both are named in the roadmap, but neither is installed or used in the project.

| Tool | What it would add | What exists now | Decision |
| --- | --- | --- | --- |
| MLflow | Web page with curves and runs, model list | Run records, reports, model list with approval rules | Not added. Its model list lets a program change a stage; our rules would have to be built again on top |
| DVC | Moves large files between storage places | Checksums for each file and frozen splits | Not added. Useful once there is shared storage |

Adding one later is possible: a run is already a folder with JSON files. **This is a decision for the team**, because the roadmap names both.
