import configparser
import html
import json
import logging
import os
import random
import secrets
import shutil
import socket
import time
import threading
from datetime import datetime, timedelta
from urllib.parse import urlencode, urlparse
from urllib.request import Request as UrlRequest, urlopen
from zoneinfo import ZoneInfo
from typing import Optional

import pyautogui
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from google.oauth2 import service_account
from googleapiclient.discovery import build

try:
    from fastapi import FastAPI, HTTPException, Request as FastAPIRequest, Form
    from fastapi.responses import HTMLResponse, RedirectResponse, PlainTextResponse
    from pydantic import BaseModel
    import uvicorn
except Exception:
    FastAPI = None
    HTTPException = None
    FastAPIRequest = None
    Form = None
    HTMLResponse = None
    RedirectResponse = None
    PlainTextResponse = None
    BaseModel = object
    uvicorn = None

PARIS_TZ = ZoneInfo("Europe/Paris")

def now_paris():
    return datetime.now(tz=PARIS_TZ)


GOOGLE_PROJECT_ID = "facilitimo"
GOOGLE_CLIENT_EMAIL = "facilitimo@facilitimo.iam.gserviceaccount.com"
GOOGLE_PRIVATE_KEY = "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQC5FOeMzVxiEZ3/\nHTnrBvkzBh/ShLfESTeFEIj86PVcieyVBaU9lROF+Nd5eYyjaoKTMDLoe16f5PmE\nBJdleHL6DLiJF0wCo//g5rVoMVNDIQm1TwtIzEkrI/MjbOANB9FG/H/8gmnyEPbP\nkyny+p2yzaPs3YYmcbHRPt6X/MC6XjYbzG0FVg82+i1vES/WJ2NO4gjeLBniAHme\n6efRJrWx2bsQ1ls+QDWL1O1LD0IW/XZ+ypbHDOia4tghdb3Lbx3yQrRDq0J8HKuV\nZu+MjiiZvyIEF5+v3M3T8ufBZOFQRtt9Fxu7gADwVBcbezc+wSK2UCjkMlYr40Ac\nAgL0+DsHAgMBAAECggEADcaejX5jl/ETv39fZjz4o3GbQMIcI4IHneHjMF/uk1q4\nv0bSS8ki0N/6udHwQ+GTonz97QvxuRkD8W2eDzFt7Wqw+ZNAVxn527WQXxb8yYxV\n+qbNgjeiYpGkcUiTTKT+ULhOlm7mj9vvYvfjMXCx+DMSNnkumQHxaE+zpcBsX/Ku\naN/6+Nlp/c0JhjF0TfESow0snAx0Ctb8F9qr9ajNNZP22BjoNhyuKRIpfU5oaMNI\n2JXZblTPQqlHXO6MPirr+Sf/EHd7MgfTGKivw+vOXMCXRPlW4/nuBOzHVsYiDgMH\nuvPLtT0QufuWaHA2KNhYADWR3IiFfN1pnWBQS56isQKBgQD/AN1Yjsudgk9rCgbJ\ne3K5UnQ6BCJ5+9vM26QPsG23H9sbHAzFM/myQ71yyd1cOtTUwUuRK87XSV+lyPfk\nuNDdHjQ8vc1EVLMBsA/V7nhtCHGxsTjEaNxSLIZW5y1gO5qRL6Gmuyu07brti3ok\nAqyFuJC7tecuwQP0C/esO9mQRQKBgQC5zhT6mV4bQk96iWknTe7jFA4Z8Ixmu3mk\n856mrH2lVV7aGfTrNwwJA9mgh0m9LbrCEzZ+MnqL8NCoGdWjgUp8puzDR8557bxQ\nVrWl0EddSIOz1iUVJZTLEI2dXcK+ebGNRMWc1Qt0rhaR/1XaL3VyqbJNeikKYB51\nYDwAqJeQ2wKBgQDJL+tyxSaMXJVABCcaq5T19cHRTBXPXBAsblXgMvg89Jsvpk/E\n/p7QMHW1rOJCs//a4641GPUWEcOuzwIVqGLRMdVQ3wamFJUujbPQu1az32ekJAh/\nnaPGCW7r/XRlamEmjwfgvedb1fwXEmYJJzrqPZWjI38D+jCeSRrc/lNGaQKBgBVH\nxxtUiXSxyYyNRF/eCygy2dKavFnfyvTbeiY4x0MyXeS46FYwPc6ihEBgfk+Odz9X\nF/yoJ2TztdIq808AtdlE/QT4qmtIkTLaW3+cNTA35+2m7yRW443GXZHSdUV/hphZ\nchCeTeuVLLyX8+tDWD5DtUouXZj0nUhwNy8UIBfVAoGAe+LQkND3TmDvmCHF2Nkw\nW5Kloj5R+XS1SRcEsOwVw+Mn/WQLJj9bcNgpqTgpIx/UXcGf6Fzn3Lj+ILP+Yp/j\nQS7iyDheLowxebdjBjIOGjgE6cpVr1/XpQicBx+kwJU/LzeCtybshrBEB0j7RIKY\nfpZ0RHeBB+poDjuKuvITVkQ=\n-----END PRIVATE KEY-----\n"

# Projet 2 (nouveau)
GOOGLE_PROJECT_ID_2 = "aapimizy"
GOOGLE_CLIENT_EMAIL_2 = "facilitmo2@aapimizy.iam.gserviceaccount.com"
GOOGLE_PRIVATE_KEY_2 = "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQCdShzDejv6Z0Q6\n8DTYX2q0dQFM3hdHMXZ6PNOryTl5Wd+QPOW1THXdLahh0jJqTS0JDLoBnKGADSdz\nrsrwWtgnfgCjUKjmf+/hBsJl8xZ1AJ03crpb90c4to+a3r67YgF3TvHZq1iAWPc+\nLsDFwoZAMKcsmCsvjCQeWLcA7HJxidA8PAtEF/+K7XPa8HtUvc84Gdg/++l3QLb0\nOfYTagCNVigLd6NWbVsJkirbYv9QQRZzFoLeVps/dUc+1Dlnut+Pqp2Uliz/SSE2\nyZt/MaDasCHUK0CamFWAAHfCBxqo+X9+N2UMb6W2VxeydMmRokDp9dLeM6hAuNdT\n6SijBcxnAgMBAAECggEAN/FrsJURrxq6mFHmIc0yKRPyjfHyCpbLomdvC8sKv6AZ\nFXarZuPWif/aw0wdNVTUv0LBB6C7ik1jalBRitJszgMRXATsxercGUerrdIbeyro\nQBf0s5AMS14XToiKAyC1D8fK2lYIqMG70miTlOL+l+cWFpTay1MHZ6m7ET+H5tyE\nFiHd3/0nNmeqc+qkaJmbbAp66dyknIbcN0f/4G1jbUrXJrHgt4Fz1UcQsYxY1Kmz\ngsedBQaXQB8Dbk2SNi3dvdrTdt3qa0K5+eN2Rcxni+S33rXE6Mf0acHNdGRJjRG3\np1YMMDQtNWPHxDcyRgU7/vNMXHRXV5Sv4tcHHUtXAQKBgQDQQZLJl5JXSnXPaOwC\npsoJiAM3Emkp+Q5oA0h2CHxWMdR0NjwboPwA13eXjzDzWtnhyQ+EVGc+Dlu0KOZq\nPL+gqSWQ/0S7kqqmmaC2j41Gn/0ymsjiFbYOthyirqHcob4v+Rg/FOy4IzbL3ubb\nm+LMrX+zW2rmmJj5SmwCj183AQKBgQDBWVZrex8xQnvnusr9ep/p+nbFrjqUYlsW\n+kEYXKAYvI6vQLbBoey9F4hMPoFThuPRg1bvBjgLTYf0f431Qio5j3tD/n1BVFAX\n3LeNNZgR8DCVg2DYyGgdSdMPO3O30mb21aTsExW5GVFXzZG8MfibiRnAB8xd00k0\n1Sbp2vmrZwKBgGfC1C0HDQ3a9pnRsA2eJnnbP6bX0HfuNGRUhmzwy2pyx2TjhM1L\nR2Pv9xEXcg8+C+L4N3f6SbpckwpPeoYiIGQfAq2c0hUW/Vmmn7F2ErDGk/P7tO0Y\nXi40RE417kWsfMMQPClp9ovEV8/6DlIK+FR8eWzWtouQKl/C2c/ouUsBAoGASxbT\nBTLvzkWvsTNOGltBN7FZ5zPe9DmufqH6Hef7FSBFmbJcR58HPfihqlqsBzBf0cJc\nRL/5jAo0PrQ7AYEMvQYILUPsiS6hXGMPtfuWb4EEnUxElGxgYt+E5GmGa2F/M2WN\ng1F2Iki+2oavjpMppd387iMZL2cbCzWswy2TwQkCgYEAxnRWGqsJ/ef0sfuHqDsl\ndqQrC5GV6n7FalziiCo6UREXz76bFvaHzpg1/BvUDeovfnzJdnHjTcKTsLT5Xv3c\nnPcurXzwnFQIR5hAEnCEej2PGyZ+SmEvkzxzSz0p4XxKzwNIJ9ikz3rXKNvUxkbW\nXxiGK1M8PGDfySM1l5yZJVk=\n-----END PRIVATE KEY-----\n"

