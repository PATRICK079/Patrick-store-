# Patrick Store

[Open Patrick Store](https://patrick-store.vercel.app/) · [Operations and deployment](docs/OPERATIONS.md) · [API source](backend/main.py)

Patrick Store is a standalone storefront with a searchable catalog, verified customer accounts and a PostgreSQL-backed API. I built it as a realistic application for testing TraceKestrel monitoring and incident investigation. It runs independently of the monitoring platform.

![Patrick Store homepage with product photography and catalog search](docs/images/storefront.webp)

## Problem and solution

Testing an incident investigation tool requires more than a static health response. Search queries, account requests and database failures need to leave observable signals that an engineer can reproduce. External storefronts limit control over the data and failure conditions.

Patrick Store puts those paths in one local stack. A developer can run a catalog query, inspect its timing and compare an empty result with a database outage. A search with no matches returns an empty list. A failed database probe returns HTTP 503.

## Key features

- Browse 50 seeded products, search by name, filter by category and view related products. Catalog data and photos come from [DummyJSON](https://dummyjson.com/docs/products) and the supplied storefront references. The images ship with the application.
- Register, verify an email address, sign in, view a profile and sign out. The backend hashes passwords with scrypt. The storefront stores the eight-hour JWT session in an HTTP-only cookie.
- Check database connectivity, inspect request logs and collect Prometheus request counters and latency histograms.

**Planned work** includes cart and checkout, order history, administration, general notifications and bundled Prometheus and Loki services. The current store exposes metrics and sends verification email. It does not process orders or payments.

## Architecture

```mermaid
flowchart TD
    Customer["Browser"] -->|Pages and form submissions| Web["Next.js storefront"]
    Web -->|Server-side HTTP| API["FastAPI"]
    API -->|SQLAlchemy| DB[("PostgreSQL")]
    Migration["Alembic migrations and catalog seed"] --> DB
    API -->|Verification email| Mail["Resend"]
    Monitor["Optional external monitoring"] -->|GET /health and /metrics| API
    API --> Logs["Container logs"]
```

The [storefront API client](frontend/app/store-api.ts) calls FastAPI on the server. The browser only needs the storefront origin. [Account actions](frontend/app/account/actions.ts) manage cookies, while [FastAPI](backend/auth.py) issues distinct verification and customer tokens. Verification codes expire after ten minutes.

## Technology stack and repository structure

| Path | Responsibility |
| --- | --- |
| [frontend/app](frontend/app) | Next.js App Router, React, TypeScript, server-side fetching, account actions and product pages |
| [frontend/public/products](frontend/public/products) | Bundled catalog photography |
| [backend](backend) | Python 3.12, FastAPI, Uvicorn, SQLAlchemy, psycopg, PyJWT and Prometheus instrumentation |
| [backend/migrations](backend/migrations) | Alembic schema history and catalog seed data |
| [compose.yaml](compose.yaml) | PostgreSQL 16, API and Node.js 22 storefront containers |

## Database architecture

The [SQLAlchemy models](backend/db.py) separate catalog and account data. A category has a unique name and many products. Each product references a category and stores a decimal price, quantity and optional image path. Database checks reject negative prices and quantities. The product detail query selects up to four other products from the same category.

The `users` table has a unique email, password hash, verification timestamp, code digest, expiry and attempt counter. Migrations create the catalog first, add storefront and account data, then add email verification. Run migrations before serving a newer API against an existing database.

## Authentication and security

New passwords must be 12–128 characters. The API salts and hashes them with scrypt and stores an HMAC digest of each six-digit verification code. The API limits verification to five attempts per code. Resending replaces the digest. The verification token has a different audience from the customer token, so a pending verification cannot authorize a profile request.

The Next.js server sets HTTP-only cookies with SameSite Lax. Use secure cookies over HTTPS, keep the signing secret stable across API replicas and keep the database private. Restrict access to operational metrics at the network boundary.

## Installation and local development

Use Docker with Compose v2. From the repository root:

```sh
docker compose up --build
```

The [Compose stack](compose.yaml) starts PostgreSQL 16, the API and the storefront. The [API container](backend/Dockerfile) runs Alembic before starting Uvicorn. The [migrations](backend/migrations/versions) populate the catalog. No external product API is needed at runtime.

Open the [storefront](http://localhost:3000) and [interactive API documentation](http://localhost:8000/docs). Search for a product, open its detail page and compare the category against the API response.

**Account setup requires email delivery.** The default Compose file passes only `DATABASE_URL` to the API. Follow the [email and Compose override instructions](docs/OPERATIONS.md) before testing registration. An unconfigured sender can return HTTP 503 even when the catalog is healthy.

## Environment variables

| Process | Configuration |
| --- | --- |
| API | `DATABASE_URL` uses the `postgresql+psycopg://` SQLAlchemy driver. Compose supplies the local connection. |
| API | Set `DEMO_STORE_JWT_SECRET` to a persistent random secret for stable sessions. Otherwise the API generates a new one at startup. |
| API | Set `RESEND_API_KEY` and `VERIFICATION_EMAIL_FROM` using a verified sender domain. Keep both on the server. |
| Storefront | `API_URL` is the backend origin without a trailing slash. Use `DEMO_STORE_SECURE_COOKIES=true` over HTTPS. |

## API documentation and smoke checks

Run in a second terminal while the stack is up.

```sh
curl -fsS http://localhost:8000/health
curl -fsS http://localhost:8000/categories
curl -fsSG http://localhost:8000/products --data-urlencode 'q=phone'
curl -fsS http://localhost:8000/metrics
```

| Route | Behavior |
| --- | --- |
| `GET /products`, `GET /categories` | Filter by optional `q` and `category`, or list available categories. |
| `GET /products/{product_id}` | Return product details and related items. An unknown positive ID returns 404. |
| `POST /auth/register`, `POST /auth/login` | Start registration or sign in. An unverified account requires verification. |
| `POST /auth/verify-email`, `POST /auth/resend-verification` | Verify or resend a code with the pending verification token. |
| `GET /auth/me` | Retrieve the signed-in account with a customer bearer token. |
| `GET /health` | Run a database query. Return 503 when the database check fails. |
| `GET /metrics` | Expose Prometheus metrics. The middleware excludes scrapes and counts health probes. |

Inspect logs with `docker compose logs api`. Stop the stack with `docker compose down`. The named database volume persists across restarts.

## Testing

Use the smoke checks above against a disposable local stack. Verify that a missing positive product ID returns 404, that an incorrect verification code fails, and that sign-out removes access to the profile. Check the latency histogram after browsing. The repository has no dedicated automated test command.

## Deployment

Deploy the [API container](backend/Dockerfile) with a private PostgreSQL connection. Configure a persistent signing secret and Resend sender, then check `/health`. Deploy [frontend](frontend/package.json) separately with `API_URL` pointing at the API’s HTTPS origin. Confirm that the build installs the locked frontend dependencies and the API uses [requirements.txt](backend/requirements.txt).

See the [operations guide](docs/OPERATIONS.md) for native installation, the frontend build, email verification, migrations and a Railway/Vercel deployment example. Verify registration, sign-in and sign-out over HTTPS before inviting users.

## Future improvements

Add automated tests for verification expiry and database outages. Cart persistence, checkout, order history and administration remain planned. A future monitoring stack could scrape the current metrics endpoint and collect container logs without changing the storefront.

## Author

[Patrick Edosoma](https://github.com/PATRICK079) · Software & AI Engineer
