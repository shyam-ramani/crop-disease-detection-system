# E5-B8 — Live Local End-to-End V2 Test Report

**Date:** 2026-12-25  
**Target Stack:** React (`http://localhost:5173`) + Express (`http://127.0.0.1:5000`) + FastAPI (`http://127.0.0.1:8000`) + PostgreSQL  
**Verdict:** **CONDITIONAL PASS**

---

## 1. Scenario Matrix

| ID | Scenario | Method | Expected Outcome | Observed Outcome | Status |
| :-: | :--- | :--- | :--- | :--- | :---: |
| 1 | Cotton leaf accepted (V2) | Live API + DB | `201`, `ACCEPTED`, `severity: null`, `modelVersion: "2.0.0"`, persisted | `201`, `Cotton - Fusarium Wilt`, `severity: null`, `modelVersion: "2.0.0"`, persisted | **PASS** |
| 2 | Groundnut leaf accepted (V2) | Live API + DB | `201`, `ACCEPTED`, `severity: null`, `modelVersion: "2.0.0"`, persisted | `201`, `Groundnut - Rust`, `severity: null`, `modelVersion: "2.0.0"`, persisted | **PASS** |
| 3 | Unsupported crop (`Tomato`) | Live API | `400` validation error, not persisted | `400`, `"Unsupported crop type. Supported crops for AI prediction are: cotton, groundnut."` | **PASS** |
| 4 | Non-plant image (`environment_0501_0580e940.jpg`) | Live API + DB | `422` `REJECTED_NON_PLANT`, not persisted | `422`, `"Uploaded image was classified as non-plant."`, `gateStatus: "REJECTED_NON_PLANT"`, not persisted | **PASS** |
| 5 | Other crop leaf (`IMG_5083.JPG` Chilli) | Live API + DB | `422` `REJECTED_UNSUPPORTED_CROP`, not persisted | `422`, `"Detected 'other_crop_leaf' instead of expected 'cotton_leaf'."`, `gateStatus: "REJECTED_UNSUPPORTED_CROP"`, not persisted | **PASS** |
| 6 | Blurry image (Gaussian blur) | Live API + DB | `422` `REJECTED_QUALITY`, not persisted | `422`, `"Image failed quality gate (blur or lighting out of bounds)."`, `gateStatus: "REJECTED_QUALITY"`, not persisted | **PASS** |
| 7 | Low gate-margin rejection | — | `422` `REJECTED_GATE_UNCERTAIN` | Not triggered with unmodified real test images; verified in `test_v2_reliability.py` & `ai-reliability-v2.test.ts` | **NOT TRIGGERED LIVE (COVERED IN SUITE)** |
| 8 | Post-gate OOD rejection | — | `422` `REJECTED_OOD` | Not triggered with unmodified real test images; verified in `test_v2_reliability.py` & `ai-reliability-v2.test.ts` | **NOT TRIGGERED LIVE (COVERED IN SUITE)** |
| 9 | Invalid image format (`BMP`) | Live API | `400` invalid file type | `400`, `"Unsupported image type. Allowed formats: image/jpeg, image/png, image/webp"` | **PASS** |
| 10 | Oversized upload (`>5 MB`) | Live API | `413` file too large | `413`, `"Uploaded image exceeds the maximum allowed file size"` | **PASS** |
| 11 | FastAPI unavailable | Live API + DB (FastAPI killed) | `503` `SERVICE_UNAVAILABLE`, DB unchanged | `503`, `"AI inference service is currently unavailable. Please try again later."`, DB count `3 -> 3` | **PASS** |
| 12 | Malformed FastAPI response | — | `502` fail-closed | Not triggered against unmodified live FastAPI; verified in `ai-reliability-v2.test.ts` | **NOT TRIGGERED LIVE (COVERED IN SUITE)** |
| B1 | Browser Login & Dashboard | Live Browser (`http://localhost:5173`) | Auth succeeds, AI Ready | Signed in, `Welcome, E5B8 Live Farmer`, `AI: FASTAPI (Ready)` | **PASS** |
| B2 | Browser Cotton Diagnosis (V2) | Live Browser | `Cotton - Fusarium Wilt`, `Severity: Unavailable`, `v2.0.0` | Exact UI text rendered, `Latency: 51 ms`, `2` recommendations | **PASS** |
| B3 | Browser Non-Plant Rejection | Live Browser | `422` alert shown, no disease card | Alert `"Uploaded image was classified as non-plant."`, panel stayed `Ready for diagnosis` | **PASS** |
| B4 | Browser History & Console Check | Live Browser | History renders `Unavailable`, `0` console errors | `Page 1 of 1 (3 total)`, `Unavailable` severity, `0` console errors | **PASS** |
| R1 | Default V1 Restoration & Regression | Live API (flags OFF) | `/v2/health` disabled, Cotton returns `modelVersion: "1.0.0"` + V1 `severity` | `/v2/health` `enabled: false, ready: false`; Cotton returned `201`, `modelVersion: "1.0.0"`, `severity: "HIGH"` | **PASS** |

---

## 2. Browser Evidence

- **Host-Verified Visited Origin:** `http://localhost:5173` (`blocked_origins: none`)
- **Latest Host-Verified Screenshot:** `C:/Users/Lenovo/.gemini/antigravity/brain/1bdb3d86-7761-41cd-bf43-a24f25ddfb28/browser_evidence/ccd0c9a0-08bf-422a-8011-9f06d1e6d2b3/final_step_16.png`

---

## 3. Environment Restoration Check

- `backend/.env`: `ENABLE_AI_RELIABILITY_V2` not present (defaults to `false`).
- `ai-service/.env`: does not exist (defaults to `false`).
- All temporary local FastAPI, Express, and Vite background processes stopped cleanly after verification.
