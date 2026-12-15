"""@fundamentalfanlar_bot — Tibbiy fundamental kafedrasi boti va Mini App serveri."""
import asyncio, os, re, json, hmac, hashlib, logging
from urllib.parse import parse_qsl
from pathlib import Path
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import CommandStart
from aiogram.types import (Message, CallbackQuery, FSInputFile, InlineKeyboardMarkup,
                           InlineKeyboardButton as B, WebAppInfo, MenuButtonWebApp)

logging.basicConfig(level=logging.INFO)
TOKEN = os.environ["BOT_TOKEN"]
# Render o'zi beradi: RENDER_EXTERNAL_URL. Yoki WEBAPP_URL bilan qo'lda.
BASE_URL = (os.environ.get("WEBAPP_URL") or os.environ.get("RENDER_EXTERNAL_URL") or "").rstrip("/")
APP_URL = f"{BASE_URL}/app/" if BASE_URL else ""
ROOT = Path(__file__).parent
DATA = ROOT / "data"
CACHE_F = ROOT / "file_ids.json"
try:
    NAMES = json.loads((ROOT / "names.json").read_text(encoding="utf-8"))
except Exception:
    NAMES = {}

FANLAR = {"gis": "🔬 Gistologiya", "bio": "🧬 Biologiya", "bk": "⚗️ Biokimyo", "lot": "📜 Lotin tili"}


def mavzular(sem: int):
    """Semestr papkasidagi PDFlar: [(hafta, nom, yo'l)] hafta tartibida."""
    out = []
    for p in (DATA / f"{sem}-semestr").glob("*.pdf"):
        m = re.match(r"(\d+)-hafta (.+)\.pdf$", p.name)
        if m:
            h = int(m.group(1))
            out.append((h, NAMES.get(str(sem), {}).get(str(h), m.group(2)), p))
    return sorted(out)


def semestrlar():
    return sorted(int(p.name.split("-")[0]) for p in DATA.glob("*-semestr") if p.is_dir() and p.parent == DATA)


try:
    CACHE = json.loads(CACHE_F.read_text())
except Exception:
    CACHE = {}


def prez_path(sem: int, h: int):
    p = DATA / "prez" / f"{sem}-semestr" / f"{h}.pdf"
    return p if p.exists() else None


def video_path(sem: int, h: int):
    p = DATA / "video" / f"{sem}-semestr" / f"{h}.mp4"
    return p if p.exists() else None


async def send_pdf(bot: Bot, chat_id: int, sem: int, h: int, kind: str = "pdf"):
    """kind: 'pdf' — qo'llanma, 'prez' — ma'ruza prezentatsiyasi."""
    item = next((x for x in mavzular(sem) if x[0] == h), None)
    if not item:
        return False
    _, nom, qpath = item
    if kind == "video":
        path = video_path(sem, h)
        if not path:
            return False
        key = f"video:{sem}:{h}:{path.stat().st_size}"
        vid = CACHE.get(key) or FSInputFile(path, filename=f"{sem}-semestr {h}-mavzu video dars.mp4")
        msg = await bot.send_video(chat_id, vid, caption=f"🎬 <b>Video darslik · {sem}-semestr · {h}-mavzu</b>\n{nom}",
                                   supports_streaming=True, width=1920, height=1080,
                                   reply_markup=kb([[B(text="⬅️ Mavzular", callback_data=f"sem:{sem}")]]))
        if key not in CACHE and msg.video:
            CACHE[key] = msg.video.file_id
            try:
                CACHE_F.write_text(json.dumps(CACHE))
            except Exception:
                pass
        return True
    if kind == "prez":
        path = prez_path(sem, h)
        if not path:
            return False
        fname = f"{sem}-semestr {h}-mavzu prezentatsiya.pdf"
        cap = f"🖥 <b>Prezentatsiya · {sem}-semestr · {h}-mavzu</b>\n{nom}"
    else:
        path, fname = qpath, qpath.name
        cap = f"📖 <b>Gistologiya qo'llanmasi · {sem}-semestr · {h}-mavzu</b>\n{nom}"
    key = f"{kind}:{sem}:{h}:{path.stat().st_size}"
    doc = CACHE.get(key) or FSInputFile(path, filename=fname)
    msg = await bot.send_document(chat_id, doc, caption=cap,
                                  reply_markup=kb([[B(text="⬅️ Mavzular", callback_data=f"sem:{sem}")]]))
    if key not in CACHE:
        CACHE[key] = msg.document.file_id
        try:
            CACHE_F.write_text(json.dumps(CACHE))
        except Exception:
            pass
    return True


# ---------- klaviaturalar ----------
def kb(rows):
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_fanlar():
    rows = []
    if APP_URL:
        rows.append([B(text="📱 Ilovani ochish", web_app=WebAppInfo(url=APP_URL))])
    rows += [[B(text=v, callback_data=f"fan:{k}")] for k, v in FANLAR.items()]
    return kb(rows)


def kb_gis():
    return kb([[B(text="📚 Darsliklar", callback_data="gis:dars")],
               [B(text="⬅️ Fanlar", callback_data="home")]])


def kb_sem():
    return kb([[B(text=f"{s}-semestr", callback_data=f"sem:{s}") for s in semestrlar()],
               [B(text="⬅️ Orqaga", callback_data="fan:gis")]])


def kb_mavzu(sem):
    rows = [[B(text=f"{h}. {n}", callback_data=f"mv:{sem}:{h}")] for h, n, _ in mavzular(sem)]
    rows.append([B(text="⬅️ Semestrlar", callback_data="gis:dars")])
    return kb(rows)