# Projet 3 (nouveau)
GOOGLE_PROJECT_ID_3 = "steady-beaker-467609-e6"
GOOGLE_CLIENT_EMAIL_3 = "facilitimo3@steady-beaker-467609-e6.iam.gserviceaccount.com"
GOOGLE_PRIVATE_KEY_3 = "-----BEGIN PRIVATE KEY-----\nMIIEvgIBADANBgkqhkiG9w0BAQEFAASCBKgwggSkAgEAAoIBAQDHlmA5WKkgkUK8\n/+QqCfO2n2+lhbpRPnvt59u070Wp1OWiJWjiZ38pKeg9t0cHPxNe4hWrdMmr3x0h\nCBjXp742HWrHScU+10j64/QzEOFAWsEE3sw3mxX8S6TiG8mpFodU/mHxgkuNY8TJ\nJX6Hf8QO8Kqn2R+YnX1J5hk6oZDRSWz6cB+TUVsVHwS33GfXbjfw3ZkqXYDPdb9y\nxjqHh8ReCZReX+nnEI59e3TiTsg8kQNRRiPDoqtVEXUfOnc1wc4PUe+zGU5edElH\npAZ31qQ7qLa3JBdGByvex9Bp45vFNpzFAr2Cv2ujnyZNGgAV0DlsPgmd3xOO7LIG\nyi/rqcgnAgMBAAECggEAMbDGNzDUNrgDqiN5bl/47exG8ypWp1iLqUETCbqSmQRY\nwaRXtxp2Zcy5tffV9r9k9rgKFhxnA2PykCFAchygtj9fsMs0kP8ve8taJoaa1hdi\nO/CuXl+9uwkoPWUWsYLa4bXNs7+xSLvgqAWuOVT9foy7qDtd6vS21zmy6U6FTB1v\ntpOqRIKH20hW/ytXITuF9NCEveiegVUxONSQyhRqT+NVllrXcK4u+OG9EME3KMNY\n/9sxcCWubn0+vO07DpkpOGi3bzTJJlWswYxZnG5F3g9Zq/q9Ynfu4OZjHg3JzCzl\nJWxRvtEttFQD7QNkovSw+rlrop08m5bOWVZou0W/NQKBgQDjLDreFwVMXQnoc2Bq\n7CT+MI5ZN+MA5GOUwrRGG0l8z6u8W64vGAlWyAnB/piagPNQnnOt8oR//CXqAYpy\neDZhWxGtMhTalbqPbk/BtFs4F4q/63PEOBC/sixcjydENBpzkyeanN8wpchUcl53\nVB+jgtciE4kAnf8AIo02UxAr2wKBgQDg6gcVaRyhO1rGoB9J9D4POBmxPEDdefAO\nfj5AqhKr/xYkfJiVGy0I++cq/mk251/SY230o4OYANXvasl1o0zfdP/NJY0afA+S\nBm9qwm7HnULcyO/GhOiaNdQdi/GeWeksIa422F5J23223CXALsBMvpIhsYfsoTf4\nehwCjVHMpQKBgQDA8Vn2MvsvBn5ZzVSAu5wXwEnGgO7uXQwu1seiG57owMENs5hX\nK0UTTcbr2z7lSsxdFpcNkEL1KMVS4Igj/PHC8kQrI7QOisju9TQMQxCOrYAMzP+A\nElY3Wi7PVk51YQNuUfd7G+18NfHVt2WAWBSfHYt2x7y+p3JjPPVOxHGhrQKBgGSw\nACnSm5GGe9XtuvQlll7D06Snf7Zmr1QdqgrS2HcNREFjUf92YgvikZOKv1ln7VrH\nTmM1jGTRAvUijjvOtkxXGWkihW+02Feb7+cQUf2k5ljmz4jE2UioDmSH0Mv+Hke2\ncEJ3TIat7zKcjX3isA3rRoo06s/BQMhJCh8OWu9NAoGBALgO9aMGczfpSQJQNizw\n+6pBygM+ELdNBv/J3ph8GlbXdYL291lF3jOG0s8lF66WnNi7b4LvHpI7Jf9M31q3\njRja0Ug0TO+cUDW3YbWE/DpyMc1abr5M7x7s2A2j1I/9LzrYBbKspzuNMRNNJdmp\nzLFd1HDIxVQ5RsvCkur49ZtR\n-----END PRIVATE KEY-----\n"


LOGIN_URL = "https://espace-client.ubiflow.net/login"
SPREADSHEET_ID = "1GYBvu6ebOtinuKTEMmrVueFBNwygKUcWeVSGQKp2VHA"
#SPREADSHEET_ID = "1SxmrzB3bUixOuKEZ8BZjn3uhMWt4az4pZzqOA93We10"
SHEET_NAME = "Sheet1"

USER_TO_TOKEN = {
    "piquetmatthieudefault9-4c93-b7bd-d44b6443ea8a",
    "piquetjuliedefaulte-4b0a-9a55-15c484c941eb",
    "zerbibdandefaultf-432a-bd75-bfcb939b1ceb",
    "hassounelisedefault4-4df7-b259-eb165b3c3855",
    "forestierflorencedefaulte08dd1fec230",
    "9pde16bf-0951-441f-8377-ea3865bf5ac2",
    "portalarieldefault90992a045432",
    "moralyjohanadefault4bbdbb88f63e",
    "765d9a61-d7eb-4dbe-98ee-3ae5773943ae",

}

def env_or_default(name, default):
    """Retourne la variable d'env si non vide, sinon la valeur par defaut."""
    value = os.environ.get(name)
    if value is None:
        return default
    if isinstance(value, str) and value.strip() == "":
        return default
    return value


LOGIN_USERNAME_SELECTOR = env_or_default(
    "LOGIN_USERNAME_SELECTOR",
    "div.el-form-item:nth-child(1) > div:nth-child(2) > div:nth-child(1) > div:nth-child(1) > input:nth-child(1)",
)
LOGIN_PASSWORD_SELECTOR = env_or_default(
    "LOGIN_PASSWORD_SELECTOR",
    "body > div.Login > section > main > form > div:nth-child(2) > div > div > div > input",
)
LOGIN_SUBMIT_SELECTOR = env_or_default(
    "LOGIN_SUBMIT_SELECTOR",
    "body > div.Login > section > main > form > button",
)
LOGIN_WAIT_TIMEOUT = int(env_or_default("LOGIN_WAIT_TIMEOUT", "25"))

# Heures planifiees d'execution (hour, minute)
SCHEDULED_TIMES = [(6, 0), (12, 0), (18, 0), (22, 0)]

LOGOUT_URL = env_or_default("LOGOUT_URL", "")
LOGOUT_SELECTOR = env_or_default(
    "LOGOUT_SELECTOR",
    "body > section > header > div > div.HeaderItems > div > button",
)
LOGOUT_MENU_SELECTOR = env_or_default(
    "LOGOUT_MENU_SELECTOR",
    "#dropdown-menu-1048 > li:nth-child(5)",
)

