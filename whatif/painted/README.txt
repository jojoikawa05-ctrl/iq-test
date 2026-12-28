НОВЫЙ СТИЛЬ (рисованные кадры + оживление). Запускать из пустой рабочей папки, по порядку:
1. paint_hero.py hero ; paint_shots.py face arena ; paint_giant.py giant  - Z-Image-Turbo (Apache 2.0), ~4 мин на кадр на CPU, нужно ~14 ГБ памяти
2. dec.py hero face arena giant            - проявка (отдельно, иначе не хватает памяти)
3. depth_upscale.py hero face arena giant  - глубина (Depth-Anything-V2-Small) и увеличение; нужен sr.pth = RealESRGAN_x4plus_anime_6B.pth с GitHub xinntao/Real-ESRGAN
4. demo.py still <кадр> <сек> | demo.py r <0-4>  - проверка кадра / рендер сцены (../living.py)
pip: torch diffusers transformers accelerate spandrel opencv-python-headless pillow
Правила: в запросе всегда один и тот же текст HERO и "flat 2D cel-shaded", слова epic/enormous уводят в 3D. Если рвутся края рук: меньше para, больше soft.
