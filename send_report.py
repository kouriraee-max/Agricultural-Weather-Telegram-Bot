
import asyncio
import datetime as dt
import html
import logging
import os
from zoneinfo import ZoneInfo

import aiohttp
import jdatetime

# =========================
# تنظیمات اصلی
# =========================

BOT_TOKEN = os.getenv("8817619282:AAEnUHh_Li08Jv5-nDG3VvLTk5H9Jtk8PtA", "").strip()

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN در متغیرهای محیطی تنظیم نشده است.")

# شناسه گروه و تاپیک
# فرمت: CHAT_ID:THREAD_ID
CHAT_IDS_RAW = os.getenv("CHAT_IDS", "").strip()

if not CHAT_IDS_RAW:
    raise ValueError("CHAT_IDS تنظیم نشده است.")

CHAT_IDS = []

for item in CHAT_IDS_RAW.split(","):
    item = item.strip()

    try:
        if ":" in item:
            chat_id, thread_id = item.split(":", 1)

            CHAT_IDS.append({
                "chat_id": int(chat_id),
                "message_thread_id": int(thread_id)
            })
        else:
            CHAT_IDS.append({
                "chat_id": int(item),
                "message_thread_id": None
            })

    except ValueError:
        raise ValueError(f"شناسه چت نامعتبر است: {item}")

# =========================
# زمان و منطقه زمانی
# =========================

TZ = ZoneInfo("Asia/Tehran")

BOT_TITLE = "هواشناسی کشاورزی آذربایجان"

# ساعت اجرای گزارش
SEND_TIME = dt.time(7, 0, tzinfo=TZ)

# =========================
# لاگ برنامه
# =========================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

logger.info("تنظیمات ربات با موفقیت بارگذاری شد.")
logger.info(f"تعداد مقصدهای ارسال: {len(CHAT_IDS)}")


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("agri-weather")

# ---------------------------------------------------------------------------
# شهرها (نام، عرض جغرافیایی، طول جغرافیایی)
# ---------------------------------------------------------------------------
PROVINCES = {
    "آذربایجان غربی": [
        ("ارومیه", 37.5527, 45.0761),
        ("خوی", 38.5503, 44.9521),
        ("مهاباد", 36.7631, 45.7222),
        ("میاندوآب", 36.9697, 46.1028),
        ("سلماس", 38.1973, 44.7653),
        ("پیرانشهر", 36.7019, 45.1414),
    ],
    "آذربایجان شرقی": [
        ("تبریز", 38.0962, 46.2738),
        ("مراغه", 37.3891, 46.2403),
        ("مرند", 38.4329, 45.7743),
        ("میانه", 37.4211, 47.7156),
        ("اهر", 38.4774, 47.0624),
        ("بناب", 37.3404, 46.0561),
        ("سراب", 37.9408, 47.5361),
        ("شبستر", 38.1806, 45.7058),
    ],
}

WEATHER_CODES = {
    0: "☀️ صاف", 1: "🌤 عمدتاً صاف", 2: "⛅ کمی ابری", 3: "☁️ ابری",
    45: "🌫 مه", 48: "🌫 مه یخ‌زده",
    51: "🌦 نمنم باران", 53: "🌦 نمنم باران", 55: "🌦 نمنم باران",
    56: "🌧 باران یخ‌زده", 57: "🌧 باران یخ‌زده",
    61: "🌧 باران ضعیف", 63: "🌧 باران", 65: "🌧 باران شدید",
    66: "🌧 باران یخ‌زده", 67: "🌧 باران یخ‌زده",
    71: "🌨 برف ضعیف", 73: "🌨 برف", 75: "❄️ برف شدید", 77: "🌨 دانه برف",
    80: "🌦 رگبار", 81: "🌧 رگبار", 82: "⛈ رگبار شدید",
    85: "🌨 رگبار برف", 86: "🌨 رگبار برف شدید",
    95: "⛈ رعدوبرق", 96: "⛈ رعدوبرق و تگرگ", 99: "⛈ رعدوبرق و تگرگ شدید",
}

API_URL = "https://api.open-meteo.com/v1/forecast"
DAILY_VARS = ",".join([
    "weather_code", "temperature_2m_max", "temperature_2m_min",
    "precipitation_sum", "precipitation_probability_max",
    "wind_gusts_10m_max", "et0_fao_evapotranspiration",
])


