"""Per-user search log and rate limits against a disposable database."""

import uuid

from utils.query_log import rate_limit_message, log_query

LIMITS = {'per_minute': 2, 'per_day': 3, 'per_month': 4}  # Fixed test policy, independent of deployment configuration.


def new_user():
    return str(uuid.uuid4())


def log(conn, user_id, allowed=True, result_count=1):
    log_query(conn, user_id, 'manual', '17', 100, 200, 'BRCA1', allowed=allowed, result_count=result_count)


def log_at(conn, user_id, age):
    """Insert an allowed search made `age` ago (a PostgreSQL interval)."""
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO query_log (queried_at, user_id, search_type, chromosome, start_position, end_position, allowed)
            VALUES (now() - %s::interval, %s, 'manual', '17', 100, 200, TRUE)
        """, (age, user_id))
    conn.commit()


def test_log_records_search(db_conn):
    user_id = new_user()
    log_query(db_conn, user_id, 'csv', '17', 43044295, 43049294, None, allowed=True, result_count=7)
    with db_conn.cursor() as cur:
        cur.execute("SELECT search_type, chromosome, start_position, end_position, gene_symbol, allowed, result_count, queried_at IS NOT NULL FROM query_log WHERE user_id = %s", (user_id,))
        assert cur.fetchall() == [('csv', '17', 43044295, 43049294, None, True, 7, True)]


def test_under_limits_allows_search(db_conn):
    user_id = new_user()
    assert rate_limit_message(db_conn, user_id, LIMITS) is None
    log(db_conn, user_id)
    assert rate_limit_message(db_conn, user_id, LIMITS) is None


def test_per_minute_limit(db_conn):
    user_id = new_user()
    log(db_conn, user_id)
    log(db_conn, user_id)
    assert rate_limit_message(db_conn, user_id, LIMITS) == "You have reached the limit of 2 searches per minute. Please try again later."


def test_per_day_and_per_month_limits(db_conn):
    user_id = new_user()
    for _ in range(3):
        log_at(db_conn, user_id, '2 hours')
    assert "3 searches in 24 hours" in rate_limit_message(db_conn, user_id, LIMITS)

    user_id = new_user()
    for _ in range(4):
        log_at(db_conn, user_id, '2 days')
    assert "4 searches in 30 days" in rate_limit_message(db_conn, user_id, LIMITS)


def test_searches_older_than_30_days_are_ignored(db_conn):
    user_id = new_user()
    for _ in range(4):
        log_at(db_conn, user_id, '31 days')
    assert rate_limit_message(db_conn, user_id, LIMITS) is None


def test_blocked_attempts_do_not_count(db_conn):
    user_id = new_user()
    log(db_conn, user_id)
    for _ in range(5):
        log(db_conn, user_id, allowed=False, result_count=None)
    assert rate_limit_message(db_conn, user_id, LIMITS) is None


def test_limits_are_per_user(db_conn):
    busy_user, other_user = new_user(), new_user()
    log(db_conn, busy_user)
    log(db_conn, busy_user)
    assert rate_limit_message(db_conn, busy_user, LIMITS) is not None
    assert rate_limit_message(db_conn, other_user, LIMITS) is None
