# @fundamentalfanlar_bot

Tibbiy fundamental kafedrasi boti va Telegram Mini App (dizayn: "Tibbiy fundamental kafedrasi" canvas).

- `bot.py` — aiogram 3 bot (polling) + aiohttp server: `/app/` Mini App, `/app/api/data`, `/app/api/pdf`
- `webapp/index.html` — Mini App
- `data/<N>-semestr/<hafta>-hafta <nom>.pdf` — Gistologiya qo'llanmasi; yangi PDF qo'shish uchun shu papkaga shu nom bilan joylang
- `names.json` — mavzularning chiroyli nomlari

Render: Python, build `pip install -r requirements.txt`, start `python bot.py`, env `BOT_TOKEN`.
Render `RENDER_EXTERNAL_URL` ni o'zi beradi — Mini App manzili `<url>/app/`.