# ---------------------------------------------------------------------------
# دریافت داده
# ---------------------------------------------------------------------------
async def fetch_province(session: aiohttp.ClientSession, cities):
    """یک درخواست برای همه شهرهای یک استان (جلوگیری از خطای 429) + تلاش مجدد"""
    params = {
        "latitude": ",".join(str(c[1]) for c in cities),
        "longitude": ",".join(str(c[2]) for c in cities),
        "daily": DAILY_VARS,
        "timezone": "Asia/Tehran", "forecast_days": 3, "wind_speed_unit": "kmh",
    }
    data = None
    for attempt in range(1, 6):
        try:
            async with session.get(API_URL, params=params,
                                   timeout=aiohttp.ClientTimeout(total=60)) as r:
                if r.status in (429, 500, 502, 503, 504):
                    raise aiohttp.ClientResponseError(r.request_info, r.history, status=r.status)
                r.raise_for_status()
                data = await r.json()
                break
        except Exception as e:  # noqa: BLE001
            wait = 5 * attempt
            log.warning("fetch attempt %d failed: %r (retry in %ds)", attempt, e, wait)
            await asyncio.sleep(wait)
    if data is None:
        return []
    if isinstance(data, dict):  # وقتی فقط یک شهر باشد
        data = [data]

    out = []
    for (name, _, _), item in zip(cities, data):
        d = item["daily"]

        def v(key, i, default=0.0, d=d):
            x = d[key][i]
            return default if x is None else x

        out.append({
            "name": name,
            "code": int(v("weather_code", 0)),
            "tmax": v("temperature_2m_max", 0),
            "tmin": v("temperature_2m_min", 0),
            "rain": v("precipitation_sum", 0),
            "prob": v("precipitation_probability_max", 0),
            "gust": v("wind_gusts_10m_max", 0),
            "et0": v("et0_fao_evapotranspiration", 0),
            # دو روز آینده (امروز + فردا) برای هشدار سرمازدگی و بارش
            "tmin2": min(v("temperature_2m_min", 0), v("temperature_2m_min", 1)),
            "rain2": v("precipitation_sum", 0) + v("precipitation_sum", 1),
        })
    return out


# ---------------------------------------------------------------------------
# مرحله فنولوژیک (تقریبی برای آذربایجان) بر اساس ماه میلادی
# ---------------------------------------------------------------------------
def phase(month: int) -> str:
    if month in (12, 1, 2):
        return "dormant"      # خواب زمستانه
    if month in (3, 4):
        return "bloom"        # گلدهی و تشکیل میوه
    if month == 5:
        return "fruitset"     # تشکیل و رشد میوه
    if month in (6, 7, 8):
        return "summer"       # رشد میوه و مغزبندی
    if month in (9, 10):
        return "harvest"      # برداشت
    return "postharvest"      # آبان: پس از برداشت


PHASE_LABEL = {
    "dormant": "خواب زمستانه 🌳",
    "bloom": "گل‌دهی / تشکیل میوه 🌸",
    "fruitset": "رشد اولیه میوه 🫘",
    "summer": "رشد میوه و مغزبندی ☀️",
    "harvest": "برداشت 🧺",
    "postharvest": "پس از برداشت 🍂",
}