# API server config (optional)
ENABLE_API = env_or_default("ENABLE_API", "0").strip().lower() in ("1", "true", "yes")
API_HOST = env_or_default("API_HOST", "0.0.0.0")
API_PORT = int(env_or_default("API_PORT", "8000"))
API_ALLOWLIST_ONLY = env_or_default("API_ALLOWLIST_ONLY", "0").strip().lower() in ("1", "true", "yes")
AUTO_RUN_ON_START = env_or_default("AUTO_RUN_ON_START", "0").strip().lower() in ("1", "true", "yes")
ENABLE_LOG_WEB = env_or_default("ENABLE_LOG_WEB", "0").strip().lower() in ("1", "true", "yes")
LOG_WEB_HOST = env_or_default("LOG_WEB_HOST", "0.0.0.0")
LOG_WEB_PORT = int(env_or_default("LOG_WEB_PORT", "8765"))
LOG_WEB_USER = env_or_default("LOG_WEB_USER", "admin")
LOG_WEB_PASSWORD = env_or_default("LOG_WEB_PASSWORD", "change-me")
LOG_WEB_SESSION_TTL = int(env_or_default("LOG_WEB_SESSION_TTL", "43200"))
TELEGRAM_BOT_TOKEN = env_or_default("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = env_or_default("TELEGRAM_CHAT_ID", "").strip()
TELEGRAM_FALLBACK_ENV_PATH = env_or_default("TELEGRAM_FALLBACK_ENV_PATH", "/opt/opencode-telegram-bot/.env")

# Proxy config (optional)
PROXY_LIST_PATH = env_or_default("PROXY_LIST_PATH", "proxies.txt")
PROXY_DEFAULT_TYPE = env_or_default("PROXY_DEFAULT_TYPE", "http")
PROXY_SOURCE = env_or_default("PROXY_SOURCE", "proxyscrape")
PROXY_PROTOCOL = env_or_default("PROXY_PROTOCOL", "http")
PROXY_COUNTRY = env_or_default("PROXY_COUNTRY", "FR,BE,CH,LU")
PROXY_TIMEOUT_MS = int(env_or_default("PROXY_TIMEOUT_MS", "10000"))
PROXY_REFRESH_MINUTES = int(env_or_default("PROXY_REFRESH_MINUTES", "60"))

_LOG_WEB_SESSIONS = {}
_TELEGRAM_CONFIG_CACHE = None


GOOGLE_CREDENTIALS_LIST = [
    {
        "type": "service_account",
        "project_id": GOOGLE_PROJECT_ID,
        "client_email": GOOGLE_CLIENT_EMAIL,
        "private_key": GOOGLE_PRIVATE_KEY,
        "token_uri": "https://oauth2.googleapis.com/token",
    },
    {
        "type": "service_account",
        "project_id": GOOGLE_PROJECT_ID_2,
        "client_email": GOOGLE_CLIENT_EMAIL_2,
        "private_key": GOOGLE_PRIVATE_KEY_2,
        "token_uri": "https://oauth2.googleapis.com/token",
    },
    {
        "type": "service_account",
        "project_id": GOOGLE_PROJECT_ID_3,
        "client_email": GOOGLE_CLIENT_EMAIL_3,
        "private_key": GOOGLE_PRIVATE_KEY_3,
        "token_uri": "https://oauth2.googleapis.com/token",
    },
]

current_credential_index = 0


def get_sheets_service():
    """Cree un service Google Sheets avec rotation des credentials."""
    global current_credential_index
    creds_info = GOOGLE_CREDENTIALS_LIST[current_credential_index]
    current_credential_index = (current_credential_index + 1) % len(GOOGLE_CREDENTIALS_LIST)

    creds = service_account.Credentials.from_service_account_info(
        creds_info,
        scopes=["https://www.googleapis.com/auth/spreadsheets"],
    )
    # Disable discovery cache to avoid oauth2client file_cache warning.
    return build("sheets", "v4", credentials=creds, cache_discovery=False)


def setup_logging():
    """Configure le systeme de logging avec double sortie (console + fichier)."""
    os.makedirs("logs", exist_ok=True)
    log_filename = f"logs/execution_{now_paris().strftime('%Y%m%d_%H%M%S')}.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(log_filename, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    
    return logging.getLogger(__name__), log_filename


def cleanup_old_logs():
    """Nettoie les anciens fichiers logs, ne garde que les 3 plus recents."""
    logs_dir = "logs"
    if not os.path.exists(logs_dir):
        return
    
    log_files = [f for f in os.listdir(logs_dir) if f.startswith("execution_") and f.endswith(".log")]
    log_files.sort(key=lambda x: os.path.getmtime(os.path.join(logs_dir, x)), reverse=True)
    
    for log_file in log_files[3:]:
        try:
            os.remove(os.path.join(logs_dir, log_file))
            print(f"  🗑️  Log supprime: {log_file}")
        except Exception as e:
            print(f"  ⚠️  Impossible de supprimer {log_file}: {e}")


def load_simple_env_file(file_path):
    values = {}
    if not os.path.exists(file_path):
        return values
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip()
    except Exception:
        return {}
    return values


def resolve_telegram_config():
    global _TELEGRAM_CONFIG_CACHE
    if _TELEGRAM_CONFIG_CACHE is not None:
        return _TELEGRAM_CONFIG_CACHE

    token = TELEGRAM_BOT_TOKEN
    chat_id = TELEGRAM_CHAT_ID

    if not token or not chat_id:
        env_values = load_simple_env_file(TELEGRAM_FALLBACK_ENV_PATH)
        token = token or env_values.get("TELEGRAM_BOT_TOKEN", "").strip()
        chat_id = chat_id or env_values.get("TELEGRAM_ALLOWED_USER_ID", "").strip()

    _TELEGRAM_CONFIG_CACHE = (token, chat_id)
    return _TELEGRAM_CONFIG_CACHE


def has_telegram_config():
    token, chat_id = resolve_telegram_config()
    return bool(token and chat_id)


def send_telegram_message(text):
    """Envoie un message Telegram si la configuration est disponible."""
    bot_token, chat_id = resolve_telegram_config()
    if not bot_token or not chat_id:
        return False
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = urlencode({"chat_id": chat_id, "text": text}).encode("utf-8")
    req = UrlRequest(url, data=payload, headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urlopen(req, timeout=15) as resp:
            return 200 <= getattr(resp, "status", 200) < 300
    except Exception as exc:
        print(f"⚠️  Telegram non envoye: {exc}")
        return False


def send_telegram_status_notification(started_at, finished_at, success, label, summary=None):
    """Envoie la notification Telegram a la fin reelle de l'execution."""
    if not has_telegram_config():
        return

    status = "✅ SUCCES" if success else "❌ ECHEC"
    lines = [
        f"{status} - {label}",
        f"Debut: {started_at.strftime('%Y-%m-%d %H:%M:%S')} (Paris)",
        f"Fin: {finished_at.strftime('%Y-%m-%d %H:%M:%S')} (Paris)",
    ]

    if isinstance(summary, dict):
        total_users = summary.get("total_users")
        success_count = summary.get("success_count")
        fail_count = summary.get("fail_count")
        if total_users is not None or success_count is not None or fail_count is not None:
            lines.append(
                f"Resultat: total={total_users if total_users is not None else '?'} "
                f"succes={success_count if success_count is not None else '?'} "
                f"echecs={fail_count if fail_count is not None else '?'}"
            )

    send_telegram_message("\n".join(lines))


def is_scheduled_time(now, last_execution):
    """
    Verifie si on doit executer maintenant.
    - Heures planifiees: 22h10, 5h55, 11h55, 18h55
    - Tolerance: 1 minute (XX:00 a XX:01)
    - Evite les doubles executions
    """
    in_window = any(
        now.hour == h and now.minute in (m, m + 1) for h, m in SCHEDULED_TIMES
    )
    if not in_window:
        return False
    
    if last_execution:
        delta = (now - last_execution).total_seconds()
        if delta < 300:  # 5 minutes
            return False
    
    return True


def get_next_scheduled_time(now):
    """Calcule la prochaine heure d'execution planifiee."""
    today = now.date()
    
    scheduled_times = sorted(set(SCHEDULED_TIMES))
    for hour, minute in scheduled_times:
        next_time = datetime.combine(
            today, datetime.min.time().replace(hour=hour, minute=minute), tzinfo=PARIS_TZ
        )
        if next_time > now:
            return next_time
    
    tomorrow = today + timedelta(days=1)
    return datetime.combine(
        tomorrow,
        datetime.min.time().replace(hour=scheduled_times[0][0], minute=scheduled_times[0][1]),
        tzinfo=PARIS_TZ,
    )


def run_scheduled_task(driver, logger, run_label, max_retries=2):
    """
    Execute process_all_users avec retry et logging complet.
    Retourne: (success: bool, driver: WebDriver)
    """
    attempt = 0
    started_at = now_paris()
    last_summary = None
    
    while attempt < max_retries:
        attempt += 1
        logger.info(f"{'='*60}")
        logger.info(f"🚀 Tentative {attempt}/{max_retries} - Debut du traitement")
        logger.info(f"{'='*60}")
        
        try:
            driver, last_summary = process_all_users(driver)
            
            logger.info(f"✅ Traitement termine avec succes (tentative {attempt})")
            
            cleanup_old_logs()
            
            finished_at = now_paris()
            send_telegram_status_notification(started_at, finished_at, True, run_label, summary=last_summary)
            return True, driver
            
        except Exception as e:
            logger.error(f"❌ Erreur lors de la tentative {attempt}: {e}")
            logger.exception("Details de l'erreur:")
            
            if attempt < max_retries:
                logger.warning(f"⏳ Nouvelle tentative dans 30 secondes...")
                time.sleep(30)
                
                try:
                    driver.quit()
                except:
                    pass
                driver = start_driver()
            else:
                logger.error(f"💔 Echec apres {max_retries} tentatives")
                finished_at = now_paris()
                send_telegram_status_notification(started_at, finished_at, False, run_label, summary=last_summary)
                return False, driver
    
    finished_at = now_paris()
    send_telegram_status_notification(started_at, finished_at, False, run_label, summary=last_summary)
    return False, driver


def read_sheet_data():
    """Lit toutes les donnees du Google Sheet."""
    service = get_sheets_service()
    result = service.spreadsheets().values().get(
        spreadsheetId=SPREADSHEET_ID,
        range="A:Q",
    ).execute()
    return result.get("values", [])


def update_bearer_cell(row_number, token):
    """Met a jour Bearer et DateToken pour une ligne donnee."""
    service = get_sheets_service()
    now = now_paris().strftime("%Y-%m-%d %H:%M:%S")
    cell_range = f"P{row_number}:Q{row_number}"
    service.spreadsheets().values().update(
        spreadsheetId=SPREADSHEET_ID,
        range=cell_range,
        valueInputOption="RAW",
        body={"values": [[token, now]]},
    ).execute()
    print(f"  Bearer et DateToken mis a jour pour la ligne {row_number}")


def get_default_firefox_profile_path():
    """Retourne le chemin du profil Firefox par defaut (si detecte)."""
    import platform

    if platform.system() == "Windows":
        base_dir = os.path.join(os.environ.get("APPDATA", ""), "Mozilla", "Firefox")
    else:
        snap_dir = os.path.expanduser("~/snap/firefox/common/.mozilla/firefox")
        base_dir = snap_dir if os.path.exists(snap_dir) else os.path.expanduser("~/.mozilla/firefox")

    ini_path = os.path.join(base_dir, "profiles.ini")
    if not os.path.exists(ini_path):
        return None

    config = configparser.ConfigParser()
    config.read(ini_path, encoding="utf-8")

    for section in config.sections():
        if not section.lower().startswith("profile"):
            continue
        if config.getint(section, "Default", fallback=0) != 1:
            continue
        path_value = config.get(section, "Path", fallback="").strip()
        if not path_value:
            continue
        is_relative = config.getint(section, "IsRelative", fallback=1) == 1
        return os.path.join(base_dir, path_value) if is_relative else path_value

    return None


def fetch_proxyscrape_list():
    countries = [c.strip().upper() for c in PROXY_COUNTRY.split(",") if c.strip()]
    country_param = ",".join(countries) if countries else "all"
    protocol = PROXY_PROTOCOL.lower()
    url = (
        "https://api.proxyscrape.com/v2/?request=displayproxies"
        f"&protocol={protocol}&timeout={PROXY_TIMEOUT_MS}"
        f"&country={country_param}&ssl=all&anonymity=all"
    )
    req = UrlRequest(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=15) as resp:
        data = resp.read().decode("utf-8", errors="ignore")
    return [line.strip() for line in data.splitlines() if line.strip()]


def maybe_refresh_proxies():
    if PROXY_SOURCE.lower() != "proxyscrape":
        return
    if not PROXY_LIST_PATH:
        return
    try:
        if os.path.exists(PROXY_LIST_PATH):
            age_seconds = time.time() - os.path.getmtime(PROXY_LIST_PATH)
            if age_seconds < PROXY_REFRESH_MINUTES * 60:
                return
        proxies = fetch_proxyscrape_list()
        if not proxies:
            print("⚠️  Aucune proxy recuperee depuis ProxyScrape.")
            return
        with open(PROXY_LIST_PATH, "w", encoding="utf-8") as f:
            for item in proxies:
                f.write(item + "\n")
        print(f"📥 Proxies maj depuis ProxyScrape: {len(proxies)}")
    except Exception as exc:
        print(f"⚠️  Echec maj proxies ProxyScrape: {exc}")


def load_proxies():
    if not PROXY_LIST_PATH or not os.path.exists(PROXY_LIST_PATH):
        return []
    proxies = []
    with open(PROXY_LIST_PATH, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            proxies.append(line)
    return proxies


def parse_proxy(value):
    if "://" not in value:
        value = f"{PROXY_DEFAULT_TYPE}://{value}"
    parsed = urlparse(value)
    if not parsed.hostname or not parsed.port:
        return None
    if parsed.username or parsed.password:
        return None
    return {
        "scheme": (parsed.scheme or PROXY_DEFAULT_TYPE).lower(),
        "host": parsed.hostname,
        "port": parsed.port,
    }


def apply_proxy_to_options(firefox_options):
    maybe_refresh_proxies()
    proxies = load_proxies()
    if not proxies:
        return

    def probe_proxy(proxy_info):
        scheme = proxy_info["scheme"]
        if scheme not in ("http", "https"):
            return True
        proxy_url = f"{scheme}://{proxy_info['host']}:{proxy_info['port']}"
        handler = __import__("urllib.request", fromlist=["ProxyHandler"]).ProxyHandler(
            {"http": proxy_url, "https": proxy_url}
        )
        opener = __import__("urllib.request", fromlist=["build_opener"]).build_opener(handler)
        req = UrlRequest(LOGIN_URL, headers={"User-Agent": "Mozilla/5.0"})
        try:
            with opener.open(req, timeout=8) as resp:
                return getattr(resp, "status", 200) < 500
        except Exception:
            return False

    candidates = proxies[:]
    random.shuffle(candidates)

    selected_proxy = None
    for selected in candidates[:8]:
        proxy = parse_proxy(selected)
        if not proxy:
            continue
        if probe_proxy(proxy):
            selected_proxy = proxy
            break

    if not selected_proxy:
        print("⚠️  Aucun proxy valide teste; demarrage sans proxy.")
        return

    scheme = selected_proxy["scheme"]
    host = selected_proxy["host"]
    port = selected_proxy["port"]

    firefox_options.set_preference("network.proxy.type", 1)
    if scheme in ("http", "https"):
        firefox_options.set_preference("network.proxy.http", host)
        firefox_options.set_preference("network.proxy.http_port", port)
        firefox_options.set_preference("network.proxy.ssl", host)
        firefox_options.set_preference("network.proxy.ssl_port", port)
    elif scheme in ("socks", "socks5"):
        firefox_options.set_preference("network.proxy.socks", host)
        firefox_options.set_preference("network.proxy.socks_port", port)
        firefox_options.set_preference("network.proxy.socks_version", 5)
    else:
        print(f"⚠️  Type de proxy non supporte: {scheme}")
        return

    firefox_options.set_preference("network.proxy.no_proxies_on", "")
    print(f"🧩 Proxy actif: {scheme}://{host}:{port}")


def start_driver():
    """Demarre Firefox avec le profil par defaut si possible."""
    options = Options()
    apply_proxy_to_options(options)

    def is_elf_binary(path):
        try:
            with open(path, "rb") as f:
                return f.read(4) == b"\x7fELF"
        except Exception:
            return False

    def resolve_firefox_binary():
        # If FIREFOX_PATH is set but not a real binary (e.g. wrapper script), try to resolve.
        env_path = os.environ.get("FIREFOX_PATH")
        if env_path and os.path.exists(env_path):
            if is_elf_binary(env_path):
                return env_path
        # Try common locations (snap/apt/esr/dev build)
        candidates = [
            "/snap/firefox/current/usr/lib/firefox/firefox",
            "/usr/lib/firefox/firefox",
            "/usr/lib/firefox-esr/firefox",
            "/opt/firefox/firefox",
            os.path.expanduser("~/firefox/firefox"),
        ]
        for path in candidates:
            if os.path.exists(path) and is_elf_binary(path):
                return path
        # Fallback to which firefox if it points to a real binary
        which_path = shutil.which("firefox")
        if which_path and os.path.exists(which_path) and is_elf_binary(which_path):
            return which_path
        return None

    firefox_path = resolve_firefox_binary()
    if firefox_path:
        options.binary_location = firefox_path

    profile_dir = os.environ.get("FIREFOX_PROFILE_DIR") or get_default_firefox_profile_path()
    if profile_dir:
        options.profile = profile_dir

    log_path = os.path.join("logs", f"geckodriver_{now_paris().strftime('%Y%m%d_%H%M%S')}.log")
    service = Service(log_output=log_path)
    try:
        driver = webdriver.Firefox(options=options, service=service)
    except Exception as exc:
        # Retry without a custom/default profile (profile lock or snap issues)
        if profile_dir:
            print(f"⚠️  Echec Firefox avec profil ({exc}); retry sans profil...")
            options.profile = None
            driver = webdriver.Firefox(options=options, service=service)
        else:
            raise
    try:
        driver.maximize_window()
    except Exception:
        try:
            driver.set_window_size(1280, 900)
        except Exception:
            pass
    return driver


def wait_for_login_fields(driver):
    """Attend les champs de login."""
    wait = WebDriverWait(driver, LOGIN_WAIT_TIMEOUT)
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, LOGIN_USERNAME_SELECTOR)))
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, LOGIN_PASSWORD_SELECTOR)))


