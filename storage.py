import hashlib
import json
import os
import shutil
from datetime import datetime

PROFILES_FILE = "profiles.json"
ADMINS_FILE = "admins.json"
ACCOUNTS_FILE = "accounts.json"
BACKUPS_DIR = "backups"


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def is_hashed(pwd: str) -> bool:
    return len(pwd) == 64 and all(c in "0123456789abcdef" for c in pwd.lower())


def backup_profiles():
    if not os.path.exists(PROFILES_FILE):
        return
    os.makedirs(BACKUPS_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(BACKUPS_DIR, f"profiles_{ts}.json")
    try:
        shutil.copy2(PROFILES_FILE, backup_path)
        files = sorted(
            [os.path.join(BACKUPS_DIR, f) for f in os.listdir(BACKUPS_DIR) if f.startswith("profiles_")]
        )
        while len(files) > 15:
            os.remove(files.pop(0))
    except Exception:
        pass


def load_profiles() -> list[dict]:
    if not os.path.exists(PROFILES_FILE):
        return []
    try:
        with open(PROFILES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def save_profiles(profiles: list[dict]):
    backup_profiles()
    with open(PROFILES_FILE, "w", encoding="utf-8") as f:
        json.dump(profiles, f, ensure_ascii=False, indent=2)


def is_admin(login: str | None) -> bool:
    if not login or not os.path.exists(ADMINS_FILE):
        return False
    try:
        with open(ADMINS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return login in data.get("admins", [])
    except Exception:
        return False


def has_admin_password() -> bool:
    if not os.path.exists(ADMINS_FILE):
        return False
    try:
        with open(ADMINS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return bool(data.get("admin_password", "").strip())
    except Exception:
        return False


def set_admin_password(new_password: str):
    data = {"admins": [], "admin_password": ""}
    if os.path.exists(ADMINS_FILE):
        try:
            with open(ADMINS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            pass
    data["admin_password"] = hash_password(new_password)
    with open(ADMINS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def check_admin_password(password: str) -> bool:
    if not os.path.exists(ADMINS_FILE):
        return False
    try:
        with open(ADMINS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        stored = data.get("admin_password", "")
        if not stored:
            return False
        if is_hashed(stored):
            return hash_password(password) == stored
        # Авто - миграция старого открытого админ-пароля в хеш
        if password == stored:
            set_admin_password(password)
            return True
        return False
    except Exception:
        return False


def load_accounts_raw() -> dict:
    if not os.path.exists(ACCOUNTS_FILE):
        return {"active_session": None, "users": {}}
    try:
        with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if "users" not in data:
            return {"active_session": None, "users": data}
        return data
    except Exception:
        return {"active_session": None, "users": {}}


def save_accounts_raw(data: dict):
    with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def verify_user_password(login: str, password: str) -> bool:
    data = load_accounts_raw()
    user = data.get("users", {}).get(login)
    if not user:
        return False
    stored = user.get("password", "")
    if is_hashed(stored):
        return hash_password(password) == stored
    # Авто - миграция старого открытого пароля пользователя в хеш при первом входе
    if password == stored:
        user["password"] = hash_password(password)
        save_accounts_raw(data)
        return True
    return False


def get_active_session() -> str | None:
    return load_accounts_raw().get("active_session")


def set_active_session(login: str | None):
    data = load_accounts_raw()
    data["active_session"] = login
    save_accounts_raw(data)


def save_user_state(login: str, state: dict):
    if not login:
        return
    data = load_accounts_raw()
    if login not in data["users"]:
        return

    compact_matches = []
    for m in state.get("matches", []):
        compact_matches.append({
            "id": m.get("id", m.get("name")),
            "status": m.get("status", "не в сети"),
            "affection": m.get("affection", 50),
            "blocked": m.get("blocked", False),
            "block_reason": m.get("block_reason", ""),
            "blocked_at": m.get("blocked_at", ""),
            "offense_count": m.get("offense_count", 0),
            "user_blocked_until": m.get("user_blocked_until", 0),
            "unread": m.get("unread", 0),
            "last_msg_time": m.get("last_msg_time", 0),
            "proactive_enabled": m.get("proactive_enabled", True),
            "messages": m.get("messages", [])
        })

    data["users"][login]["data"] = {
        "user_name": state.get("user_name", ""),
        "user_age": state.get("user_age", ""),
        "user_bio": state.get("user_bio", ""),
        "user_photo": state.get("user_photo", ""),
        "user_photos": state.get("user_photos", []),
        "ui_lang": state.get("ui_lang", "ru"),
        "bot_lang": state.get("bot_lang", "auto"),
        "global_proactive": state.get("global_proactive", True),
        "user_gender": state.get("user_gender", "male"),
        "target_gender": state.get("target_gender", "female"),
        "swiped_ids": state.get("swiped_ids", []),
        "matches": compact_matches
    }
    data["active_session"] = login
    save_accounts_raw(data)


def restore_user_state(login: str) -> dict | None:
    data = load_accounts_raw()
    user_entry = data["users"].get(login)
    if not user_entry or not user_entry.get("data"):
        return None

    saved = user_entry["data"]
    all_profiles = {p.get("id", p["name"]): p for p in load_profiles()}

    restored_matches = []
    for cm in saved.get("matches", []):
        profile_key = cm.get("id") or cm.get("name")
        base = all_profiles.get(profile_key, {}).copy()
        if not base:
            continue
        base.update({
            "status": cm.get("status", "не в сети"),
            "affection": cm.get("affection", 50),
            "unread": cm.get("unread", 0),
            "last_msg_time": cm.get("last_msg_time", 0),
            "proactive_enabled": cm.get("proactive_enabled", True),
            "messages": cm.get("messages", []),
            "blocked": cm.get("blocked", False),
            "block_reason": cm.get("block_reason", ""),
            "blocked_at": cm.get("blocked_at", ""),
            "offense_count": cm.get("offense_count", 0),
            "user_blocked_until": cm.get("user_blocked_until", 0),
        })
        restored_matches.append(base)

    target_gender = saved.get("target_gender", "female")
    swiped_ids = set(saved.get("swiped_ids", []))

    available_profiles = [
        p.copy() for p in load_profiles()
        if (target_gender == "all" or p["gender"] == target_gender)
        and p.get("id", p["name"]) not in swiped_ids
    ]

    return {
        "user_name": saved.get("user_name", login),
        "user_age": saved.get("user_age", "18"),
        "user_bio": saved.get("user_bio", ""),
        "user_photo": saved.get("user_photo", ""),
        "user_photos": saved.get("user_photos") or ([saved["user_photo"]] if saved.get("user_photo") else []),
        "ui_lang": saved.get("ui_lang", "ru"),
        "bot_lang": saved.get("bot_lang", "auto"),
        "global_proactive": saved.get("global_proactive", True),
        "user_gender": saved.get("user_gender", "male"),
        "target_gender": target_gender,
        "swiped_ids": list(swiped_ids),
        "profiles": available_profiles,
        "matches": restored_matches
    }

def is_disclaimer_accepted() -> bool:
    return bool(load_accounts_raw().get("disclaimer_accepted", False))

def set_disclaimer_accepted():
    data = load_accounts_raw()
    data["disclaimer_accepted"] = True
    save_accounts_raw(data)

def get_global_ui_lang() -> str:
    return load_accounts_raw().get("ui_lang", "ru")

def set_global_ui_lang(lang: str):
    data = load_accounts_raw()
    data["ui_lang"] = lang
    save_accounts_raw(data)