# ---------------------------------------------------------------------------
# موتور توصیه‌ها
# ---------------------------------------------------------------------------
def build_advice(cities: list[dict], month: int):
    ph = phase(month)
    almond, pistachio, common = [], [], []

    def names(cond):
        return "، ".join(c["name"] for c in cities if cond(c))

    frost0 = names(lambda c: c["tmin2"] <= 0)
    frost_light = names(lambda c: 0 < c["tmin2"] <= 2)
    heat = names(lambda c: c["tmax"] >= 36)
    rainy = names(lambda c: c["rain2"] >= 3 or c["prob"] >= 60)
    windy = names(lambda c: c["gust"] >= 45)
    high_et = names(lambda c: c["et0"] >= 6.5)
    very_cold = names(lambda c: c["tmin2"] <= -15)

    # --- سرما و یخبندان ---
    if ph == "bloom":
        if frost0:
            almond.append(f"🥶 <b>خطر سرمازدگی شکوفه</b> ({frost0}): بادام حساس‌ترین است. "
                          "آبیاری سبک عصر، دود دادن/روشن کردن آتش‌های کم‌دود در باغ در ساعات قبل از طلوع، "
                          "و استفاده از ضدیخ‌های مجاز با نظر کارشناس را در نظر بگیرید.")
            pistachio.append(f"🥶 سرمای زیر صفر در {frost0}: پسته در مرحله جوانه‌زنی/گل‌دهی آسیب‌پذیر است؛ "
                             "باغ‌های دشت‌های سردگیر و گودها را زیر نظر بگیرید.")
        elif frost_light:
            almond.append(f"⚠️ دمای شبانه نزدیک صفر در {frost_light}: احتمال سرمازدگی خفیف؛ "
                          "شب را پایش کنید.")
    elif ph in ("fruitset",) and frost0:
        almond.append(f"🥶 سرمای دیررس در {frost0}: میوه‌های تازه‌بسته در خطرند؛ اقدامات ضدیخبندان انجام دهید.")
        pistachio.append(f"🥶 سرمای دیررس در {frost0}: خوشه‌های جوان پسته را پایش کنید.")
    elif ph == "dormant":
        if very_cold:
            common.append(f"❄️ سرمای شدید (زیر ۱۵- درجه) در {very_cold}: درختان جوان را با گونی/کاه محافظت و "
                          "تنه را سفیدکاری کنید؛ در این روزها از هرس خودداری شود.")
        else:
            common.append("❄️ در دوره خواب هستیم: هرس اصلاحی، جمع‌آوری میوه‌های مومیایی‌شده و "
                          "سمپاشی زمستانه (روغن‌امولسیون/مس با نظر کارشناس) در روزهای بدون یخبندان و بدون باد انجام شود.")

    # --- بارش و بیماری قارچی ---
    if rainy:
        if ph in ("bloom", "fruitset"):
            almond.append(f"🌧 بارش در {rainy}: باران در زمان گل‌دهی گرده‌افشانی و فعالیت زنبور را کم می‌کند "
                          "و خطر بیماری‌های قارچی (شاتهول، پوسیدگی قهوه‌ای) را بالا می‌برد؛ "
                          "با نظر کارشناس قارچ‌کش حفاظتی را برنامه‌ریزی کنید و در زمان بارش سمپاشی نکنید.")
            pistachio.append(f"🌧 رطوبت و بارش در {rainy}: خطر بیماری‌های برگی و خوشه (مثل آلترناریا/بوتریتیس)؛ "
                             "تهویه مناسب باغ و پایش علائم را فراموش نکنید.")
        elif ph == "harvest":
            pistachio.append(f"🌧 بارش در {rainy}: برداشت پسته را تسریع کنید؛ پسته تازه را سریع هل‌گیری و "
                             "خشک کنید (حداکثر ۲۴ ساعت) تا از کپک و آلودگی آفلاتوکسین جلوگیری شود.")
            almond.append(f"🌧 بارش در {rainy}: بادام‌های برداشت‌شده را مرطوب نگذارید، "
                          "در محل سرپوشیده و با تهویه خشک کنید.")
        else:
            common.append(f"🌧 بارش در {rainy}: آبیاری را متناسب با میزان بارش کاهش دهید و از سمپاشی هم‌زمان با باران پرهیز کنید.")

    # --- باد ---
    if windy:
        common.append(f"💨 وزش باد شدید در {windy}: سمپاشی و کودپاشی محلولی انجام ندهید؛ "
                      "نهال‌های جوان را با شمع/قیم تقویت کنید و در فصل گل‌دهی ریزش شکوفه را مدنظر داشته باشید.")

    # --- گرما و آبیاری ---
    if ph in ("summer", "fruitset", "harvest"):
        if heat:
            almond.append(f"🔥 گرمای ≥۳۶° در {heat}: آبیاری را صبح زود یا عصر انجام دهید؛ "
                          "تنش آبی در دوره پرشدن مغز باعث ریزش و کاهش کیفیت می‌شود. "
                          "مراقب کنه تارتن (گرمای خشک) باشید.")
            pistachio.append(f"🔥 گرمای زیاد در {heat}: پسته گرما را تحمل می‌کند اما تنش آبی در "
                             "دوره مغزبندی (تیر–مرداد) باعث پوکی و خندانی نامناسب می‌شود؛ برنامه آبیاری را رعایت کنید.")
        if high_et:
            common.append(f"💧 تبخیر-تعرق بالا (≥۶٫۵ میلی‌متر) در {high_et}: "
                          "نیاز آبی درختان بالاست؛ مالچ‌پاشی و آبیاری عمیق‌تر توصیه می‌شود.")

    if ph == "postharvest":
        common.append("🍂 پس از برداشت: آبیاری پاییزه، کوددهی پایه (مواد آلی/فسفر/پتاس) و "
                      "جمع‌آوری میوه‌های باقی‌مانده روی درخت انجام شود.")

    # --- روز مناسب سمپاشی ---
    good_spray = all(c["gust"] < 20 and c["rain2"] < 1 and c["tmax"] < 32 and c["tmin"] > 3 for c in cities)
    if good_spray and ph != "dormant":
        common.append("✅ شرایط امروز برای سمپاشی (در صورت نیاز) مناسب است: باد کم و بدون بارش.")

    if not (almond or pistachio or common):
        common.append("✅ شرایط جوی امروز نگرانی خاصی ندارد؛ برنامه معمول باغ را ادامه دهید.")

    return ph, common, almond, pistachio