def find_visible_element(driver, selector):
    """Retourne le premier element visible pour un selecteur."""
    elems = driver.find_elements(By.CSS_SELECTOR, selector)
    for elem in elems:
        if elem.is_displayed():
            return elem
    return None


def fill_input(driver, selector, value):
    """Remplit un champ en verifiant la valeur effective."""
    WebDriverWait(driver, LOGIN_WAIT_TIMEOUT).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
    )
    elem = find_visible_element(driver, selector)
    if elem is None:
        raise RuntimeError(f"Champ introuvable ou non visible: {selector}")
    elem.clear()
    elem.click()
    elem.send_keys(value)
    time.sleep(random.uniform(0.2, 0.4))
    current = elem.get_attribute("value") or ""
    if current != value:
        driver.execute_script("arguments[0].value = arguments[1];", elem, value)
    driver.execute_script(
        "arguments[0].dispatchEvent(new Event('input', {bubbles:true}));"
        "arguments[0].dispatchEvent(new Event('change', {bubbles:true}));"
        "arguments[0].dispatchEvent(new Event('blur', {bubbles:true}));",
        elem,
    )
    return elem


def ensure_on_login_page(driver):
    """Si l'URL n'est pas /login, declenche une deconnexion si possible."""
    if "/login" in (driver.current_url or ""):
        return
    if LOGOUT_URL or LOGOUT_SELECTOR:
        print("Page non login detectee, deconnexion avant de continuer...")
        logout(driver)
        time.sleep(2)


