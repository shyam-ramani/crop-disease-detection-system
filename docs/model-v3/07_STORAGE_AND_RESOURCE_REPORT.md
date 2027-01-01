# V3: storage and resources

For: Member 1, the project lead and reviewers. Date: 27 December 2026.

**All limits were kept. 490 MB of raw data were downloaded, of 3 GB allowed. Free space never came near 5 GB.**

| Item | Value |
| --- | ---: |
| Free space at the start | about 16 GB |
| Free space at the end | 12.4 GB |
| Downloaded raw data | 490 MB |
| Small photo copies for training (not in Git) | 367 MB |
| Three checkpoints (not in Git) | 47 MB |
| All new files of V3, with the downloads | about 0.9 GB |
| Largest temporary files, now removed | 1.5 GB |

The free space fell by more than V3 used. The rest was used by other programs or by Windows. It was not looked into.

| Resource | Use |
| --- | --- |
| Graphics memory | 0.8 of 4 GB |
| Free main memory during training | 0.5 to 1 GB of 6 GB. No memory error |
| Training time | 6.7 to 8.6 minutes per experiment, 23 minutes in total |
| Paid computers or services | None |

## Removed

Only files that this task had made: the CoSEV container after its photos were unpacked and checked, two temporary test files, and the checkpoint of the slow
first start. No older file was removed.

## Can be removed later

`ml/v3_candidate/data/cache/` can be made again with `scan.py`.
