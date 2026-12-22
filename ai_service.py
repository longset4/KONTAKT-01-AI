import re
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama"
)
MODEL_NAME = "huihui_ai/qwen2.5-abliterate:7b"


def generate_chat_reply(profile: dict, user_info: dict, extra_instruction: str = "") -> tuple[str, int]:
    gender_rule = (
        "Ты девушка, пиши о себе ТОЛЬКО в женском роде."
        if profile["gender"] == "female"
        else "Ты парень, пиши о себе ТОЛЬКО в мужском роде."
    )

    user_gender_str = (
        "парень (обращайся к нему в МУЖСКОМ роде: ты сказал, ты пошёл, ты сделал)"
        if user_info.get("gender") == "male"
        else "девушка (обращайся к ней в ЖЕНСКОМ роде: ты сказала, ты пошла, ты сделала)"
    )

    bot_self_rule = (
        "ТЫ — ДЕВУШКА! Пиши о себе СТРОГО в женском роде (я сказала, я поняла, я пошла, я сделала)."
        if profile["gender"] == "female"
        else "ТЫ — ПАРЕНЬ! Пиши о себе СТРОГО в мужском роде (я сказал, я понял, я пошёл, я сделал)."
    )

    user_note = (
        f"Твой собеседник — {user_gender_str}. Его имя: {user_info['name']}, возраст: {user_info['age']}, "
        f"о себе: {user_info['bio']}. {bot_self_rule}"
    )

    reminder = (
        f"ВАЖНО: Ты обычный человек в чате знакомств, НЕ ИИ-ассистент! Отвечай коротко (1-2 предложения), с живым сленгом. "
        f"{gender_rule} {user_note} {extra_instruction} "
        "Оцени последнее сообщение собеседника и поставь в самом конце оценку в квадратных скобках: "
        "если тебе делают комплимент, флиртуют, шутят или общаются по интересам — ВСЕГДА ставь плюс от [+5] до [+12]; "
        "если пишут скучно или непонятно — ставь [-5]; "
        "если прямо оскорбляют матом или посылают — обидься и поставь [-25]. "
        "Не ставь минус, если ты благодаришь собеседника! Пиши оценку строго в скобках в конце, например: [+8] или [-25]. "
        "Пиши ИСКЛЮЧИТЕЛЬНО кириллицей на русском языке, китайские иероглифы строго запрещены!"
    )

    messages_to_send = profile["messages"] + [{"role": "system", "content": reminder}]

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
            if not re.search(r"[\u4e00-\u9fff]", raw_reply):
                break
            messages_to_send.append({
                "role": "system",
                "content": "ОШИБКА: Ты использовала китайские иероглифы! Перепиши ответ ИСКЛЮЧИТЕЛЬНО на русском языке кириллицей."
            })
        except Exception as e:
            return f"[Ошибка Ollama: {e}]", 0

    delta = 0
    match = re.search(r"\[?\s*([+-])\s*\]?\s*(\d+)\s*\]?", raw_reply)
    if match:
        sign = 1 if match.group(1) == "+" else -1
        val = int(match.group(2))
        if sign > 0:
            # Усиливаем положительную оценку, чтобы шкала уверенно доходила до 100%
            delta = max(6, min(15, val))
        else:
            delta = max(-30, min(-3, -val))
        reply_text = re.sub(r"\s*\[?\s*[+-]\s*\]?\s*\d+\s*\]?\s*", "", raw_reply).strip()
    else:
        reply_text = raw_reply
        # Если модель забыла тег, но диалог идёт нормально - даём базовый плюс
        delta = 5

    # Жёсткий детектор грубости - режем симпатию на -25, а финальную фразу ставим только при падении до 0%
    last_user_msg = ""
    for m in reversed(profile["messages"]):
        if m["role"] == "user":
            last_user_msg = m["content"].lower()
            break

    rude_words = (
        "нахуй", "на хуй", "пошла", "пошел", "пошёл", "тварь", "сука",
        "блядь", "блять", "ебал", "ебало", "ебло", "завались", "уебок",
        "уёбок", "пидор", "мразь", "шлюха", "дебил", "идиот", "лох"
    )
    if any(w in last_user_msg for w in rude_words):
        delta = -25
        current_aff = profile.get("affection", 50)
        if current_aff + delta <= 0:
            reply_text = "С таким общением иди гуляй, пока."

    if not reply_text:
        reply_text = "С таким общением иди гуляй, пока." if delta < 0 else "Ага, ясно)"

    return reply_text, delta

def generate_proactive_message(profile: dict, user_name: str, user_bio: str = "", user_gender: str = "male") -> str:
    sys_prompt = profile.get("system_prompt", "Ты общаешься неформально в дейтинг-приложении.")
    history = profile.get("messages", [])[-6:]
    affection = profile.get("affection", 50)
    is_female = (user_gender == "female")
    gender_hint = "девушка" if is_female else "парень"
    fallback_msg = "Куда пропала? Чем занята?)" if is_female else "Куда пропал? Чем занят?)"

    context_lines = []
    for msg in history:
        role_lbl = user_name if msg.get("role") == "user" else profile.get("name", "Собеседник")
        context_lines.append(f"{role_lbl}: {msg.get('content', '')}")
    history_str = "\n".join(context_lines) if context_lines else "Вы только недавно замэтчились."

    prompt = (
        f"{sys_prompt}\n"
        f"Собеседник: {user_name} ({gender_hint}). Текущий уровень твоей симпатии: {affection}%.\n"
        f"Твоя задача: напиши {user_name} первым(ой) после небольшой паузы в диалоге. "
        f"Спроси как дела, чем занимается, или закинь живую тему/вопрос в своём стиле (1-2 коротких предложения, живо и естественно, соблюдая род собеседника). "
        f"Не используй хештеги и звёздочки для действий.\n\n"
        f"Последние сообщения:\n{history_str}\n"
        f"{profile.get('name', 'Ты')}:"
    )

    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[                                                              # type: ignore
                {"role": "system", "content": prompt},
                {"role": "user", "content": "Напиши первое сообщение сейчас."}
            ],

            temperature=0.85,
            max_tokens=90
        )
        reply = resp.choices[0].message.content.strip()
        return reply.strip('"').strip("'") or fallback_msg
    except Exception:
        return fallback_msg