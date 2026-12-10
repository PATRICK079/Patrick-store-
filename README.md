# Patrick Store

A standalone ecommerce application for testing OpsPilot AI integrations. Patrick Store includes a searchable, PostgreSQL-backed catalog with 50 photographed products, customer registration, sign-in, and a profile page.

## Run locally

With Docker Compose installed, run from the project directory:

```sh
docker compose up --build
```

Open http://localhost:3000 for the storefront or http://localhost:8000/docs for the API. The API applies the Alembic migrations automatically and seeds 50 products. The database credentials in Compose are for the private local database.

GET /health checks PostgreSQL availability. GET /metrics exposes Prometheus counters and latency histograms. The API writes request and error logs to standard container logs.

When you run the API manually, it loads `backend/.env` automatically. Install the updated Python requirements and run `alembic upgrade head` before starting Uvicorn. Use Node 22 for the storefront.

Patrick Store stores password hashes in PostgreSQL and passes its eight-hour JWT session through an HTTP-only storefront cookie. The API generates a signing secret on startup for local development. Set `DEMO_STORE_JWT_SECRET` to a persistent random value to keep sessions across API restarts, and set `DEMO_STORE_SECURE_COOKIES=true` on the storefront when serving it over HTTPS.

Sample catalog photography and product data are from [DummyJSON](https://dummyjson.com/docs/products) and the supplied storefront references. Photos are bundled locally.

Cart and checkout, order history, admin, notifications, and the Prometheus and Loki services are later milestones.


## Deploy the storefront to Vercel

Deploy FastAPI and PostgreSQL on Railway. Set a persistent `DEMO_STORE_JWT_SECRET` on the API, configure the `/health` health check on port 8000, and generate an HTTPS domain for the API so Vercel can reach it. Keep PostgreSQL on Railway's private network.

Import the GitHub repository into Vercel with the Next.js preset and set the project root directory to `frontend`. Add these production environment variables and deploy:

- `API_URL` is the public HTTPS URL of the Railway API, without a trailing slash.
- `DEMO_STORE_SECURE_COOKIES` is `true`.

Open the Vercel URL and verify that the catalog loads and that registration, sign-in, and sign-out work.

## Email verification

Registration requires a six-digit code valid for 10 minutes. Existing customers verify their email on their next sign-in.

Set `RESEND_API_KEY` and `VERIFICATION_EMAIL_FROM` in Railway's FastAPI service or in `backend/.env` for local testing. Use a Resend sending key and a sender address on a domain verified in Resend. The email is sent over HTTPS, which works on Railway's Free and Hobby plans.

Apply `alembic upgrade head` and restart the API after updating the backend. Railway's backend Dockerfile runs the migration at startup.
