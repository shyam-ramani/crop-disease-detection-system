# E6.2 — Agricultural Expert Outreach Plan

**Target Expertise:** Plant pathology, agronomy, crop protection, entomology, Cotton diseases, Groundnut diseases, agricultural extension.  
**Priority Institutions (from `02_AGRICULTURAL_INSTITUTION_DIRECTORY.md`):**
1. Anand Agricultural University (AAU) — Dept. of Plant Pathology (`deanagri@aau.in`, `registrar@aau.in`)
2. Main Cotton Research Station (MCRS), NAU Surat (`cottonist@nau.in`)
3. ICAR–Indian Institute of Groundnut Research (IIGR), Junagadh (`director.iigr@icar.org.in`)
4. Junagadh Agricultural University (JAU) — Dept. of Plant Pathology (`+91-285-2672080` Ext. `303`)
5. KVK Vadodara, KVK Anand, KVK Bharuch, KVK Kheda

## Credential Verification & Blinding Rules
- **Credential Verification:** Verify reviewer's institutional role and specialty via official university/ICAR/KVK directory before review; record only pseudonymous ID (`EXP_REV_01`) and role in public reports (keep personal emails/CVs offline).
- **Blinded Phase 1:** Reviewers assess [blinded_expert_review_cases.csv](file:///C:/Users/Lenovo/smart-crop-health/docs/ai-audit/e6-field-validation/blinded_expert_review_cases.csv) (`20` cases) and field cases **without** seeing AI predictions, confidence scores, or V2 rejection flags.
- **Unblinded Phase 2:** Compare expert labels vs. AI outputs and review FastAPI recommendation templates separately from classifier confidence.
- **Status Rule:** Unreviewed cases remain `pending`. Never fabricate expert feedback.
