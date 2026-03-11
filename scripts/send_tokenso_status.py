#!/usr/bin/env python3
import json
import os
import re
import urllib.parse
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo


LOG_DIR = "/root/Tokenso/logs"
RUN_OUTPUT_LOG = "/root/Tokenso/run_main.log"
ENV_PATH = "/opt/opencode-telegram-bot/.env"
SCHEDULED_HOURS = {6, 12, 18, 22}
PARIS_TZ = ZoneInfo("Europe/Paris")
SUCCESS_MARKER = "Traitement termine avec succes"
FAIL_MARKER = "Echec apres"
TOTAL_MARKER = "Total utilisateurs :"
SUCCESS_COUNT_MARKER = "Succes :"
FAILED_COUNT_MARKER = "Echecs definitifs :"


def load_dotenv(file_path):
    env = {}
    with open(file_path, "r", encoding="utf-8") as file:
        for raw_line in file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            env[key.strip()] = value.strip()
    return env


def send_telegram_message(bot_token, chat_id, text):
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        if not body.get("ok"):
            raise RuntimeError(f"Telegram API error: {body}")


def latest_execution_log_path():
    if not os.path.isdir(LOG_DIR):
        return None
    candidates = []
    for name in os.listdir(LOG_DIR):
        if name.startswith("execution_") and name.endswith(".log"):
            full = os.path.join(LOG_DIR, name)
            try:
                mtime = os.path.getmtime(full)
            except OSError:
                continue
            candidates.append((mtime, full))
    if not candidates:
        return None
    candidates.sort(reverse=True)
    return candidates[0][1]


def parse_last_scheduled_run(log_path, target_hour):
    with open(log_path, "r", encoding="utf-8", errors="replace") as file:
        lines = file.read().splitlines()

    pattern = re.compile(r"EXECUTION PLANIFIEE - (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})")
    matches = []
    for idx, line in enumerate(lines):
        m = pattern.search(line)
        if not m:
            continue
        dt = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
        matches.append((idx, dt))

    if not matches and os.path.exists(RUN_OUTPUT_LOG):
        with open(RUN_OUTPUT_LOG, "r", encoding="utf-8", errors="replace") as file:
            lines = file.read().splitlines()
        matches = []
        for idx, line in enumerate(lines):
            m = pattern.search(line)
            if not m:
                continue
            dt = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
            matches.append((idx, dt))
        if matches:
            log_path = RUN_OUTPUT_LOG

    if not matches:
        return None, "Aucune execution planifiee detectee dans les logs."

    selected_index = None
    selected_dt = None
    for idx, dt in matches:
        if dt.hour == target_hour:
            selected_index = idx
            selected_dt = dt

    if selected_index is None:
        latest = matches[-1][1]
        return None, f"Aucune execution planifiee trouvee pour {target_hour:02d}h. Derniere: {latest}."

    next_index = len(lines)
    for idx, _ in matches:
        if idx > selected_index:
            next_index = idx
            break

    chunk = lines[selected_index:next_index]
    status = "UNKNOWN"
    if any(SUCCESS_MARKER in line for line in chunk):
        status = "SUCCESS"
    elif any(FAIL_MARKER in line for line in chunk):
        status = "FAILED"

    total_users, success_count, failed_count = parse_counts_in_chunk(chunk)

    if total_users is None and success_count is None and failed_count is None:
        alt_total, alt_ok, alt_ko = parse_counts_for_datetime(RUN_OUTPUT_LOG, selected_dt)
        total_users = alt_total
        success_count = alt_ok
        failed_count = alt_ko

    return {
        "status": status,
        "scheduled_dt": selected_dt,
        "log_path": log_path,
        "total_users": total_users,
        "success_count": success_count,
        "failed_count": failed_count,
    }, ""


def parse_counts_in_chunk(chunk):
    total_users = None
    success_count = None
    failed_count = None
    for line in chunk:
        if TOTAL_MARKER in line:
            try:
                total_users = int(line.split(TOTAL_MARKER, 1)[1].strip())
            except ValueError:
                pass
        elif SUCCESS_COUNT_MARKER in line:
            try:
                success_count = int(line.split(SUCCESS_COUNT_MARKER, 1)[1].strip())
            except ValueError:
                pass
        elif FAILED_COUNT_MARKER in line:
            try:
                failed_count = int(line.split(FAILED_COUNT_MARKER, 1)[1].strip())
            except ValueError:
                pass
    return total_users, success_count, failed_count


def parse_counts_for_datetime(log_path, scheduled_dt):
    if not os.path.exists(log_path):
        return None, None, None

    with open(log_path, "r", encoding="utf-8", errors="replace") as file:
        lines = file.read().splitlines()

    date_key = scheduled_dt.strftime("%Y-%m-%d %H:%M")
    start_idx = None
    for idx, line in enumerate(lines):
        if "EXECUTION PLANIFIEE -" in line and date_key in line:
            start_idx = idx

    if start_idx is None:
        return None, None, None

    end_idx = len(lines)
    for idx in range(start_idx + 1, len(lines)):
        if "EXECUTION PLANIFIEE -" in lines[idx]:
            end_idx = idx
            break

    return parse_counts_in_chunk(lines[start_idx:end_idx])


def build_message(run_info, note):
    now = datetime.now(PARIS_TZ).strftime("%Y-%m-%d %H:%M:%S")
    if run_info is None:
        return f"⚠️ Tokenso status\n{note}\nHeure notif: {now}"

    icon = "✅" if run_info["status"] == "SUCCESS" else "❌" if run_info["status"] == "FAILED" else "⚠️"
    return (
        f"{icon} Tokenso execution\n"
        f"Run planifie: {run_info['scheduled_dt'].strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Statut: {run_info['status']}\n"
        f"Resultat: {format_result_line(run_info)}\n"
        f"Log: {os.path.basename(run_info['log_path'])}\n"
        f"Notif: {now}"
    )


def format_result_line(run_info):
    total = run_info.get("total_users")
    ok = run_info.get("success_count")
    ko = run_info.get("failed_count")
    if total is None and ok is None and ko is None:
        return "indisponible"

    parts = []
    if total is not None:
        parts.append(f"total={total}")
    if ok is not None:
        parts.append(f"succes={ok}")
    if ko is not None:
        parts.append(f"echecs={ko}")
    return ", ".join(parts)


def main():
    env = load_dotenv(ENV_PATH)
    bot_token = env.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = env.get("TELEGRAM_ALLOWED_USER_ID", "")
    if not bot_token or not chat_id:
        raise RuntimeError("Missing TELEGRAM_BOT_TOKEN or TELEGRAM_ALLOWED_USER_ID in /opt/opencode-telegram-bot/.env")

    now = datetime.now(PARIS_TZ)
    target_hour = now.hour
    if target_hour not in SCHEDULED_HOURS:
        print(f"[{now.strftime('%Y-%m-%d %H:%M:%S')}] skip: hors fenetre d'envoi")
        return

    log_path = latest_execution_log_path()
    if not log_path:
        message = build_message(None, "Aucun fichier execution_*.log trouve.")
        send_telegram_message(bot_token, chat_id, message)
        return

    run_info, note = parse_last_scheduled_run(log_path, target_hour)
    message = build_message(run_info, note)
    send_telegram_message(bot_token, chat_id, message)
    print(f"[{now.strftime('%Y-%m-%d %H:%M:%S')}] sent: {run_info['status'] if run_info else 'WARNING'}")


if __name__ == "__main__":
    main()
