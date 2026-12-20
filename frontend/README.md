# Smart Crop Health — Frontend

React + Vite web application for **Smart Crop Health**, communicating exclusively with the Node.js backend API (`/api/v1`).

## Setup & Commands

```bash
cd frontend
cp .env.example .env   # optional when using Vite's /api dev proxy
npm install
npm run dev
```

Build & lint checks:

```bash
npm run lint
npm run build
npm run preview
```

## Architecture (Phase 1.10 Foundation)

- `src/services/api.js`: Fetch wrapper targeting `VITE_API_BASE_URL` (or `/api/v1` proxy), attaching in-memory Bearer tokens, sending `HttpOnly` credentials (`credentials: "include"`), and performing single-flight `/auth/refresh` retries on `401`.
- `src/services/auth.service.js`: Auth API methods (`register`, `login`, `logout`, `restoreSession`, `getHealth`).
- `src/context/AuthContext.jsx` & `auth-context.js`: Session restoration and auth state context.
- `src/layouts/AppLayout.jsx`: Responsive sidebar shell with API connectivity badge.
- `src/components/ProtectedRoute.jsx`: Authenticated and public-only route guards.
- `src/pages/`: Auth screens (`LoginPage`, `RegisterPage`) and foundation shells for `Dashboard`, `Farms`, `Crops`, `Diagnose`, `History`, and `Profile` (wired to full API workflows in Phase 1.11).
