# Проект: YouTube-студия (IQuarium + новые каналы)

Владелец — начинающий YouTube-автор, общается по-русски. Цель: несколько каналов, видео делаются кодом
(генераторы на Python), управление — локальной программой **YT Studio**. Работает на Windows-ноутбуке.

## Что где лежит
- `yt-studio/` — **главная программа** (локальное веб-приложение, FastAPI + SQLite + HTML/JS, киберпанк-дизайн).
  - запуск: `yt-studio\start.bat` (сам ставит библиотеки и голос) → открывается http://localhost:8000
  - обновление: `yt-studio\ОБНОВИТЬ.bat` (git pull + запуск)
  - `app.py` — API; `worker.py` — очередь рендера (парсит строки `STAGE x` / `PROGRESS a b` из генераторов;
    генератор может положить рядом `<out>.mp4.json` с названием/описанием/сценарием — worker сохранит это в meta.json);
    `generators.py` — реестр генераторов; `youtube.py` — OAuth/загрузка (с `publishAt`)/аналитика канала и каждого видео;
    `assistant.py` — встроенный ассистент на Claude API (`claude-opus-5-5`); `web/index.html` — весь интерфейс.
  - **Видео для любого канала** (генератор `ai_video`): `profiles.py` — профиль канала (формат short/long, длительность, голос,
    стиль, аудитория, правила, время/пояс публикации, режим автопилота); `scriptwriter.py` — Claude пишет сценарий
    (structured output, сцены kind: title/bullets/big_number/compare/quote/question/fact), без ключа — английский текст владельца;
    `render_video.py` — озвучка Kokoro + рендер Skia + ffmpeg (NVENC). Skia рисовать ТОЛЬКО в нативном BGRA premul
    (`Surface.MakeRasterN32Premul`, картинки через `bgra_image`) — другие форматы в ~500 раз медленнее.
  - `claude_client.py` — общий вызов Claude (JSON по схеме, понятные русские ошибки).
  - `planner.py` — контент-план (таблица `plan`: идея → одобрено → делается → готово), Claude предлагает темы на 7 дней.
  - `autopilot.py` — раз в минуту: заполняет план, за 12 ч до публикации ставит видео, загружает на YouTube к нужному времени,
    раз в неделю отчёт; режимы off / approve / auto; журнал в таблице `events`; не даёт ноутбуку уснуть, пока включён.
  - `analyst.py` — еженедельный отчёт Claude + задачи (таблицы `reports`, `tasks`); его `learnings` идут в planner и scriptwriter.
  - `device.py` — адрес Tailscale для телефона вне дома, автозапуск (ярлык в автозагрузке), «не засыпать при закрытой крышке
    на зарядке» (powercfg, прежнее значение хранится в `kv`). Менять — только с самого ноутбука.
  - данные и секреты: `yt-studio/data/` (НЕ в git): studio.sqlite, settings.json (ключ Claude, PIN), tokens/, client_secret.json.
  - готовые видео: `yt-studio/channels/<канал>/ready/...` (тоже не в git).
  - инструкции для владельца: `УСТАНОВКА.txt`, `ПОДКЛЮЧЕНИЕ_YOUTUBE.txt`, `ТЕЛЕФОН_IPHONE.txt`.
  - iPhone: та же программа открывается по Wi-Fi (сервер слушает 0.0.0.0:8000), вход по PIN, кнопка 📱 показывает QR
    (вкладка «Вне дома» — адрес в Tailscale). Внизу на телефоне вкладки: Каналы, Видео, План, Очередь (с журналом автопилота), Ассистент.
  - Голоса Kokoro только английские (af_heart, am_adam, am_michael, am_puck) → видео на английском; темы можно писать по-русски.
  - Без Claude API-ключа и подключённого YouTube программа работает частично: нет сценариев/тем/отчётов от Claude и загрузки.
  - Проверять генератор без очереди: создать задание со статусом `cancelled` и запустить `python render_video.py out.mp4 <job_id>`.
- `cartoon/` — генераторы мультфильмов. Маскот канала IQuarium — **Профессор Окто** (`octo.py`),
  выпуски — `octo_episode.py <out.mp4> <id>`, контент выпусков — `octo_eps.py`.
- `shorts/` — генераторы IQ-Shorts, озвучка Kokoro (`shorts/tts/`, скачивается `python shorts\setup_tts.py`), брендинг.
- `channels/` — оформление и тексты новых каналов: Promptonaire (ИИ и заработок), Garage Chronicles (@GarageChroniclesTV, истории машин),
  Whatifology (анимированные истории). План — `channels/ПЛАН_3_КАНАЛОВ.txt`.
- `videos/` — уже готовые ролики по папкам (Batch 01–03, Long Videos, Professor Octo).
- `assets/fonts/` — шрифты (Montserrat, Noto Color Emoji), пути в коде относительные.

## Нужно на ноутбуке
Python 3.12 (в PATH), FFmpeg (`winget install Gyan.FFmpeg`), `pip install -r yt-studio\requirements.txt`.

## Правила работы
- Перед действиями на компьютере владельца — коротко объясни и спроси разрешения.
- Не добавляй накрутки, ботов, обход правил YouTube; видео с ИИ помечаются (`containsSyntheticMedia`).
- Секреты из `yt-studio/data/` никуда не отправлять и не коммитить.
- Тестовые данные (задания, видео, пункты плана, записи журнала) после проверки удалять — особенно записи вида «Загружено на YouTube»
  от заглушек: владелец читает журнал с телефона.
- Рабочая ветка — `studio-autopilot` (на GitHub). Git на ноутбуке без имени автора: коммитить с
  `git -c user.name="Claude" -c user.email="noreply@anthropic.com" commit ...`.
- Отвечай по-русски, просто, без лишней теории.
