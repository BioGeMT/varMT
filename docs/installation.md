# Installation

Docker Compose is the recommended way to run VarMT. For a setup without Docker, see [Manual installation & CLI](manual-install.md).

## 1. Configure

```bash
cp .env.example .env
```

Set the values in `.env` (not tracked by Git):

| Variable | Purpose |
|---|---|
| `POSTGRES_PASSWORD` | Password of the VarMT database's admin user (`postgres`) |
| `VARMT_READER_PASSWORD` | Password of the `varmt_reader` user the web app connects as (read-only, except for adding search log rows) |
| `VARMT_PORT` | Host port for the UI (default 8502) |
| `KEYCLOAK_DB_PASSWORD` | Password of Keycloak's database |
| `KEYCLOAK_ADMIN_USERNAME` / `KEYCLOAK_ADMIN_PASSWORD` | First Keycloak administrator |
| `KEYCLOAK_PORT` | Host port for Keycloak (default 8180) |
| `KEYCLOAK_URL` | Address browsers open Keycloak at (default `http://localhost:8180`); keep it in line with `KEYCLOAK_PORT` |
| `VARMT_CLIENT_SECRET` | Shared secret between VarMT and Keycloak (generate with `openssl rand -hex 32`) |
| `VARMT_URL` | Address users open VarMT at (default `http://localhost:8502`); Keycloak only redirects back here after login |
| `VARMT_COOKIE_SECRET` | Signs the VarMT login cookie (generate with `openssl rand -hex 32`) |
| `SMTP_HOST` / `SMTP_PORT` | Mail server Keycloak sends verification emails through (port default 587) |
| `SMTP_FROM` | Sender address of those emails |
| `SMTP_STARTTLS` / `SMTP_AUTH` | Use STARTTLS / log in to the mail server (both default `true`) |
| `SMTP_USER` / `SMTP_PASSWORD` | Mail server login, if `SMTP_AUTH=true` |

Passwords, the Keycloak administrator, the client and the mail settings are only applied when the volumes and the realm are first created; changing them in `.env` later has no effect. Change them in the Keycloak admin console instead. `VARMT_CLIENT_SECRET` and `VARMT_URL` are also read by the app on every start, so if you change them in `.env`, change them in the console as well (*varmt realm → Clients → varmt*: *Credentials* tab for the secret, *Valid redirect URIs* for the URL).

## 2. Build and start

```bash
docker compose up -d --build
```

- The database is stored in the `varmt-db` named volume, so it survives container restarts and rebuilds
- On first start, PostgreSQL creates the `varmt` database
- Before the app starts, the one-off `admin` service creates any missing tables and the read-only `varmt_reader` user (setting its password from `.env`), then exits. `docker compose ps -a` shows it as `Exited (0)`; that is expected
- The web app connects as `varmt_reader`, which can only read the tables and add rows to the search log (`query_log`). The `postgres` password is only given to the `db` and `admin` containers, never to the app
- The database is only reachable from the containers, not from the host
- Keycloak runs in development mode (plain HTTP) and stores its data in the `keycloak-db` volume. Its admin console is at [http://localhost:8180](http://localhost:8180), reachable from this machine only
- On first start, Keycloak creates the `varmt` realm from `docker/keycloak/varmt-realm.json`. See [Authentication](authentication.md)

Stop with `docker compose down` (add `-v` only if you want to delete the database volumes, including all Keycloak accounts).

Run `docker compose up -d --build` again after changing `src/`, anything in `docker/` except the Keycloak realm, `environment.txt` or the `Dockerfile`; changes to `.env` or `docker-compose.yml` only need `docker compose up -d`.

## 3. Load data

Ingest at least one VCF and create the indexes; see [Data ingestion](ingestion.md).

## 4. Open the web UI

Browse to [http://localhost:8502](http://localhost:8502). Use **Log in** in the sidebar to sign in or register; see [Authentication](authentication.md).

If running on a remote server, set up an SSH tunnel:

```bash
ssh -L 1455:localhost:8502 user@server
```

Then open [http://localhost:1455](http://localhost:1455) on your local machine. For login to work through a tunnel, `VARMT_URL` must be the tunnelled address (`http://localhost:1455`), and Keycloak needs its own tunnel matching `KEYCLOAK_URL` (e.g. `-L 8180:localhost:8180`).

## Troubleshooting

- **Port already in use** when starting the containers: another service is bound to the host port. Set a different `VARMT_PORT` in `.env` (e.g. `8503`).
- **Streamlit shows "connection failed"**: ensure the containers are running and that `admin` exited with 0 (`docker compose ps -a`, `docker compose logs admin`), and that `POSTGRES_PASSWORD` in `.env` has not changed since the database volume was created (PostgreSQL only reads it on first initialization).
