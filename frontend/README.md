# Smart Crop Health — Frontend

React + Vite web application for **Smart Crop Health**, communicating exclusively with the Node.js backend API (`/api/v1`).

## Setup & Commands

```bash
cd frontend
cp .env.example .env   # optional when using Vite's /api dev proxy
npm install
npm run dev
```

Build, test & lint checks:

```bash
npm run lint
npm test
npm run build
npm run preview
```

## Architecture (Phase 1.11 Full Integration)

- `src/services/api.js`: Fetch wrapper targeting `VITE_API_BASE_URL` (or `/api/v1` proxy), attaching in-memory Bearer tokens, sending `HttpOnly` credentials (`credentials: "include"`), and performing single-flight `/auth/refresh` retries on `401`.
- `src/services/auth.service.js`: Auth API methods (`register`, `login`, `logout`, `restoreSession`, `getHealth`).
- `src/services/user.service.js`: Farmer profile fetch/update and password change API methods.
- `src/services/farm.service.js`: Paginated Farm CRUD API methods.
- `src/services/crop.service.js`: Crop variety catalog and paginated Crop CRUD API methods.
- `src/services/upload.service.js`: Multipart leaf image upload, deletion, and authenticated image blob retrieval (`Authorization: Bearer`).
- `src/services/prediction.service.js`: AI provider status, summary stats, disease diagnosis trigger, paginated prediction history, and deletion API methods.
- `src/services/intelligence.service.js`: Disease knowledge lookup, intelligence assessment, and optional field-scouting payload helper.
- `src/context/AuthContext.jsx` & `auth-context.js`: Session restoration, user state updates, and auth lifecycle.
- `src/layouts/AppLayout.jsx`: Responsive sidebar shell with API connectivity badge.
- `src/components/`: `ProtectedRoute.jsx`, `StatusBadge.jsx`, `EmptyState.jsx`, `AuthImage.jsx`, and `PredictionIntelligencePanel.jsx` (evidence-based severity, farmer explanation, and verified/sourced recommendations).
- `src/pages/`:
  - `LoginPage.jsx` & `RegisterPage.jsx`: Authentication workflows.
  - `DashboardPage.jsx`: Live prediction KPIs, farm/crop counts, AI service mode badge, and recent diagnoses table.
  - `FarmsPage.jsx` & `CropsPage.jsx`: Full CRUD with filtering, search, and pagination.
  - `DiagnosePage.jsx`: Leaf photo drag-and-drop upload + AI diagnosis results & recommendations.
  - `HistoryPage.jsx`: Filterable, paginated diagnosis history with authenticated leaf image preview and delete actions.
  - `ProfilePage.jsx`: Farmer profile editing and password update.
