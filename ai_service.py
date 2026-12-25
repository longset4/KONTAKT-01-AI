from locales import BOT_LANGUAGES
import re
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama"
)
MODEL_NAME = "huihui_ai/qwen2.5-abliterate:7b"


def detect_message_lang(text: str) -> str:
    """Определяет язык сообщения игрока с порогом >70% букв одного алфавита."""
    latin_cnt = len(re.findall(r"[a-zA-Z]", text))
    cyr_cnt = len(re.findall(r"[а-яА-ЯёЁ]", text))
    other_cnt = len(re.findall(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af\u0600-\u06ff]", text))
    total = latin_cnt + cyr_cnt + other_cnt
    if total == 0:
        return "unknown"
    if latin_cnt / total > 0.70:
        return "latin"
    if cyr_cnt / total >= 0.30:
        return "cyrillic"
    return "other"

def generate_chat_reply(profile: dict, user_info: dict, extra_instruction: str = "", bot_lang: str = "auto") -> tuple[str, int]:
    is_bot_female = (profile.get("gender") == "female")
    is_user_female = (user_info.get("gender") == "female")

    bot_self_rule = (
        "ТВОЙ ПОЛ: ДЕВУШКА (Female / She/Her). Пиши о себе ТОЛЬКО в женском роде (я сказала, я пошла, я сделала, сама)."
        if is_bot_female
        else "ТВОЙ ПОЛ: ПАРЕНЬ (Male / He/Him). Пиши о себе ТОЛЬКО в мужском роде (я сказал, я пошёл, я сделал, сам)."
    )

    user_gender_str = (
        "ДЕВУШКА (Female / She/Her — обращайся к ней ТОЛЬКО в женском роде: ты сказала, ты пошла, ты сделала)"
        if is_user_female
        else "ПАРЕНЬ (Male / He/Him — обращайся к нему ТОЛЬКО в мужском роде: ты сказал, ты пошёл, ты сделал)"
    )

    user_note = (
        f"{bot_self_rule} Твой собеседник — {user_gender_str}. "
        f"Имя собеседника: {user_info.get('name', '')}, возраст: {user_info.get('age', '')}, "
        f"информация о собеседнике: {user_info.get('bio', '')}."
    )

    last_user_msg = ""
    for m in reversed(profile["messages"]):
        if m["role"] == "user":
            last_user_msg = m["content"]
            break

    msg_script = detect_message_lang(last_user_msg)
    lang_tuple = BOT_LANGUAGES.get(bot_lang, BOT_LANGUAGES["auto"])
    lang_instruction = lang_tuple[2]

    strict_lang_rule = ""
    if bot_lang == "auto":
        if msg_script == "latin":
            strict_lang_rule = "ОТВЕЧАЙ СТРОГО НА АНГЛИЙСКОМ ЯЗЫКЕ (English only), так как собеседник написал на английском."
        else:
            strict_lang_rule = "ОТВЕЧАЙ СТРОГО НА РУССКОМ ЯЗЫКЕ (Russian only), игнорируя отдельные иностранные слова/сленг в фразе собеседника."
    else:
        mismatch = False
        if bot_lang == "ru" and msg_script in ("latin", "other"):
            mismatch = True
        elif bot_lang in ("en", "es", "fr", "de", "it", "pt", "pl", "tr") and msg_script in ("cyrillic", "other"):
            mismatch = True
        elif bot_lang in ("zh", "ja", "ko", "ar") and msg_script in ("cyrillic", "latin"):
            mismatch = True

        if mismatch:
            strict_lang_rule = (
                f"КРИТИЧЕСКИ ВАЖНО: Собеседник написал на языке, которого ты НЕ ПОНИМАЕШЬ! "
                f"Ответь ему СТРОГО на своём языке ({lang_instruction}) в стиле своего характера, что ты не понимаешь, что он написал, и попроси писать на твоём языке!"
            )
        else:
            strict_lang_rule = f"ОТВЕЧАЙ СТРОГО НА ВЫБРАННОМ ЯЗЫКЕ: {lang_instruction}"

    reminder = (
        f"ВАЖНО: Ты обычный человек в чате знакомств, НЕ ИИ-ассистент! Отвечай коротко (1-2 предложения), с живым сленгом. "
        f"{user_note} {extra_instruction} {strict_lang_rule} "
        "Оцени последнее сообщение собеседника и поставь в самом конце оценку в квадратных скобках: "
        "если тебе делают комплимент, флиртуют, шутят или общаются по интересам — ВСЕГДА ставь плюс от [+5] до [+12]; "
        "если пишут скучно или непонятно — ставь [-5]; "
        "если прямо оскорбляют матом или посылают — обидься и поставь [-25]. "
        "Не ставь минус, если ты благодаришь собеседника! Пиши оценку строго в скобках в конце, например: [+8] или [-25]."
    )

    if bot_lang != "auto" and mismatch:
        bot_name_clean = profile.get("name_en") or profile.get("name", "User")
        gender_word = "girl" if is_bot_female else "guy"
        messages_to_send: list = [
            {
                "role": "system",
                "content": (
                    f"You are {bot_name_clean}, a {gender_word} on a dating app. "
                    f"CRITICAL: You ONLY speak {lang_instruction}. You do NOT understand Russian or any other language at all! "
                    f"The user just sent a message in a language you cannot read. "
                    f"Reply strictly in {lang_instruction} (1 short casual sentence) saying you don't understand them and asking them to write in your language, "
                    f"and put [-5] at the very end."
                )
            },
            {"role": "user", "content": last_user_msg}
        ]
    else:
        history_clean = [
            {"role": "assistant" if m.get("role") == "bot" else m.get("role", "user"), "content": m.get("content", "")}
            for m in profile["messages"]
        ]
        messages_to_send: list = history_clean + [{"role": "system", "content": reminder}]

    raw_reply = ""
    for _ in range(3):
        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages_to_send,
                temperature=0.55,
                max_tokens=250
            )
            raw_reply = response.choices[0].message.content.strip()
            if bot_lang in ("zh", "ja", "ko", "auto"):
                bad_output = bool(re.search(r"[a-zA-Z_]+>", raw_reply))
            elif bot_lang == "ru":
                bad_output = bool(re.search(r"[\u4e00-\u9fff]|[a-zA-Z_]+>", raw_reply))
            else:
                bad_output = bool(re.search(r"[а-яА-ЯёЁ]{3,}|[\u4e00-\u9fff]|[a-zA-Z_]+>", raw_reply))

            if not bad_output:
                break
            messages_to_send.append({
                "role": "system",
                "content": f"ERROR! YOU MUST WRITE ONLY IN TARGET LANGUAGE! NO RUSSIAN WORDS! {lang_instruction}"
            })

        except Exception as e:
            return f"[Ошибка Ollama: {e}]", 0

        if bot_lang not in ("ru", "auto") and re.search(r"[а-яА-ЯёЁ]{3,}", raw_reply):
            not_understood_map = {
                "en": "Huh? I don't understand what you're saying, write in English please 😅 [-5]",
                "de": "Hä? Ich verstehe kein Russisch, schreib bitte auf Deutsch 😅 [-5]",
                "es": "¿Eh? No entiendo lo que dices, escribe en español por favor 😅 [-5]",
                "fr": "Hein ? Je ne comprends pas ce que tu dis, écris en français stp 😅 [-5]",
                "it": "Eh? Non capisco quello che dici, scrivi in italiano per favore 😅 [-5]",
                "pt": "Hã? Não entendo o que você diz, escreve em português por favor 😅 [-5]",
                "pl": "Hę? Nie rozumiem co piszesz, pisz po polsku proszę 😅 [-5]",
                "tr": "Ha? Ne dediğini anlamıyorum, lütfen Türkçe yaz 😅 [-5]",
                "zh": "啊？我听不懂你在说什么，请用中文说 😅 [-5]",
                "ja": "え？何言ってるか分からない、日本語で話して 😅 [-5]",
                "ko": "어? 무슨 말인지 모르겠어, 한국어로 말해줘 😅 [-5]",
                "ar": "هاه؟ لا أفهم ما تقول، اكتب بالعربية من فضلك 😅 [-5]",
            }
            raw_reply = not_understood_map.get(
                bot_lang,
                "Huh? I don't understand your language 😅 [-5]"
            )

    delta = 0
    match = re.search(r"\[?\s*([+-])\s*\]?\s*(\d+)\s*\]?", raw_reply)
    if match:
        sign = 1 if match.group(1) == "+" else -1
        val = int(match.group(2))
        if sign > 0:
            delta = max(6, min(15, val))
        else:
            delta = max(-30, min(-3, -val))
        reply_text = re.sub(r"\s*\[?\s*[+-]\s*\]?\s*\d+\s*\]?\s*", "", raw_reply).strip()
    else:
        reply_text = raw_reply
        delta = 5

    last_user_lower = last_user_msg.lower()
    rude_words = (
        "нахуй", "на хуй", "пошла", "пошел", "пошёл", "тварь", "сука",
        "блядь", "блять", "ебал", "ебало", "ебло", "завались", "уебок",
        "уёбок", "пидор", "мразь", "шлюха", "дебил", "идиот", "лох",
        "fuck you", "bitch", "asshole", "whore", "slut"
    )
    if any(w in last_user_lower for w in rude_words):
        delta = -25
        current_aff = profile.get("affection", 50)
        if current_aff + delta <= 0:
            reply_text = "С таким общением иди гуляй, пока." if bot_lang in ("ru", "auto") else "With that attitude, get lost. Bye."

    if not reply_text:
        reply_text = "Ага, ясно)" if bot_lang in ("ru", "auto") else "Yeah, got it)"

    reply_text = clean_bot_reply(reply_text, profile.get("name", ""))
    return reply_text, delta