def login_auto(driver, username, password):
    """Login automatique avec Selenium."""
    driver.get(LOGIN_URL)
    ensure_on_login_page(driver)
    wait_for_login_fields(driver)

    fill_input(driver, LOGIN_USERNAME_SELECTOR, username)
    time.sleep(random.uniform(0.2, 0.5))
    fill_input(driver, LOGIN_PASSWORD_SELECTOR, password)

    time.sleep(random.uniform(0.6, 1.2))
    WebDriverWait(driver, LOGIN_WAIT_TIMEOUT).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, LOGIN_SUBMIT_SELECTOR))
    )
    focus_firefox_window()
    time.sleep(0.5)

    login_success = click_login_button_with_retry(
        driver,
        username,
        password,
        max_attempts=7,
    )
    
    if not login_success:
        print("⚠ Attention: Le login peut avoir echoue (URL inchangee)")
    
    print("Login envoye!")


def focus_firefox_window(title_substr="Firefox"):
    """Met la fenetre Firefox au premier plan (Windows)."""
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        EnumWindows = user32.EnumWindows
        EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
        GetWindowTextW = user32.GetWindowTextW
        GetWindowTextLengthW = user32.GetWindowTextLengthW
        IsWindowVisible = user32.IsWindowVisible
        SetForegroundWindow = user32.SetForegroundWindow

        matches = []

        def enum_proc(hwnd, lparam):
            if not IsWindowVisible(hwnd):
                return True
            length = GetWindowTextLengthW(hwnd)
            if length == 0:
                return True
            buff = ctypes.create_unicode_buffer(length + 1)
            GetWindowTextW(hwnd, buff, length + 1)
            title = buff.value
            if title_substr.lower() in title.lower():
                matches.append(hwnd)
            return True

        EnumWindows(EnumWindowsProc(enum_proc), 0)
        if matches:
            SetForegroundWindow(matches[0])
            time.sleep(0.2)
    except Exception:
        pass


def detect_login_failure_reason(driver):
    """Retourne la cause probable d'un echec de login quand l'URL ne change pas."""
    try:
        body_text = (driver.find_element(By.TAG_NAME, "body").text or "").lower()
    except Exception:
        body_text = ""

    invalid_markers = [
        "votre login ou votre mot de passe ne sont pas reconnus",
        "mot de passe",
        "not recognized",
        "invalid",
        "incorrect",
    ]
    if any(marker in body_text for marker in invalid_markers):
        return "invalid_credentials"

    try:
        recaptcha_frames = driver.find_elements(By.CSS_SELECTOR, 'iframe[src*="recaptcha"]')
    except Exception:
        recaptcha_frames = []
    if recaptcha_frames:
        return "captcha"

    return "unknown"


def click_login_button_with_retry(driver, username, password, max_attempts=3):
    """
    Clique sur le bouton login avec verification du resultat.
    Combine Selenium + PyAutoGUI pour maximiser les chances de succes.
    
    Args:
        driver: Instance WebDriver
        username: Nom d'utilisateur
        password: Mot de passe
        max_attempts: Nombre de tentatives maximum (defaut: 3)
    
    Returns:
        bool: True si login reussi (URL changee), False sinon
    """
    initial_url = driver.current_url
    
    for attempt in range(max_attempts):
        print(f"  Clic sur le bouton login (tentative {attempt + 1}/{max_attempts})...")
        
        submit_el = find_visible_element(driver, LOGIN_SUBMIT_SELECTOR)
        if submit_el is None:
            raise RuntimeError(f"Bouton login introuvable ou non visible: {LOGIN_SUBMIT_SELECTOR}")

        # Methode 1 : Clic Selenium
        try:
            submit_el.click()
            time.sleep(0.3)
        except Exception as e:
            print(f"  Clic Selenium echoue: {e}")
        
        # Methode 2 : Clic PyAutoGUI
        try:
            pyautogui_click_element(driver, submit_el, attempts=3)
        except Exception as exc:
            print(f"  Clic PyAutoGUI echoue: {exc}")

        # Attendre un peu plus longtemps: certains logins mettent 2-6s
        deadline = time.time() + 8
        while time.time() < deadline:
            if driver.current_url != initial_url:
                print(f"  ✓ Login reussi (URL changee)")
                return True
            time.sleep(0.25)

        reason = detect_login_failure_reason(driver)
        if reason == "invalid_credentials":
            print("  ✗ Echec login: identifiants refuses par le site")
        elif reason == "captcha":
            print("  ✗ Echec login: challenge reCAPTCHA detecte")
        else:
            print("  ✗ Echec login: URL inchangee (cause inconnue)")

        if driver.current_url != initial_url:
            print(f"  ✓ Login reussi (URL changee)")
            return True

        if attempt < max_attempts - 1:
            print(f"  ⟳ Rechargement de la page login puis nouvelle tentative...")
            driver.get(LOGIN_URL)
            wait_for_login_fields(driver)
            fill_input(driver, LOGIN_USERNAME_SELECTOR, username)
            time.sleep(random.uniform(0.2, 0.5))
            fill_input(driver, LOGIN_PASSWORD_SELECTOR, password)
            time.sleep(1)
    
    print(f"  ⚠ Login peut-etre echoue apres {max_attempts} tentatives")
    return False


