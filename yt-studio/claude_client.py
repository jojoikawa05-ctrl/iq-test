"""One place that talks to the Claude API for structured answers (scripts, content plans).
Errors become ClaudeError with a short Russian message the owner sees in the app."""
import json, os
import settings

class ClaudeError(Exception):
    pass

def available():
    return bool(settings.load().get("anthropic_api_key") or os.environ.get("ANTHROPIC_API_KEY"))

def json_call(system, user, schema, effort="medium", max_tokens=16000):
    """Returns the parsed JSON object that matches `schema`."""
    import anthropic
    s = settings.load()
    key = s.get("anthropic_api_key") or None
    client = anthropic.Anthropic(api_key=key) if key else anthropic.Anthropic()
    try:
        r = client.beta.messages.create(
            model=s.get("model") or "claude-opus-5-5", max_tokens=max_tokens, system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        )
    except TypeError as e:                      # no credentials at all
        if "authentication" in str(e).lower() or "api_key" in str(e).lower():
            raise ClaudeError("Claude не подключён: вставьте API-ключ в «⚙ Настройках» (console.anthropic.com → API Keys).")
        raise
    except anthropic.AuthenticationError:
        raise ClaudeError("Claude не принял API-ключ. Проверьте ключ в «⚙ Настройках».")
    except anthropic.PermissionDeniedError as e:
        raise ClaudeError(f"Нет доступа к Claude: {e.message}")
    except anthropic.RateLimitError:
        raise ClaudeError("Слишком много запросов к Claude — повторите через минуту.")
    except anthropic.APIConnectionError:
        raise ClaudeError("Нет соединения с Claude — проверьте интернет.")
    except anthropic.APIStatusError as e:
        raise ClaudeError(f"Ошибка Claude API ({e.status_code}): {e.message}")
    if r.stop_reason == "refusal":
        raise ClaudeError("Claude отказался выполнить этот запрос. Переформулируйте тему.")
    if r.stop_reason == "max_tokens":
        raise ClaudeError("Ответ Claude получился слишком длинным. Уменьшите объём (длительность видео или число дней).")
    text = next((b.text for b in r.content if b.type == "text"), "")
    try:
        return json.loads(text)
    except ValueError:
        raise ClaudeError("Claude ответил в неверном формате — попробуйте ещё раз.")
