# Aushadi Veda

A botanical wellness site and gardener marketplace. The React frontend has separate home, plant profile, remedies, traditions, virtual garden, journal, shop, account and seller dashboard components. Its visual design uses botanical photography inspired by the previous Aushadi Veda site.

## Marketplace

- Gardeners register as a separate **Seller / grower** account with their own login; buyer and seller account types are checked at sign-in.
- Sellers publish and edit plant or garden listings with up to five photos, a description, category, INR price and stock capacity. Zero stock shows as out of stock to buyers. Sellers can edit, hide, restore and delete listings from the storefront.
- Buyers can order as guests or sign in, add products to the basket, and place cash-on-delivery orders.
- Stock is checked and reserved when an order is placed. A mixed basket creates a separate order for each seller. Sellers can manage order status in Seller Center.
- Product photos are stored in `backend/media` by default. Set `MEDIA_DIR` to persistent storage on a host that has an ephemeral filesystem.

## Backend API modules

`backend/main.py` configures FastAPI, shared database models and dependencies, security middleware, and includes each API router. Endpoint files live under `backend/routers/`:

- `auth.py` — buyer, seller and admin sign-in
- `marketplace.py` — product browsing and seller listings
- `orders.py` — checkout and seller order management
- `admin.py` — account roles, listing moderation and all orders
- `personal.py` — journal notes and saved remedy notes
- `chatbot.py` — Groq assistant and safety responses

All routers are registered by the app entry point; existing `/api/...` URLs stay the same.
## Run locally

Requirements: Node.js 20.19+ (or 22.12+) and Python 3.10+. Local development uses an ignored SQLite file by default. Deployments need PostgreSQL 14+ and a valid `DATABASE_URL`. Frontend packages and exact versions are declared in `frontend/package.json` and locked in `frontend/package-lock.json`. Backend packages are declared in `backend/requirements.txt`.

1. Copy `.env.example` to `.env` and set a unique `JWT_SECRET`. Local development uses SQLite automatically. Set `DATABASE_URL` to your PostgreSQL connection string only if you have configured that database. Add `GROQ_API_KEY` if you want the hosted chatbot. Keep `.env` private.
2. In the project root, install backend dependencies and start the API:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r backend/requirements.txt
   uvicorn backend.main:app --reload --port 8000
   ```

3. In a second terminal, start the frontend:

   ```powershell
   cd frontend
   npm ci
   npm run dev
   ```

4. Open the Vite URL, usually `http://localhost:5173`. Vite proxies `/api` and `/media` to FastAPI. New tables are created on API startup.

## Other pages and services

The site includes searchable plant profiles, an embedded garden and plant model viewer, wellness tradition pages, a journal, saved remedy notes and a botanical chat. Signed-in journal and remedy notes are stored in PostgreSQL; guest notes stay in the browser. The garden scene and some model assets refer to the original Spline and Netlify hosts and require those hosts to remain available.

The chatbot uses the Groq chat completions API when configured and a limited educational fallback otherwise. It explains site sections, discusses traditional plant information and can offer cautious everyday comfort ideas; it does not diagnose, prescribe doses or promise cures. Chat transcripts are not stored. Account routes hash passwords and return a short-lived signed bearer token. The separate `/admin` panel manages accounts, listing visibility and order status. Admin credentials, the Groq key and the signing secret are backend environment settings only. The ignored local `.env` is configured with the requested `ujjwal` admin account and a generated password. Production must supply a different strong password through the secret manager. Production mode refuses weak admin passwords and the default signing secret. Rate limits in this app are process-local; use a shared gateway or Redis-backed limiter when running multiple workers.

## Deployment

Build the frontend from `frontend/` with `npm run build` and serve `frontend/dist/` with SPA fallback enabled. Run FastAPI behind HTTPS, set `CORS_ORIGINS` to the deployed frontend origin, and use PostgreSQL plus persistent storage for `MEDIA_DIR`. Set secrets in the hosting provider's secret manager. Before public launch, use shared rate limiting across workers, add abuse monitoring and seller verification, and establish a delivery process. Checkout currently supports cash on delivery; it does not process online payments or calculate shipping or tax.
# virtual_herbal-gadern