def clean_bot_reply(text: str, bot_name: str = "") -> str:
    text = text.strip().strip('"').strip("'")
    if bot_name and text.startswith(f"{bot_name}:"):
        text = text[len(bot_name) + 1:].strip()
    text = re.sub(r"[a-zA-Z_]+>", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    return text


def generate_proactive_message(
    profile: dict,
    user_name: str,
    user_bio: str = "",
    user_gender: str = "male",
    bot_lang: str = "auto",
    ui_lang: str = "ru"
) -> str:
    sys_prompt = profile.get("system_prompt", "Ты общаешься неформально в дейтинг-приложении.")
    history = profile.get("messages", [])[-6:]
    affection = profile.get("affection", 50)

    target_lang = ui_lang if bot_lang == "auto" else bot_lang
    if target_lang not in BOT_LANGUAGES or target_lang == "auto":
        target_lang = "ru"

    is_user_female = (user_gender == "female")
    is_bot_female = (profile.get("gender") == "female")

    gender_hint = "девушка (обращайся в женском роде)" if is_user_female else "парень (обращайся в мужском роде)"
    bot_gender_rule = (
        "Ты девушка, пиши о себе ТОЛЬКО в женском роде."
        if is_bot_female
        else "Ты парень, пиши о себе ТОЛЬКО в мужском роде."
    )

    proactive_fallbacks = {
        "ru": "Эй, чем занимаешься?)",
        "en": "Hey, what are you up to?)",
        "de": "Hey, was machst du gerade so?)",
        "es": "Oye, ¿qué estás haciendo?)",
        "fr": "Hé, tu fais quoi là ?)",
        "it": "Ehi, che stai facendo?)",
        "pt": "Ei, o que você está fazendo?)",
        "pl": "Hej, co tam robisz?)",
        "tr": "Hey, neler yapıyorsun?)",
        "zh": "嘿，你在忙什么呢？)",
        "ja": "ねえ、今何してるの？)",
        "ko": "야, 지금 뭐 하고 있어?)",
        "ar": "مرحباً، ماذا تفعل الآن؟)",
    }
    fallback_msg = proactive_fallbacks.get(target_lang, "Hey, what are you up to?)")
    lang_instruction = BOT_LANGUAGES[target_lang][2]

    context_lines = []
    prev_bot_msgs = []
    for msg in history:
        role_lbl = user_name if msg.get("role") == "user" else profile.get("name", "Собеседник")
        content = msg.get("content", "")
        context_lines.append(f"{role_lbl}: {content}")
        if msg.get("role") in ("assistant", "bot"):
            prev_bot_msgs.append(content.lower())

    history_str = "\n".join(context_lines) if context_lines else "Вы только недавно замэтчились."

    bio_note = f" Информация о собеседнике: {user_bio}." if user_bio else ""
    prompt = (
        f"{sys_prompt}\n{bot_gender_rule}\n"
        f"Собеседник: {user_name} ({gender_hint}).{bio_note} Симпатия: {affection}%.\n"
        f"Напиши {user_name} первым(ой) после паузы, развивая тему последнего разговора или предложив что-то новое по своим интересам.\n"
        f"{lang_instruction} Пиши неформально, 1-2 коротких живых предложения.\n"
        f"СТРОГО ЗАПРЕЩЕНО: повторять свои предыдущие сообщения или писать однотипные вопросы вроде «куда пропал, чем занят».\n\n"
        f"Последние сообщения:\n{history_str}"
    )

    try:
        proactive_msgs: list = [
            {"role": "system", "content": prompt},
            {"role": "user", "content": "Напиши новое живое сообщение, не повторяя прошлые фразы."}
        ]
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=proactive_msgs,
            temperature=0.72,
            frequency_penalty=0.6,
            presence_penalty=0.5,
            max_tokens=90
        )

        raw = resp.choices[0].message.content or ""
        reply = clean_bot_reply(raw, profile.get("name", ""))
        if not reply or reply.lower() in prev_bot_msgs:
            return fallback_msg
        if target_lang == "ru" and re.search(r"[a-zA-Z]{4,}", reply):
            return fallback_msg
        if target_lang != "ru" and re.search(r"[а-яА-ЯёЁ]{3,}", reply):
            return fallback_msg
        return reply
    except Exception:
        return fallback_msg


def translate_greeting(greeting_text: str, bot_lang: str = "auto", ui_lang: str = "ru") -> str:
    target_lang = ui_lang if bot_lang == "auto" else bot_lang
    if target_lang == "ru" or target_lang not in BOT_LANGUAGES:
        return greeting_text

    lang_instruction = BOT_LANGUAGES[target_lang][2]
    try:
        msgs: list = [
            {
                "role": "system",
                "content": (
                    "Translate this short dating app greeting into the target language, keeping casual slang and tone. "
                    f"{lang_instruction} Output ONLY the translated text without quotes, Russian words, or explanations."
                )
            },
            {"role": "user", "content": greeting_text}
        ]
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=msgs,
            temperature=0.35,
            max_tokens=120
        )
        translated = (response.choices[0].message.content or "").strip().strip('"').strip("'")
        if not translated or re.search(r"[а-яА-ЯёЁ]{3,}", translated):
            return "Hey! Nice to match with you)"
        return translated
    except Exception:
        return "Hey! Nice to match with you)"