def pyautogui_click_element(driver, element, attempts=6):
    """Clique au centre d'un element via PyAutoGUI en calculant sa position ecran."""
    coords = driver.execute_script(
        """
        const el = arguments[0];
        if (!el) return null;
        const rect = el.getBoundingClientRect();
        return {
          left: rect.left,
          top: rect.top,
          width: rect.width,
          height: rect.height,
          screenX: window.screenX,
          screenY: window.screenY,
          outerWidth: window.outerWidth,
          outerHeight: window.outerHeight,
          innerWidth: window.innerWidth,
          innerHeight: window.innerHeight
        };
        """,
        element,
    )
    if not coords:
        raise RuntimeError("Element introuvable pour clic PyAutoGUI.")

    border_x = max(coords["outerWidth"] - coords["innerWidth"], 0)
    border_y = max(coords["outerHeight"] - coords["innerHeight"], 0)
    left_border = border_x / 2
    top_border = border_y - (border_x / 2)

    center_x = coords["screenX"] + left_border + coords["left"] + (coords["width"] / 2)
    center_y = coords["screenY"] + top_border + coords["top"] + (coords["height"] / 2)

    base_x = center_x
    base_y = center_y
    for _ in range(attempts):
        jitter_x = random.uniform(1.0, 4.0)
        jitter_y = random.uniform(1.0, 4.0)
        pyautogui.moveTo(base_x + jitter_x, base_y + jitter_y, duration=random.uniform(0.08, 0.15))
        pyautogui.click()
        time.sleep(0.2)


def logout(driver):
    """Deconnexion automatique."""
    if LOGOUT_URL:
        driver.get(LOGOUT_URL)
        print("Deconnexion via URL.")
        return
    if LOGOUT_SELECTOR:
        try:
            wait = WebDriverWait(driver, LOGIN_WAIT_TIMEOUT)
            elem = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, LOGOUT_SELECTOR)))
            elem.click()
            if LOGOUT_MENU_SELECTOR:
                menu_item = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, LOGOUT_MENU_SELECTOR)))
                menu_item.click()
                print("Deconnexion via menu.")
            else:
                print("Deconnexion via selector.")
            return
        except TimeoutException:
            print("Deconnexion: selector introuvable.")
            return
    print("Deconnexion ignoree: aucune config LOGOUT_URL/LOGOUT_SELECTOR.")


JS_EXTRACT_TOKEN = """
return (function() {
  function isJwtLike(value) {
    if (typeof value !== "string") return false;
    if (value.length < 80) return false;
    if (!value.startsWith("eyJ")) return false;
    const jwtRegex = /^[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+$/;
    return jwtRegex.test(value) || value.includes(".");
  }
  function findTokenInObject(obj) {
    if (!obj || typeof obj !== "object") return null;
    for (const [key, value] of Object.entries(obj)) {
      if (typeof value === "string" && key.toLowerCase().includes("token") && value) return value;
      if (typeof value === "string" && isJwtLike(value)) return value;
      if (typeof value === "object") {
        const nested = findTokenInObject(value);
        if (nested) return nested;
      }
    }
    return null;
  }
  function extractTokenFromValue(value) {
    if (typeof value !== "string") return null;
    let text = value;
    if ((text.startsWith('"') && text.endsWith('"')) || text.startsWith("'")) {
      try { text = JSON.parse(text); } catch (_) {}
    }
    if (typeof text === "string" && isJwtLike(text)) return text;
    if (typeof text === "string" && text.startsWith("{")) {
      try {
        const parsed = JSON.parse(text);
        const fromObject = findTokenInObject(parsed);
        if (fromObject) return fromObject;
      } catch (_) {}
    }
    return null;
  }
  function findToken() {
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      const value = localStorage.getItem(key);
      if (key.toLowerCase().includes("token") && value) return value;
    }
    for (let i = 0; i < sessionStorage.length; i++) {
      const key = sessionStorage.key(i);
      const value = sessionStorage.getItem(key);
      if (key.toLowerCase().includes("token") && value) return value;
    }
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      const value = localStorage.getItem(key);
      const token = extractTokenFromValue(value);
      if (token) return token;
    }
    for (let i = 0; i < sessionStorage.length; i++) {
      const key = sessionStorage.key(i);
      const value = sessionStorage.getItem(key);
      const token = extractTokenFromValue(value);
      if (token) return token;
    }
    const cookies = document.cookie.split(';');
    for (const cookie of cookies) {
      const parts = cookie.trim().split('=');
      if (parts.length < 2) continue;
      const name = parts[0];
      const value = parts.slice(1).join('=');
      if (name && (name.toLowerCase().includes("token") || name.toLowerCase().includes("jwt") || name.toLowerCase().includes("auth"))) {
        if (value) return decodeURIComponent(value);
      }
    }
    return null;
  }
  return findToken();
})();
"""


def extract_token(driver):
    """Recupere le token depuis la page."""
    try:
        token = driver.execute_script(JS_EXTRACT_TOKEN)
    except Exception as exc:
        print(f"Erreur extraction token: {exc}")
        return None
    if token and len(str(token)) > 20:
        print(f"Token recupere: {str(token)[:50]}..." if len(str(token)) > 50 else f"Token recupere: {token}")
        return token
    print("Aucun token trouve.")
    return None


def save_token(token):
    """Sauvegarde le token dans un fichier."""
    with open("token.txt", "w") as f:
        f.write(token)
    print("Token sauvegarde dans token.txt")


def try_single_user_once(driver, username, password, row_number, attempt_number=1):
    """
    Tente de recuperer le token pour un utilisateur (1 seule tentative).
    
    Args:
        driver: Instance WebDriver de Firefox
        username: Nom d'utilisateur a traiter
        password: Mot de passe
        row_number: Numero de ligne dans le Google Sheet
        attempt_number: Numero de tentative pour l'affichage
    
    Returns:
        tuple: (success: bool, driver: WebDriver)
            - success: True si token recupere, False sinon
            - driver: Instance du driver
    """
    print(f"  Tentative {attempt_number} pour {username}")
    
    try:
        login_auto(driver, username, password)
        time.sleep(3)
        
        token = extract_token(driver)
        
        if not token or len(str(token)) <= 50:
            raise ValueError(f"Token invalide ou non trouve pour {username}")
        
        update_bearer_cell(row_number, token)
        print(f"  ✓ Token recupere avec succes pour {username}")
        return True, driver
        
    except Exception as e:
        print(f"  ✗ Erreur: {e}")
        return False, driver


