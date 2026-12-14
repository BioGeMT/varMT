# Search log & rate limits

## Search log

Every search on Advanced Search is recorded in the `query_log` table: time, the user's Keycloak id (`sub`, not the email), search type (manual, CSV or VRS ID), chromosome, start, end, gene, VRS ID, whether it was allowed, and the number of variants returned. The app can add rows but cannot change or delete them.

To review the log, for example one user's searches or the most active users this week:

```bash
docker exec varmt-db-1 psql -U postgres -d varmt -c "SELECT queried_at, chromosome, start_position, end_position, gene_symbol, allowed, result_count FROM query_log WHERE user_id = '<sub>' ORDER BY queried_at DESC LIMIT 50"
docker exec varmt-db-1 psql -U postgres -d varmt -c "SELECT user_id, count(*) FROM query_log WHERE queried_at > now() - interval '7 days' GROUP BY user_id ORDER BY count DESC"
```

A user's `sub` is the *ID* shown in the Keycloak admin console (*varmt realm → Users → user*).

## Rate limits

Before each search, the app counts the user's allowed searches in rolling windows and blocks the search if a limit is reached. Blocked attempts are logged too but do not count toward the limits. The limits are set in `config/browser_policy.yml`:

```yaml
rate_limits:
  per_minute: 10   # last minute
  per_day: 200     # last 24 hours
  per_month: 2000  # last 30 days
```
