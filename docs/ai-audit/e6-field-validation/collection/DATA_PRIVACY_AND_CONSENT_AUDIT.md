# E6.1 — Data Privacy and Consent Audit

**Date:** 2026-12-25  
**Status:** **DESIGNED & VERIFIED FOR INFRASTRUCTURE (NOT LEGAL CERTIFICATION)**

---

## 1. Privacy Safeguards Implemented
- **External Storage:** Photographs and signed consent forms are stored outside the Git repository in an operator-configured local `--data-dir`.
- **No PII in Schemas:** `FARM_REGISTRY_TEMPLATE.csv` and `IMAGE_METADATA_TEMPLATE.csv` omit farmer names, phone numbers, Aadhaar numbers, residential addresses, and exact GPS coordinates, using pseudonymous IDs (`FARM_GJ_001`, `FG_ANAND_01`, `COL_01`).
- **Consent Enforcement in Audit Tooling:** `audit_collection.py` checks both `image_metadata.csv` `consent_status == verified` and `farm_registry.csv` `collection_consent_status == verified`, quarantining missing/unverified rows into `consent_missing`.
- **Voluntary Participation & Withdrawal:** Documented in `forms/farmer_consent_form.md` and `CONSENT_AND_PRIVACY_CHECKLIST.md` with explicit research-sharing opt-in and withdrawal-by-ID deletion instructions.

## 2. Limitations
- Formal institutional legal/ethics review must be completed before deploying consent forms in field campaigns.
- No real farmer data has been collected or stored in this repository.