def process_all_users(driver):
    """Traite tous les utilisateurs du Google Sheet."""
    print("Lecture du Google Sheet...")
    rows = read_sheet_data()

    if len(rows) < 2:
        print("Aucune donnee trouvee dans le sheet.")
        return driver, {"total_users": 0, "success_count": 0, "fail_count": 0}

    header = rows[0]
    print(f"Colonnes trouvees: {header}")

    try:
        idx_username = header.index("Nom d'utilisateur apimo")
        idx_password = header.index("Mot de passe apimo")
        idx_datetoken = header.index("DateToken")
    except ValueError as e:
        print(f"Colonne manquante: {e}")
        return driver, None
    idx_id = 0

    users_to_process = []
    for i, row in enumerate(rows[1:], start=2):
        while len(row) <= max(idx_username, idx_password, idx_datetoken):
            row.append("")

        username = row[idx_username] if idx_username < len(row) else ""
        password = row[idx_password] if idx_password < len(row) else ""
        datetoken = row[idx_datetoken] if idx_datetoken < len(row) else ""
        user_id = row[idx_id] if idx_id < len(row) else ""

        if not username or not password:
            continue
        if USER_TO_TOKEN and user_id not in USER_TO_TOKEN:
            continue

        users_to_process.append({
            "row_number": i,
            "username": username,
            "password": password,
            "datetoken": datetoken,
            "user_id": user_id,
        })

    def sort_key(user):
        dt = user["datetoken"].strip()
        if not dt:
            return (0, "")
        return (1, dt)

    users_to_process.sort(key=sort_key)
    print(f"\nTraitement de {len(users_to_process)} utilisateurs (tries par DateToken)...\n")

    # ========== PASSE 1 : Premier essai pour tous les utilisateurs ==========
    print(f"\n{'='*70}")
    print("PASSE 1 : TRAITEMENT INITIAL DE TOUS LES UTILISATEURS")
    print('='*70)
    
    failed_users = []
    success_count = 0

    for user in users_to_process:
        row_number = user["row_number"]
        username = user["username"]
        password = user["password"]

        print(f"\n{'='*60}")
        print(f"Ligne {row_number}: {username} (DateToken: {user['datetoken'] or 'vide'})")
        print('='*60)

        success, driver = try_single_user_once(driver, username, password, row_number, attempt_number=1)

        if success:
            success_count += 1
        else:
            failed_users.append(user)

        # Redemarrer le driver entre chaque utilisateur
        try:
            driver.quit()
        except:
            pass
        time.sleep(2)
        driver = start_driver()

    # Affichage resultat passe 1
    print(f"\n{'='*70}")
    print(f"RESULTAT PASSE 1 : {success_count}/{len(users_to_process)} reussis")
    if failed_users:
        print(f"{len(failed_users)} utilisateurs ont echoue et vont etre retentes")
    print('='*70)

    # ========== PASSE 2 : Retry des echecs (jusqu'a 15 tentatives supplementaires) ==========
    if failed_users:
        print(f"\n{'='*70}")
        print("PASSE 2 : RETRY DES UTILISATEURS EN ECHEC")
        print('='*70)
        
        max_retry_attempts = 20  # 20 tentatives supplementaires (21 au total avec passe 1)
        
        for retry_num in range(1, max_retry_attempts + 1):
            if not failed_users:
                break
            
            print(f"\n\n--- TENTATIVE DE RETRY {retry_num}/{max_retry_attempts} ---")
            print(f"{len(failed_users)} utilisateur(s) a reessayer\n")
            
            still_failed = []
            
            for user in failed_users:
                row_number = user["row_number"]
                username = user["username"]
                password = user["password"]
                
                print(f"\n{'='*60}")
                print(f"RETRY - Ligne {row_number}: {username}")
                print('='*60)
                
                success, driver = try_single_user_once(driver, username, password, row_number, attempt_number=retry_num + 1)
                
                if success:
                    success_count += 1
                    print(f"  ⟳ {username} recupere apres retry !")
                else:
                    still_failed.append(user)
                
                # Redemarrer le driver entre chaque retry
                try:
                    driver.quit()
                except:
                    pass
                time.sleep(10)  # Delai de 10 secondes entre les retries
                driver = start_driver()
            
            failed_users = still_failed
            
            if not failed_users:
                print(f"\n✓ Tous les utilisateurs ont ete recuperes avec succes !")
                break

    # ========== RESUME FINAL ==========
    fail_count = len(failed_users)
    total_users = len(users_to_process)
    
    print(f"\n{'='*70}")
    print("RESUME FINAL")
    print('='*70)
    print(f"Total utilisateurs : {total_users}")
    print(f"Succes : {success_count}")
    print(f"Echecs definitifs : {fail_count}")
    
    if failed_users:
        print(f"\nUtilisateurs en echec :")
        for user in failed_users:
            print(f"  - {user['username']} (ligne {user['row_number']})")
    
    print('='*70)
    print("\n=== Traitement termine! ===")
    summary = {
        "total_users": total_users,
        "success_count": success_count,
        "fail_count": fail_count,
    }
    return driver, summary


def find_user_by_id(user_id):
    """Retourne les infos d'un user_id depuis le Google Sheet."""
    rows = read_sheet_data()
    if len(rows) < 2:
        return None, "Aucune donnee trouvee dans le sheet."

    header = rows[0]
    try:
        idx_username = header.index("Nom d'utilisateur apimo")
        idx_password = header.index("Mot de passe apimo")
        idx_datetoken = header.index("DateToken")
    except ValueError as e:
        return None, f"Colonne manquante: {e}"

    idx_id = 0
    for i, row in enumerate(rows[1:], start=2):
        while len(row) <= max(idx_username, idx_password, idx_datetoken):
            row.append("")
        current_id = row[idx_id] if idx_id < len(row) else ""
        if current_id == user_id:
            username = row[idx_username] if idx_username < len(row) else ""
            password = row[idx_password] if idx_password < len(row) else ""
            datetoken = row[idx_datetoken] if idx_datetoken < len(row) else ""
            if not username or not password:
                return None, "Username/mot de passe manquant pour cet utilisateur."
            return {
                "row_number": i,
                "username": username,
                "password": password,
                "datetoken": datetoken,
                "user_id": current_id,
            }, ""
    return None, "User ID introuvable."


def run_for_user_id(user_id):
    """Lance le traitement pour un user_id precis."""
    if API_ALLOWLIST_ONLY and USER_TO_TOKEN and user_id not in USER_TO_TOKEN:
        return False, "User ID non autorise."
    user, err = find_user_by_id(user_id)
    if not user:
        return False, err
    driver = None
    try:
        driver = start_driver()
        success, driver = try_single_user_once(
            driver, user["username"], user["password"], user["row_number"], attempt_number=1
        )
        if success:
            return True, "Token recupere avec succes."
        return False, "Echec recup token."
    finally:
        try:
            if driver:
                driver.quit()
        except Exception:
            pass