# ---------- bot ----------
dp = Dispatcher()
SALOM = ("Assalomu alaykum! 👋\n\n<b>Tibbiy fundamental fanlar kafedrasi</b> boti.\n"
         "Ilovani oching yoki fanni shu yerda tanlang:")


@dp.message(CommandStart())
async def start(m: Message):
    await m.answer(SALOM, reply_markup=kb_fanlar())


async def edit(c: CallbackQuery, text, markup):
    try:
        await c.message.edit_text(text, reply_markup=markup)
    except Exception:
        await c.message.answer(text, reply_markup=markup)
    await c.answer()


@dp.callback_query(F.data == "home")
async def home(c: CallbackQuery):
    await edit(c, SALOM, kb_fanlar())


@dp.callback_query(F.data.startswith("fan:"))
async def fan(c: CallbackQuery):
    k = c.data.split(":")[1]
    if k == "gis":
        await edit(c, "🔬 <b>Gistologiya, sitologiya va embriologiya</b>\nBo'limni tanlang:", kb_gis())
    else:
        await c.answer(f"{FANLAR[k]} materiallari tez orada qo'shiladi.", show_alert=True)


@dp.callback_query(F.data == "gis:dars")
async def dars(c: CallbackQuery):
    await edit(c, "📚 <b>Gistologiya qo'llanmasi</b>\nSemestrni tanlang:", kb_sem())


@dp.callback_query(F.data.startswith("sem:"))
async def sem(c: CallbackQuery):
    s = int(c.data.split(":")[1])
    await edit(c, f"📚 <b>{s}-semestr</b> — mavzuni tanlang (har biri PDF):", kb_mavzu(s))


@dp.callback_query(F.data.startswith("mv:"))
async def mavzu(c: CallbackQuery):
    _, s, h = c.data.split(":")
    s, h = int(s), int(h)
    item = next((x for x in mavzular(s) if x[0] == h), None)
    if not item:
        return await c.answer("Topilmadi", show_alert=True)
    rows = [[B(text="📖 Qo'llanma (PDF)", callback_data=f"pdf:{s}:{h}:pdf")]]
    if prez_path(s, h):
        rows.append([B(text="🖥 Prezentatsiya", callback_data=f"pdf:{s}:{h}:prez")])
    if video_path(s, h):
        rows.append([B(text="🎬 Video darslik", callback_data=f"pdf:{s}:{h}:video")])
    rows.append([B(text="⬅️ Mavzular", callback_data=f"sem:{s}")])
    await edit(c, f"📚 <b>{s}-semestr · {h}-mavzu</b>\n{item[1]}\n\nMaterialni tanlang:", kb(rows))


@dp.callback_query(F.data.startswith("pdf:"))
async def pdf(c: CallbackQuery, bot: Bot):
    p = c.data.split(":")
    kind = p[3] if len(p) > 3 else "pdf"
    await c.answer("Yuborilmoqda…")
    if not await send_pdf(bot, c.message.chat.id, int(p[1]), int(p[2]), kind):
        await c.message.answer("Bu material topilmadi.")


# ---------- Mini App API ----------
def check_init_data(init_data: str):
    """Telegram WebApp initData imzosini tekshiradi; to'g'ri bo'lsa user dict qaytaradi."""
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
        got = pairs.pop("hash")
        check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
        secret = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
        calc = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(calc, got):
            return None
        return json.loads(pairs.get("user", "{}"))
    except Exception:
        return None


def build_app(bot: Bot):
    app = web.Application()

    async def health(_):
        return web.Response(text="ok")

    async def index(_):
        return web.FileResponse(ROOT / "webapp" / "index.html")

    async def api_data(_):
        d = {str(s): [{"h": h, "nom": n, "prez": bool(prez_path(s, h)), "video": bool(video_path(s, h))} for h, n, _ in mavzular(s)] for s in semestrlar()}
        return web.json_response({"gis": d})

    async def api_pdf(req):
        try:
            body = await req.json()
        except Exception:
            return web.json_response({"ok": False, "error": "Noto'g'ri so'rov"}, status=400)
        user = check_init_data(body.get("initData", ""))
        if not user or "id" not in user:
            return web.json_response({"ok": False, "error": "Ilovani Telegram ichida oching."}, status=403)
        try:
            kind = body.get("kind") if body.get("kind") in ("prez", "video") else "pdf"
            ok = await send_pdf(bot, int(user["id"]), int(body["sem"]), int(body["h"]), kind)
        except Exception as e:
            logging.exception("pdf")
            return web.json_response({"ok": False, "error": "Botga /start bosing, so'ng qayta urinib ko'ring."})
        return web.json_response({"ok": ok} if ok else {"ok": False, "error": "Mavzu topilmadi"})

    app.router.add_get("/", health)
    app.router.add_get("/app", lambda r: web.HTTPFound("/app/"))
    app.router.add_get("/app/", index)
    app.router.add_get("/app/api/data", api_data)
    app.router.add_post("/app/api/pdf", api_pdf)
    return app


async def main():
    bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    runner = web.AppRunner(build_app(bot))
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(os.environ.get("PORT", 10000))).start()
    if APP_URL:
        try:
            await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="Ilova", web_app=WebAppInfo(url=APP_URL)))
        except Exception:
            logging.exception("menu button")
    await bot.delete_webhook(drop_pending_updates=False)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