# ---------------------------------------------------------------------------
# قالب‌بندی پیام
# ---------------------------------------------------------------------------
def fmt_city(c: dict) -> str:
    desc = WEATHER_CODES.get(c["code"], "—")
    rain = f"🌧{c['rain']:.1f}mm" if c["rain"] >= 0.1 else "بدون بارش"
    return (f"• <b>{html.escape(c['name'])}</b>: {desc} | "
            f"{c['tmin']:.0f}° تا {c['tmax']:.0f}° | {rain} | 💨{c['gust']:.0f} km/h")


def fmt_province(title: str, cities: list[dict], month: int, header: str = "") -> str:
    ph, common, almond, pistachio = build_advice(cities, month)
    lines = []
    if header:
        lines += [header, ""]
    lines += [f"📍 <b>{title}</b>", ""]
    lines += [fmt_city(c) for c in cities]
    lines += ["", f"🌱 مرحله فنولوژیک تقریبی: <b>{PHASE_LABEL[ph]}</b>", ""]
    if common:
        lines += ["📌 <b>توصیه‌های عمومی</b>"] + [f"- {a}" for a in common] + [""]
    if almond:
        lines += ["🌰 <b>باغداران بادام</b>"] + [f"- {a}" for a in almond] + [""]
    if pistachio:
        lines += ["🥜 <b>باغداران پسته</b>"] + [f"- {a}" for a in pistachio] + [""]
    return "\n".join(lines).strip()


async def build_messages() -> list[str]:
    now = dt.datetime.now(TZ)
    jdate = jdatetime.datetime.fromgregorian(datetime=now)
    weekdays = ["شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه"]
    wd = weekdays[jdate.weekday()]
    header = (f"🌾 <b>{BOT_TITLE}</b>\n"
              f"📅 {wd} {jdate.day} {jdate.j_months_fa[jdate.month - 1]} {jdate.year}")

    results = []
    async with aiohttp.ClientSession() as session:
        for cities in PROVINCES.values():
            results.append(await fetch_province(session, cities))
            await asyncio.sleep(2)
    if not any(results):
        raise SystemExit("دریافت اطلاعات هواشناسی ناموفق بود (Open-Meteo).")

    messages = []
    for i, ((title, _), cities) in enumerate(zip(PROVINCES.items(), results)):
        if not cities:
            messages.append(f"⚠️ دریافت اطلاعات {title} با مشکل مواجه شد.")
            continue
        messages.append(fmt_province(title, cities, now.month, header if i == 0 else ""))

    messages.append("ℹ️ توصیه‌ها عمومی و بر اساس پیش‌بینی ۴۸ ساعت آینده است؛ "
                    "برای اقدامات تخصصی (سمپاشی، دز سموم) با کارشناس جهاد کشاورزی مشورت کنید.\n"
                    "🔖 منبع داده: Open-Meteo")
    return messages


# ---------------------------------------------------------------------------
# ارسال
# ---------------------------------------------------------------------------
async def send(session: aiohttp.ClientSession, dest: str, text: str) -> bool:
    chat_id, _, thread = dest.partition(":")
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML",
               "disable_web_page_preview": True}
    if thread:
        payload["message_thread_id"] = int(thread)  # تاپیک گروه
    try:
        async with session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=30)) as r:
            data = await r.json()
    except Exception as e:  # noqa: BLE001
        log.error("TELEGRAM ERROR (%s): %r", dest, e)
        return False
    if not data.get("ok"):
        log.error("TELEGRAM ERROR (%s): %s", dest, data.get("description"))
        return False
    return True


async def check_token(session: aiohttp.ClientSession) -> bool:
    """بررسی اعتبار توکن قبل از ارسال، برای تشخیص آسان‌تر خطا"""
    try:
        async with session.get(f"https://api.telegram.org/bot{BOT_TOKEN}/getMe",
                               timeout=aiohttp.ClientTimeout(total=30)) as r:
            data = await r.json()
    except Exception as e:  # noqa: BLE001
        log.error("TELEGRAM getMe ERROR: %r", e)
        return False
    if data.get("ok"):
        log.info("Token OK, bot: @%s", data["result"].get("username"))
        return True
    log.error("TOKEN INVALID: %s", data.get("description"))
    return False


async def main():
    messages = await build_messages()
    ok_any = False
    async with aiohttp.ClientSession() as session:
        if not await check_token(session):
            raise SystemExit("توکن نامعتبر است یا تلگرام در دسترس نیست؛ BOT_TOKEN را بررسی کنید.")
        for dest in CHAT_IDS:
            for msg in messages:
                ok_any |= await send(session, dest, msg)
                await asyncio.sleep(1)
    if not ok_any:
        raise SystemExit("هیچ پیامی ارسال نشد؛ BOT_TOKEN و CHAT_IDS را بررسی کنید.")


if __name__ == "__main__":
    asyncio.run(main())
