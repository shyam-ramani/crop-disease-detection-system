# V3: storage and hardware before the start

For: Member 1, the project lead and reviewers. Date: 27 December 2026.

**The computer can train a small model, if main memory is used sparingly. Measured before any download.**

| Item | Value | Effect |
| --- | --- | --- |
| Free space on C: | about 16 GB of 150 GB | 3 GB for downloads, stop at 6 GB free |
| Drive D: | 82 GB free. Holds the model backup | Not touched |
| Processor | AMD Ryzen 5 5600H, 6 cores | 4 loader threads |
| Main memory | 6.1 GB, about 0.6 GB free | Photos are read one by one, never all at once |
| Graphics card | GTX 1650, 4 GB | Training is possible with 32 photos at a time |
| Half precision | Tried. Gives invalid numbers on this card | Full precision |
| Software | Python 3.12, torch 2.6 for CUDA in `ml/.venv` | Nothing new was installed there |

| Existing data | Size |
| --- | ---: |
| Cotton raw photos (three sources) | 8.2 GB |
| Groundnut raw photos (three sources) | 2.8 GB |
| Other crops | about 16 GB |
| Prepared photos | 319 MB |
| Models and experiments | 364 MB |

Rules used: no download above the budget, archives are measured before they are opened, one small copy per photo, and no copy of a whole dataset.
