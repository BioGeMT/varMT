# Authentication

VarMT uses Keycloak for user accounts and login. The home page is public; Advanced Search requires login.

## Login flow

The sidebar of every page shows **Log in**, or the signed-in email and **Log out**. Logging in sends the browser to Keycloak's login page (where new users can register) and back to VarMT's `/oauth2callback`. Logging out ends both the VarMT and the Keycloak session, so the next login asks for the password again. Pages requiring login call `require_login()` in `src/utils/auth.py`.

To block a user, disable them in the Keycloak admin console (*Users → user → Enabled*).

- Streamlit reads its login settings from `.streamlit/secrets.toml`. In Docker, `docker/start.sh` writes this file (via `write_streamlit_secrets` in `docker/helpers.sh`) inside the container from `.env` on every start
- Browsers reach Keycloak at `KEYCLOAK_URL`, while the app container reaches it at `http://keycloak:8080`. `KC_HOSTNAME` and `KC_HOSTNAME_BACKCHANNEL_DYNAMIC` in `docker-compose.yml` make Keycloak advertise the public address to browsers and accept the internal one from the app

## Keycloak realm

`docker/keycloak/varmt-realm.json` defines the `varmt` realm, which holds VarMT's users separately from Keycloak's built-in `master` realm (used only for Keycloak administration):

- Self-registration with the email as username; one account per email
- Password policy: at least 12 characters, not equal to the username or email
- Account lockout after 5 failed logins (from 1 up to 15 minutes, unlocks automatically)
- The `varmt` client used by the Streamlit app: browser login only, redirects only to `VARMT_URL`, secret from `VARMT_CLIENT_SECRET`
- Email verification: registration asks only for email and name; users then click a link sent to their email and set their password there. Emails go through the mail server set by the `SMTP_*` variables, and the link points to `KEYCLOAK_URL`, so it must be reachable from where users open the email
- Password reset is off

The file is imported only if the realm does not exist yet. Later edits to the file do not change an existing realm: apply them in the admin console, or delete the realm and restart Keycloak (this also deletes its users).

## Testing email locally

Without a real mail server, run [Mailpit](https://mailpit.axllent.org/), which catches every email and shows it in a web inbox. Start it on the Compose network:

```bash
docker run -d --name mailpit --network varmt_default -p 127.0.0.1:8025:8025 axllent/mailpit
```

Set `SMTP_HOST=mailpit`, `SMTP_PORT=1025`, `SMTP_STARTTLS=false` and `SMTP_AUTH=false` in `.env`, and read the emails at [http://localhost:8025](http://localhost:8025). Remove it with `docker rm -f mailpit`.
