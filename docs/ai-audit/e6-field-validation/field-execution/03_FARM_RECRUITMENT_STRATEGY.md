# E6.2 — Farm Recruitment Strategy (>= 5 Independent Farms)

**Targets (Goals, Not Collected Counts):** `>= 5` distinct farms (`200` Cotton, `160` Groundnut, `100` Other Local Crops, `100` Real Soil/Background, `30` Unknown Disease/Pest/Damage).

## Channel A — Direct Farmer & Community Outreach
- **Approach:** Personal agricultural contacts and Farmer Producer Organizations (FPOs) in Vadodara and Bharuch (Cotton/Groundnut) and Anand/Kheda (other crops).
- **Explain:** Voluntary research evaluation only; privacy protected via `FARM_GJ_XXX`; no guaranteed diagnosis or pesticide prescription.
- **Difficulties:** Skepticism about photo use, seasonal timing outside Kharif, harvest rush.
- **Follow-Up & Deduplication:** Assign `FARM_GJ_XXX` + `farm_group_id` at registration; verify village/taluka separation so neighboring plots of the same household are not counted as independent farms.

## Channel B — Institutional Introductions (KVKs & Universities)
- **Approach:** Formal email/phone introduction to KVK Vadodara, KVK Bharuch, KVK Anand, and AAU/MCRS Surat requesting introductions to progressive farmers across distinct villages.
- **Explain:** Academic/engineering validation scope, E6.1 privacy safeguards, and blinded expert-review benefit.
- **Difficulties:** Institutional approval lead times, staff field schedules.
- **Consent & Deduplication:** Farmer consent is still obtained directly on-farm (`farmer_consent_form.md`); institutional demonstration plots are tagged separately from private farmer plots.

## Channel C — Village-Level Field Visits & Referrals
- **Approach:** Scheduled village visits *after* prior telephone/in-person permission; ask participating farmers to refer acquaintances in *other* villages/talukas.
- **Difficulties:** Transport logistics, language/trust barriers, mobile network gaps.
- **Consent & Deduplication:** Never photograph without signed/recorded consent; never split a single farm across evaluation partitions.