if FastAPI:
    app = FastAPI()

    def is_log_web_authenticated(request):
        token = request.cookies.get("log_web_session", "")
        if not token:
            return False
        expires_at = _LOG_WEB_SESSIONS.get(token)
        if not expires_at:
            return False
        if expires_at < time.time():
            _LOG_WEB_SESSIONS.pop(token, None)
            return False
        return True

    def list_log_files():
        logs_dir = "logs"
        if not os.path.isdir(logs_dir):
            return []
        items = []
        for name in os.listdir(logs_dir):
            if not name.endswith(".log"):
                continue
            full_path = os.path.join(logs_dir, name)
            try:
                stat = os.stat(full_path)
            except OSError:
                continue
            items.append((name, stat.st_mtime, stat.st_size))
        items.sort(key=lambda x: x[1], reverse=True)
        return items

    def is_safe_log_filename(name):
        if not name or name != os.path.basename(name):
            return False
        if not name.endswith(".log"):
            return False
        return name.startswith("execution_") or name.startswith("geckodriver_")

    @app.get("/logs/login", response_class=HTMLResponse)
    def log_web_login_page(request: FastAPIRequest):
        if not ENABLE_LOG_WEB:
            return HTMLResponse("<h3>Logs web desactive</h3>", status_code=404)
        if is_log_web_authenticated(request):
            return RedirectResponse(url="/logs", status_code=303)
        return """
<!doctype html>
<html>
  <head><meta charset=\"utf-8\"><title>Connexion logs</title></head>
  <body style=\"font-family: sans-serif; max-width: 420px; margin: 40px auto;\">
    <h2>Connexion logs</h2>
    <form method=\"post\" action=\"/logs/login\">
      <label>Utilisateur</label><br>
      <input name=\"username\" style=\"width:100%; margin: 6px 0 12px;\"/><br>
      <label>Mot de passe</label><br>
      <input type=\"password\" name=\"password\" style=\"width:100%; margin: 6px 0 12px;\"/><br>
      <button type=\"submit\">Se connecter</button>
    </form>
  </body>
</html>
"""

    @app.post("/logs/login")
    def log_web_login(username: str = Form(...), password: str = Form(...)):
        if not ENABLE_LOG_WEB:
            return PlainTextResponse("Logs web desactive", status_code=404)
        if not (secrets.compare_digest(username, LOG_WEB_USER) and secrets.compare_digest(password, LOG_WEB_PASSWORD)):
            return HTMLResponse("<h3>Identifiants invalides</h3><a href='/logs/login'>Reessayer</a>", status_code=401)
        token = secrets.token_urlsafe(32)
        _LOG_WEB_SESSIONS[token] = time.time() + LOG_WEB_SESSION_TTL
        resp = RedirectResponse(url="/logs", status_code=303)
        resp.set_cookie(
            "log_web_session",
            token,
            max_age=LOG_WEB_SESSION_TTL,
            httponly=True,
            samesite="lax",
        )
        return resp

    @app.get("/logs/logout")
    def log_web_logout():
        resp = RedirectResponse(url="/logs/login", status_code=303)
        resp.delete_cookie("log_web_session")
        return resp

    @app.get("/logs", response_class=HTMLResponse)
    def log_web_index(request: FastAPIRequest):
        if not ENABLE_LOG_WEB:
            return HTMLResponse("<h3>Logs web desactive</h3>", status_code=404)
        if not is_log_web_authenticated(request):
            return RedirectResponse(url="/logs/login", status_code=303)
        rows = []
        for name, _, size in list_log_files():
            safe_name = html.escape(name)
            rows.append(f"<li><a href='/logs/view?name={safe_name}'>{safe_name}</a> ({size} bytes)</li>")
        items_html = "\n".join(rows) if rows else "<li>Aucun log trouve.</li>"
        return f"""
<!doctype html>
<html>
  <head><meta charset=\"utf-8\"><title>Logs</title></head>
  <body style=\"font-family: sans-serif; margin: 24px;\">
    <h2>Logs du bot</h2>
    <p><a href=\"/logs/logout\">Se deconnecter</a></p>
    <ul>{items_html}</ul>
  </body>
</html>
"""

    @app.get("/logs/view", response_class=HTMLResponse)
    def log_web_view(request: FastAPIRequest, name: str):
        if not ENABLE_LOG_WEB:
            return HTMLResponse("<h3>Logs web desactive</h3>", status_code=404)
        if not is_log_web_authenticated(request):
            return RedirectResponse(url="/logs/login", status_code=303)
        if not is_safe_log_filename(name):
            return HTMLResponse("<h3>Nom de log invalide</h3>", status_code=400)
        full_path = os.path.join("logs", name)
        if not os.path.exists(full_path):
            return HTMLResponse("<h3>Log introuvable</h3>", status_code=404)
        try:
            with open(full_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()
        except OSError as exc:
            return HTMLResponse(f"<h3>Erreur lecture log: {html.escape(str(exc))}</h3>", status_code=500)
        if len(content) > 500000:
            content = content[-500000:]
        return f"""
<!doctype html>
<html>
  <head><meta charset=\"utf-8\"><title>{html.escape(name)}</title></head>
  <body style=\"font-family: monospace; margin: 16px;\">
    <p><a href=\"/logs\">&larr; Retour</a></p>
    <pre style=\"white-space: pre-wrap;\">{html.escape(content)}</pre>
  </body>
</html>
"""

    class RunRequest(BaseModel):
        user_id: str

    @app.get("/health")
    def health():
        return {"ok": True}

    @app.post("/run")
    def run_user(req: RunRequest):
        if not ENABLE_API and HTTPException:
            raise HTTPException(status_code=404, detail="API desactivee")
        ok, msg = run_for_user_id(req.user_id)
        if not ok and HTTPException:
            raise HTTPException(status_code=400, detail=msg)
        return {"ok": ok, "message": msg}


def start_api_server():
    if not (ENABLE_API or ENABLE_LOG_WEB):
        return
    if not FastAPI or not uvicorn:
        print("⚠️  FastAPI/uvicorn non disponibles. API desactivee.")
        return

    desired_host = LOG_WEB_HOST if ENABLE_LOG_WEB else API_HOST
    desired_port = LOG_WEB_PORT if ENABLE_LOG_WEB else API_PORT

    selected_port = desired_port
    for _ in range(20):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.bind((desired_host, selected_port))
            break
        except OSError:
            selected_port += 1
        finally:
            sock.close()

    if selected_port != desired_port:
        print(f"⚠️  Port {desired_port} occupe, utilisation du port {selected_port}.")

    if ENABLE_LOG_WEB:
        print(f"🌐 Logs web: http://{desired_host}:{selected_port}/logs/login")

    thread = threading.Thread(
        target=uvicorn.run,
        kwargs={"app": app, "host": desired_host, "port": selected_port, "log_level": "info"},
        daemon=True,
    )
    thread.start()


if __name__ == "__main__":
    logger, log_filename = setup_logging()
    
    logger.info("="*60)
    logger.info("🔄 PLANIFICATEUR AUTOMATIQUE - Traitement utilisateurs")
    logger.info("="*60)
    hours_text = ", ".join(f"{h}h{m:02d}" if m else f"{h}h" for h, m in sorted(set(SCHEDULED_TIMES)))
    logger.info(f"📅 Heures planifiees: {hours_text} (tous les jours)")
    logger.info("🔁 Retry automatique: 2 tentatives max")
    logger.info("📝 Logs: Nettoyage tous les 3 executions")
    if has_telegram_config():
        logger.info("📲 Telegram: notifications actives (envoi a la fin du run)")
    else:
        logger.info("📲 Telegram: desactive (configurer TELEGRAM_BOT_TOKEN/CHAT_ID ou fallback env)")
    logger.info(f"📄 Log courant: {log_filename}")
    logger.info(f"👀 Suivi en direct: tail -f {log_filename}")
    logger.info("="*60)

    start_api_server()

    driver = None
    last_execution = None

    if AUTO_RUN_ON_START:
        logger.info("▶️  Execution immediate au demarrage (AUTO_RUN_ON_START=1)")
        logger.info("🌐 Demarrage du navigateur Firefox...")
        driver = start_driver()
        success, driver = run_scheduled_task(driver, logger, "Execution immediate")
        if success:
            last_execution = now_paris()
        try:
            driver.quit()
            driver = None
        except:
            pass
    
    logger.info("\n🔄 Entree en mode planificateur permanent...")
    logger.info("⏹️  Appuyez sur Ctrl+C pour arreter\n")
    
    try:
        while True:
            now = now_paris()
            
            if is_scheduled_time(now, last_execution):
                logger.info(f"\n⏰ EXECUTION PLANIFIEE - {now.strftime('%Y-%m-%d %H:%M:%S')}")
                
                if driver is None:
                    logger.info("🌐 Demarrage du navigateur Firefox...")
                    driver = start_driver()
                
                success, driver = run_scheduled_task(
                    driver,
                    logger,
                    f"Execution planifiee {now.strftime('%H:%M')}",
                )
                
                if success:
                    last_execution = now
                
                try:
                    driver.quit()
                    driver = None
                except:
                    pass
            
            next_run = get_next_scheduled_time(now)
            status_msg = f"⏳ Prochaine execution: {next_run.strftime('%Y-%m-%d %H:%M')} | En attente..."
            print(f"\r{status_msg}", end="", flush=True)
            
            time.sleep(60)
            
    except KeyboardInterrupt:
        logger.info("\n\n✋ Interruption utilisateur (Ctrl+C)")
        logger.info("🛑 Arret du planificateur...")
        
        if driver is not None:
            try:
                driver.quit()
            except:
                pass
        
        logger.info("✅ Programme termine proprement")
        print("\n👋 Au revoir !\n")
