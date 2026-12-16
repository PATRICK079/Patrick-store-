# Patrick Store operations

[Back to the project overview](../README.md)

Run commands from the repository root unless a different directory is specified. Keep local settings and credentials out of version control.

## Run locally

With Docker Compose installed, run from the project directory:

```sh
docker compose up --build
```

Open http://localhost:3000 for the storefront or http://localhost:8000/docs for the API. The API applies the Alembic migrations automatically and seeds 50 products. The database settings in Compose are for local use only. Catalog browsing works with the default stack. For email delivery, follow the configuration below.

GET /health checks PostgreSQL availability. GET /metrics exposes Prometheus counters and latency histograms. The API writes request and error logs to standard container logs.

When you run the API manually, it loads `backend/.env` automatically. Install the updated Python requirements and run `alembic upgrade head` before starting Uvicorn. Use Node 22 for the storefront.

Patrick Store stores password hashes in PostgreSQL and passes its eight-hour JWT session through an HTTP-only storefront cookie. The API generates a signing secret on startup for local development. Set `DEMO_STORE_JWT_SECRET` to a persistent random value to keep sessions across API restarts, and set `DEMO_STORE_SECURE_COOKIES=true` on the storefront when serving it over HTTPS.

Sample catalog photography and product data are from [DummyJSON](https://dummyjson.com/docs/products) and the supplied storefront references. Photos are bundled locally.

Cart and checkout, order history, admin, notifications, and the Prometheus and Loki services are later milestones.


## Example deployment on Railway and Vercel

Deploy FastAPI from `backend` and provision PostgreSQL. Set `DATABASE_URL` using SQLAlchemy’s `postgresql+psycopg://` scheme. Set a persistent `DEMO_STORE_JWT_SECRET` on the API, configure the `/health` health check on port 8000, and generate an HTTPS domain for the API so Vercel can reach it. Keep PostgreSQL on Railway's private network.

Import the GitHub repository into Vercel with the Next.js preset and set the project root directory to `frontend`. Add these production environment variables and deploy:

- `API_URL` is the public HTTPS URL of the Railway API, without a trailing slash.
- `DEMO_STORE_SECURE_COOKIES` is `true`.

Open the Vercel URL and verify that the catalog loads and that registration, sign-in, and sign-out work.

## Email verification

Registration requires a six-digit code valid for 10 minutes. Existing customers verify their email on their next sign-in.

Set `RESEND_API_KEY` and `VERIFICATION_EMAIL_FROM` in Railway's FastAPI service or in `backend/.env` for local testing. Use a Resend sending key and a sender address on a domain verified in Resend. The API sends mail over HTTPS.

Apply `alembic upgrade head` and restart the API after updating the backend. Railway's backend Dockerfile runs the migration at startup.

### Pass email settings to Compose

The base Compose file supplies only the database URL to the API. The backend image excludes local environment files. To test registration locally, export the three variables below in your shell and create a local `compose.override.yaml` alongside `compose.yaml`. Use variable names only in the override.

```yaml
services:
  api:
    environment:
      - RESEND_API_KEY
      - VERIFICATION_EMAIL_FROM
      - DEMO_STORE_JWT_SECRET
```

Run `docker compose up --build` again. If registration returns HTTP 503, check the API logs and the sender configuration. Wait at least one minute before requesting a replacement code.

## Run without containers

Use Python 3.12, Node.js 22, PostgreSQL and a dedicated database. Set `DATABASE_URL` in `backend/.env` with the driver scheme above. Supply the email and signing settings there as needed.

```sh
cd backend
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
alembic upgrade head
uvicorn main:app --host 127.0.0.1 --port 8000
```

From the repository root in another terminal:

```sh
cd frontend
npm ci
npm run dev
```

The storefront defaults to the API on loopback port 8000. Set `API_URL` in the storefront process if the API runs elsewhere. Use `npm run build` in `frontend` to check a production build.
