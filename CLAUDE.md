# Проект: YouTube-студия (IQuarium + новые каналы)

Владелец — начинающий YouTube-автор, общается по-русски. Цель: несколько каналов, видео делаются кодом
(генераторы на Python), управление — локальной программой **YT Studio**. Работает на Windows-ноутбуке.

## Что где лежит
- `yt-studio/` — **главная программа** (локальное веб-приложение, FastAPI + SQLite + HTML/JS, киберпанк-дизайн).
  - запуск: `yt-studio\start.bat` (сам ставит библиотеки и голос) → открывается http://localhost:8000
  - обновление: `yt-studio\ОБНОВИТЬ.bat` (git pull + запуск)
  - `app.py` — API; `worker.py` — очередь рендера (парсит строки `STAGE x` / `PROGRESS a b` из генераторов);
    `generators.py` — реестр генераторов; `youtube.py` — OAuth/загрузка/аналитика (Google API);
    `assistant.py` — встроенный ассистент на Claude API (`claude-opus-5-5`); `web/index.html` — весь интерфейс.
  - данные и секреты: `yt-studio/data/` (НЕ в git): studio.sqlite, settings.json (ключ Claude, PIN), tokens/, client_secret.json.
  - готовые видео: `yt-studio/channels/<канал>/ready/...` (тоже не в git).
  - инструкции для владельца: `УСТАНОВКА.txt`, `ПОДКЛЮЧЕНИЕ_YOUTUBE.txt`, `ТЕЛЕФОН_IPHONE.txt`.
  - iPhone: та же программа открывается по Wi-Fi (сервер слушает 0.0.0.0:8000), вход по PIN, кнопка 📱 показывает QR.
- `cartoon/` — генераторы мультфильмов. Маскот канала IQuarium — **Профессор Окто** (`octo.py`),
  выпуски — `octo_episode.py <out.mp4> <id>`, контент выпусков — `octo_eps.py`.
- `shorts/` — генераторы IQ-Shorts, озвучка Kokoro (`shorts/tts/`, скачивается `python shorts\setup_tts.py`), брендинг.
- `channels/` — оформление и тексты новых каналов: Promptonaire (ИИ и заработок), Garage Chronicles (@GarageChroniclesTV, истории машин),
  Whatifology (анимированные истории). План — `channels/ПЛАН_3_КАНАЛОВ.txt`.
- `whatif/` — **главный формат: длинные (12–15 мин) истории «What If You…» на английском**. `engine.py` — персонажи, фоны, камера;
  `ep01_script.py` — сценарий (метки `[+1]` рост, `[0.5]` пауза), `ep01_scenes.py` — сцены, `voice.py` — озвучка, `sound.py` — музыка и звуки,
  `render.py --sheet i j out.png` — проверка кадров, `render.py --part i n` — рендер частями, `thumb.py` — обложка. Результат в `whatif/out/` (не в git).
  **Текущий стиль (проба, ждёт оценки владельца): `whatif/human/`** — 3D-персонажи на Blender с человеческой анатомией и скелетом (`pip install bpy opencv-python-headless pillow OpenEXR`, Python 3.13).
  `body.py` — лепка персонажа, одежда, лицо (список `CAST`); нужны данные MPFB2 (`git clone https://github.com/makehumancommunity/mpfb2`, путь в `MPFB_DATA`); `motion.py` — готовые движения (ходьба, бег…, Quaternius CC0, `clips/`), перенос на наш скелет, руки/ноги по IK;
  `scenes.py` — сцены (`still <сцена> <папка> <сек…>` — проверка кадра); `build.sh <папка>` — рендер; склейка — `toon3d/finish.py`. Декорации берутся из `toon3d/opening.py`.
  **Покраска `human/toon.py`** (ориентир владельца — «Удивительный цифровой цирк», берём только принципы, не персонажей): конфетная палитра `CANDY`/`CFG`, глянец, цветные тени и тонкий цветной контур, облака; нужен `pip install OpenEXR`; `LOOK=soft` — старый вид.
  Эффекты: `Burst` (звёздочки), `spring` (сжатие-растяжение) в `scenes.py`; игрушечные звуки — `sfx.py`. Одежда свободная (`Human.loose`), тело под ней не облегать. Сцена `turn` — облёт камерой для проверки со всех сторон. Рендер ~6 с на кадр (4 ядра).
  **Персонажи — подростки 17–18 лет: `human/teen.py`** (класс `Teen`, 6 голов роста, уличная одежда; ждёт оценки владельца). Аудитория — подростки. Детские персонажи с большой головой (`Human.face` в `body.py`) отклонены: «слишком детские». Проверка: сцены `cast` (состав) и `squad` (идут по коридору); остальные сцены ещё на старых героях (`Actor`).
  Отклонено владельцем: плоский 2D (`engine.py`), «ожившие картинки» (`living.py`, `painted/`: «как презентация»), куклы из трубок (`toon3d/kit.py` Puppet: «ошибки анатомии»). Нужны действие и движение персонажей в каждой сцене.
- `.claude/skills/video-review/` — навык разбора видео; прогонять КАЖДЫЙ ролик до показа владельцу.
- `videos/` — уже готовые ролики по папкам (Batch 01–03, Long Videos, Professor Octo).
- `assets/fonts/` — шрифты (Montserrat, Noto Color Emoji), пути в коде относительные.

## Нужно на ноутбуке
Python 3.12 (в PATH), FFmpeg (`winget install Gyan.FFmpeg`), `pip install -r yt-studio\requirements.txt`.

## Правила работы
- Перед действиями на компьютере владельца — коротко объясни и спроси разрешения.
- Не добавляй накрутки, ботов, обход правил YouTube; видео с ИИ помечаются (`containsSyntheticMedia`).
- Секреты из `yt-studio/data/` никуда не отправлять и не коммитить.
- Отвечай по-русски, просто, без лишней теории.
