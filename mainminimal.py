import time
from datetime import datetime, timedelta

import main


# Heures planifiees (heure de Paris)
SCHEDULED_TIMES = [(6, 0), (12, 0), (18, 0), (22, 0)]


def now_paris():
    return datetime.now(tz=main.PARIS_TZ)


def is_scheduled_time(now_dt, last_execution):
    in_window = any(now_dt.hour == h and now_dt.minute in (m, m + 1) for h, m in SCHEDULED_TIMES)
    if not in_window:
        return False

    if last_execution:
        delta = (now_dt - last_execution).total_seconds()
        if delta < 300:
            return False

    return True


def get_next_scheduled_time(now_dt):
    today = now_dt.date()
    for hour, minute in sorted(set(SCHEDULED_TIMES)):
        candidate = datetime.combine(
            today,
            datetime.min.time().replace(hour=hour, minute=minute),
            tzinfo=main.PARIS_TZ,
        )
        if candidate > now_dt:
            return candidate

    tomorrow = today + timedelta(days=1)
    first_hour, first_minute = sorted(set(SCHEDULED_TIMES))[0]
    return datetime.combine(
        tomorrow,
        datetime.min.time().replace(hour=first_hour, minute=first_minute),
        tzinfo=main.PARIS_TZ,
    )


def load_accounts():
    rows = main.read_sheet_data()
    if len(rows) < 2:
        return []

    header = rows[0]
    idx_username = header.index("Nom d'utilisateur apimo")
    idx_password = header.index("Mot de passe apimo")
    idx_id = 0

    accounts = []
    for i, row in enumerate(rows[1:], start=2):
        while len(row) <= max(idx_username, idx_password, idx_id):
            row.append("")

        user_id = row[idx_id]
        username = row[idx_username]
        password = row[idx_password]

        if not username or not password:
            continue
        if main.USER_TO_TOKEN and user_id not in main.USER_TO_TOKEN:
            continue

        accounts.append((i, username, password))

    return accounts


def run_login_batch():
    accounts = load_accounts()
    print(f"[{now_paris().strftime('%Y-%m-%d %H:%M:%S')}] Comptes a tester: {len(accounts)}")

    for row_number, username, password in accounts:
        driver = None
        try:
            driver = main.start_driver()
            print(f"- Ligne {row_number}: login {username}")
            main.login_auto(driver, username, password)
            print(f"  OK login {username}")
        except Exception as exc:
            print(f"  KO login {username}: {exc}")
        finally:
            if driver:
                try:
                    driver.quit()
                except Exception:
                    pass
            time.sleep(2)


if __name__ == "__main__":
    print("Planificateur minimal demarre (sans Telegram)")
    print("Heures: 06:00, 12:00, 18:00, 22:00 (Paris)")

    last_execution = None

    while True:
        now_dt = now_paris()

        if is_scheduled_time(now_dt, last_execution):
            print(f"\nExecution planifiee a {now_dt.strftime('%Y-%m-%d %H:%M:%S')}")
            run_login_batch()
            last_execution = now_dt

        next_run = get_next_scheduled_time(now_dt)
        print(f"Prochaine execution: {next_run.strftime('%Y-%m-%d %H:%M')}", end="\r")
        time.sleep(30)
