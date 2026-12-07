import asyncio
import html
import logging
import os
import re
import sys
import time

from telegram import InlineKeyboardButton as B, InlineKeyboardMarkup as M, Update
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler,
                          ContextTypes, MessageHandler, filters)

import config
import database as db
import manager

logging.basicConfig(format="%(asctime)s | %(levelname)s | %(message)s", level=logging.INFO)
log = logging.getLogger("vip-host")

HTML = ParseMode.HTML
LINE = "━━━━━━━━━━━━━━━━━━━━"


# ================= helpers =================
def e(x):
    return html.escape(str(x))


def is_admin(uid):
    return uid in config.ADMIN_IDS


def limit_for(uid):
    if is_admin(uid):
        return 10 ** 6
    return config.PREMIUM_LIMIT if db.is_premium(uid) else config.FREE_LIMIT


def plan_text(uid):
    if is_admin(uid):
        return "👑 ADMIN (Unlimited)"
    left = db.premium_left(uid)
    if left > 0:
        return f"💎 PREMIUM ({left // 86400} din baaki)"
    return "🆓 FREE"


def head(title):
    return f"<b>👑 {e(config.BOT_NAME)} 👑</b>\n{LINE}\n<b>{title}</b>\n{LINE}\n"


def log_path(fid):
    return os.path.join(config.LOGS_DIR, f"{fid}.log")


def main_kb(uid):
    rows = [
        [B("📤 Upload File", callback_data="upload"), B("📂 My Files", callback_data="files")],
        [B("⚡ Running", callback_data="running"), B("👤 Profile", callback_data="profile")],
        [B("💎 Premium", callback_data="premium"), B("📞 Owner", url=f"https://t.me/{config.OWNER_USERNAME.lstrip('@')}")],
    ]
    if is_admin(uid):
        rows.append([B("🛡 ADMIN PANEL 🛡", callback_data="adm:home")])
    return M(rows)


def back_kb(to="home"):
    return M([[B("🔙 Back", callback_data=to)]])


async def show(update: Update, text, kb=None):
    q = update.callback_query
    if q:
        try:
            await q.edit_message_text(text, parse_mode=HTML, reply_markup=kb)
        except BadRequest as ex:
            if "not modified" not in str(ex).lower():
                raise
    else:
        await update.effective_message.reply_text(text, parse_mode=HTML, reply_markup=kb)


async def guard(update: Update):
    u = update.effective_user
    db.upsert_user(u.id, u.username or "", u.full_name)
    if db.is_banned(u.id):
        msg = "🚫 <b>Aap BAN hain.</b> Owner se contact karein."
        if update.callback_query:
            await update.callback_query.answer("🚫 Banned", show_alert=True)
        else:
            await update.effective_message.reply_text(msg, parse_mode=HTML)
        return False
    if db.get_setting("locked") == "1" and not is_admin(u.id):
        msg = "🔒 <b>Bot abhi locked hai.</b> Thodi der baad try karein."
        if update.callback_query:
            await update.callback_query.answer("🔒 Bot locked", show_alert=True)
        else:
            await update.effective_message.reply_text(msg, parse_mode=HTML)
        return False
    return True


# ================= screens =================
async def home(update: Update):
    u = update.effective_user
    text = (head("𝗪𝗘𝗟𝗖𝗢𝗠𝗘") +
            f"👤 <b>Name:</b> {e(u.full_name)}\n"
            f"🆔 <b>ID:</b> <code>{u.id}</code>\n"
            f"💠 <b>Plan:</b> {plan_text(u.id)}\n"
            f"📂 <b>Files:</b> {db.count_files(u.id)}/{'∞' if is_admin(u.id) else limit_for(u.id)}\n"
            f"{LINE}\n"
            "🐍 Apni <code>.py</code> file upload karo aur 24/7 host karo!\n"
            "📦 Libraries ke liye <code>requirements.txt</code> bhi bhej sakte ho.")
    await show(update, text, main_kb(u.id))


async def files_screen(update: Update):
    uid = update.effective_user.id
    rows = []
    for f in db.list_files(uid):
        dot = "🟢" if manager.is_running(f["id"]) else "🔴"
        rows.append([B(f"{dot} {f['name']}", callback_data=f"f:{f['id']}")])
    rows.append([B("📤 Upload New", callback_data="upload")])
    rows.append([B("🔙 Back", callback_data="home")])
    txt = head("📂 𝗠𝗬 𝗙𝗜𝗟𝗘𝗦") + ("File choose karo 👇" if len(rows) > 2 else "Abhi koi file nahi hai. Upload karo!")
    await show(update, txt, M(rows))


async def file_screen(update: Update, fid):
    f = db.get_file(fid)
    uid = update.effective_user.id
    if not f or (f["user_id"] != uid and not is_admin(uid)):
        await show(update, "❌ File nahi mili.", back_kb("files"))
        return
    run = manager.is_running(fid)
    txt = (head("📄 𝗙𝗜𝗟𝗘 𝗣𝗔𝗡𝗘𝗟") +
           f"📛 <b>Name:</b> <code>{e(f['name'])}</code>\n"
           f"📡 <b>Status:</b> {'🟢 RUNNING' if run else '🔴 STOPPED'}\n"
           f"🕒 <b>Added:</b> {time.strftime('%d-%m-%Y %H:%M', time.localtime(f['added']))}")
    kb = M([
        [B("▶️ Start", callback_data=f"fa:{fid}:start"), B("⏹ Stop", callback_data=f"fa:{fid}:stop")],
        [B("🔄 Restart", callback_data=f"fa:{fid}:restart"), B("📜 Logs", callback_data=f"fa:{fid}:logs")],
        [B("🗑 Delete", callback_data=f"fa:{fid}:del")],
        [B("🔙 Back", callback_data="files")],
    ])
    await show(update, txt, kb)


async def admin_home(update: Update):
    locked = db.get_setting("locked") == "1"
    txt = (head("🛡 𝗔𝗗𝗠𝗜𝗡 𝗣𝗔𝗡𝗘𝗟") +
           f"🔐 Bot: {'🔒 LOCKED' if locked else '🔓 OPEN'}\n⚡ Running scripts: {len(manager.running_ids())}")
    kb = M([
        [B("📊 Stats", callback_data="adm:stats"), B("👥 Users", callback_data="adm:users")],
        [B("🚫 Ban", callback_data="adm:ban"), B("✅ Unban", callback_data="adm:unban")],
        [B("💎 Give Premium", callback_data="adm:prem"), B("❌ Remove Premium", callback_data="adm:unprem")],
        [B("📢 Broadcast", callback_data="adm:bc"), B("🖥 Running Scripts", callback_data="adm:run")],
        [B(f"💰 Payments ({len(db.pending_payments())})", callback_data="adm:pays")],
        [B("🔓 Unlock Bot" if locked else "🔒 Lock Bot", callback_data="adm:lock")],
        [B("🔙 Back", callback_data="home")],
    ])
    await show(update, txt, kb)


# ================= commands =================
async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if await guard(update):
        ctx.user_data.pop("await", None)
        await home(update)


async def cmd_admin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if await guard(update) and is_admin(update.effective_user.id):
        await admin_home(update)


# ================= callbacks =================
ASK = {
    "ban": "🚫 Jisko BAN karna hai uska <b>User ID</b> bhejo:",
    "unban": "✅ Jisko UNBAN karna hai uska <b>User ID</b> bhejo:",
    "prem": "💎 Format bhejo: <code>USER_ID DAYS</code>\nExample: <code>123456789 30</code>",
    "unprem": "❌ Jiska premium hatana hai uska <b>User ID</b> bhejo:",
    "bc": "📢 Jo message sabko bhejna hai wo ab bhejo:",
}


async def on_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if not await guard(update):
        return
    uid = q.from_user.id
    d = q.data
    await q.answer()

    if d == "home":
        ctx.user_data.pop("await", None)
        return await home(update)
    if d == "upload":
        return await show(update, head("📤 𝗨𝗣𝗟𝗢𝗔𝗗") +
                          f"Ab apni <code>.py</code> file yahan bhejo.\n"
                          f"📏 Max size: {config.MAX_FILE_MB} MB\n"
                          f"📦 <code>requirements.txt</code> bhejoge to libraries auto install hongi.", back_kb())
    if d == "files":
        return await files_screen(update)
    if d == "running":
        rows = [[B(f"🟢 {f['name']}", callback_data=f"f:{f['id']}")]
                for f in db.list_files(uid) if manager.is_running(f["id"])]
        rows.append([B("🔙 Back", callback_data="home")])
        return await show(update, head("⚡ 𝗥𝗨𝗡𝗡𝗜𝗡𝗚") + ("Ye scripts chal rahi hain 👇" if len(rows) > 1 else "Koi script run nahi ho rahi."), M(rows))
    if d == "profile":
        u = db.get_user(uid)
        return await show(update, head("👤 𝗣𝗥𝗢𝗙𝗜𝗟𝗘") +
                          f"🆔 <code>{uid}</code>\n💠 {plan_text(uid)}\n"
                          f"📂 Files: {db.count_files(uid)}/{'∞' if is_admin(uid) else limit_for(uid)}\n"
                          f"📅 Joined: {time.strftime('%d-%m-%Y', time.localtime(u['joined']))}", back_kb())
    if d == "premium":
        rows = [[B(f"💎 {days} din — {config.CURRENCY}{price}", callback_data=f"buy:{days}")]
                for days, price in config.PLANS]
        rows.append([B("🔙 Back", callback_data="home")])
        return await show(update, head("💎 𝗣𝗥𝗘𝗠𝗜𝗨𝗠 𝗣𝗟𝗔𝗡𝗦") +
                          f"🆓 Free: {config.FREE_LIMIT} files\n💎 Premium: {config.PREMIUM_LIMIT} files\n"
                          f"⚡ Priority support\n{LINE}\nPlan choose karo 👇", M(rows))
    if d.startswith("buy:"):
        days = int(d.split(":")[1])
        price = dict(config.PLANS).get(days)
        if price is None:
            return await show(update, "❌ Plan nahi mila.", back_kb("premium"))
        if not config.UPI_ID:
            return await show(update, head("💳 𝗣𝗔𝗬𝗠𝗘𝗡𝗧") + f"Payment ke liye owner se contact karo: {e(config.OWNER_USERNAME)}", back_kb("premium"))
        ctx.user_data["pay_plan"] = days
        return await show(update, head("💳 𝗣𝗔𝗬𝗠𝗘𝗡𝗧") +
                          f"💎 Plan: <b>{days} din</b>\n💰 Amount: <b>{config.CURRENCY}{price}</b>\n\n"
                          f"🏦 UPI ID: <code>{e(config.UPI_ID)}</code>\n👤 Name: {e(config.UPI_NAME)}\n{LINE}\n"
                          "1️⃣ Upar wali UPI ID par exact amount bhejo\n"
                          "2️⃣ Payment ka <b>screenshot</b> yahan bhejo\n"
                          "3️⃣ Admin check karke premium on kar dega ✅", back_kb("premium"))
    if d.startswith("pay:"):
        if not is_admin(uid):
            return await q.answer("⛔ Sirf admin ke liye", show_alert=True)
        return await pay_action(update, ctx, d)

    if d.startswith("f:"):
        return await file_screen(update, int(d.split(":")[1]))
    if d.startswith("fa:"):
        return await file_action(update, ctx, d)
    if d.startswith("adm:"):
        if not is_admin(uid):
            return await q.answer("⛔ Sirf admin ke liye", show_alert=True)
        return await admin_action(update, ctx, d)


async def file_action(update: Update, ctx, d):
    q = update.callback_query
    uid = q.from_user.id
    _, fid, act = d.split(":")
    fid = int(fid)
    f = db.get_file(fid)
    if not f or (f["user_id"] != uid and not is_admin(uid)):
        return await show(update, "❌ File nahi mili.", back_kb("files"))

    if act == "start":
        if manager.is_running(fid):
            return await q.answer("Already running 🟢", show_alert=True)
        manager.start(fid, f["path"], log_path(fid))
        db.set_auto(fid, 1)
        await asyncio.sleep(1)
    elif act == "stop":
        manager.stop(fid)
        db.set_auto(fid, 0)
    elif act == "restart":
        manager.stop(fid)
        manager.start(fid, f["path"], log_path(fid))
        db.set_auto(fid, 1)
        await asyncio.sleep(1)
    elif act == "logs":
        txt = manager.tail(log_path(fid))
        kb = M([[B("🔄 Refresh", callback_data=f"fa:{fid}:logs")], [B("🔙 Back", callback_data=f"f:{fid}")]])
        return await show(update, head("📜 𝗟𝗢𝗚𝗦") + f"<pre>{e(txt[-3000:])}</pre>", kb)
    elif act == "del":
        manager.stop(fid)
        try:
            os.remove(f["path"])
        except OSError:
            pass
        db.del_file(fid)
        return await files_screen(update)
    await file_screen(update, fid)


async def admin_action(update: Update, ctx, d):
    q = update.callback_query
    act = d.split(":")[1]

    if act == "home":
        ctx.user_data.pop("await", None)
        return await admin_home(update)
    if act == "stats":
        us = db.all_users()
        prem = sum(1 for u in us if db.is_premium(u["id"]))
        ban = sum(1 for u in us if u["banned"])
        return await show(update, head("📊 𝗦𝗧𝗔𝗧𝗦") +
                          f"👥 Users: <b>{len(us)}</b>\n💎 Premium: <b>{prem}</b>\n🚫 Banned: <b>{ban}</b>\n"
                          f"📂 Files: <b>{db.total_files()}</b>\n⚡ Running: <b>{len(manager.running_ids())}</b>\n"
                          f"💰 Kamai: <b>{config.CURRENCY}{db.earnings()[0]}</b> ({db.earnings()[1]} sales)",
                          back_kb("adm:home"))
    if act == "users":
        lines = []
        for u in db.all_users()[:40]:
            tag = "🚫" if u["banned"] else ("💎" if db.is_premium(u["id"]) else "🆓")
            lines.append(f"{tag} <code>{u['id']}</code> {e(u['name'])}")
        return await show(update, head("👥 𝗨𝗦𝗘𝗥𝗦 (last 40)") + ("\n".join(lines) or "Koi user nahi"), back_kb("adm:home"))
    if act in ASK:
        ctx.user_data["await"] = act
        return await show(update, head("🛡 𝗔𝗗𝗠𝗜𝗡") + ASK[act], back_kb("adm:home"))
    if act == "pays":
        pend = db.pending_payments()[:10]
        rows = []
        for p in pend:
            rows.append([B(f"✅ #{p['id']} {config.CURRENCY}{p['amount']} u{p['user_id']}", callback_data=f"pay:ok:{p['id']}"),
                         B("❌", callback_data=f"pay:no:{p['id']}")])
        rows.append([B("🔙 Back", callback_data="adm:home")])
        s, n = db.earnings()
        return await show(update, head("💰 𝗣𝗔𝗬𝗠𝗘𝗡𝗧𝗦") +
                          f"💵 Total kamai: <b>{config.CURRENCY}{s}</b> ({n} sales)\n⏳ Pending: <b>{len(pend)}</b>", M(rows))
    if act == "lock":
        db.set_setting("locked", "0" if db.get_setting("locked") == "1" else "1")
        return await admin_home(update)
    if act == "run":
        rows = []
        for fid in manager.running_ids():
            f = db.get_file(fid)
            if f:
                rows.append([B(f"⏹ {f['name']} (user {f['user_id']})", callback_data=f"adm:kill:{fid}")])
        rows.append([B("🔙 Back", callback_data="adm:home")])
        return await show(update, head("🖥 𝗥𝗨𝗡𝗡𝗜𝗡𝗚 𝗦𝗖𝗥𝗜𝗣𝗧𝗦") + ("Stop karne ke liye tap karo 👇" if len(rows) > 1 else "Koi script run nahi ho rahi."), M(rows))
    if act == "kill":
        fid = int(d.split(":")[2])
        manager.stop(fid)
        db.set_auto(fid, 0)
        await q.answer("⏹ Stopped", show_alert=True)
        d2 = "adm:run"
        return await admin_action(update, ctx, d2)


async def pay_action(update: Update, ctx, d):
    q = update.callback_query
    _, act, pid = d.split(":")
    p = db.get_payment(int(pid))
    if not p or p["status"] != "pending":
        return await q.answer("Ye payment pehle hi handle ho chuki hai", show_alert=True)
    if act == "ok":
        db.set_payment_status(p["id"], "approved")
        db.add_premium(p["user_id"], p["days"])
        note, user_msg = "✅ APPROVED", f"🎉 <b>Payment approve ho gayi!</b>\n💎 {p['days']} din ka PREMIUM on hai."
    else:
        db.set_payment_status(p["id"], "rejected")
        note, user_msg = "❌ REJECTED", f"❌ Aapki payment #{p['id']} reject hui. Galti lage to {e(config.OWNER_USERNAME)} se contact karo."
    try:
        await ctx.bot.send_message(p["user_id"], user_msg, parse_mode=HTML)
    except Exception:
        pass
    if q.message and q.message.photo:
        await q.edit_message_caption(f"{note} | #{p['id']} | user {p['user_id']} | {config.CURRENCY}{p['amount']}")
    else:
        await q.answer(note, show_alert=True)
        await admin_action(update, ctx, "adm:pays")


async def on_photo(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not await guard(update):
        return
    uid = update.effective_user.id
    days = ctx.user_data.get("pay_plan")
    msg = update.effective_message
    if not days:
        return await msg.reply_text("💎 Premium kharidne ke liye /start → Premium dabao.")
    price = dict(config.PLANS).get(days, 0)
    ctx.user_data.pop("pay_plan", None)
    fid = msg.photo[-1].file_id
    pid = db.add_payment(uid, days, price, fid)
    await msg.reply_text(f"✅ Screenshot mil gaya! Payment #{pid} admin check kar raha hai ⏳")
    kb = M([[B("✅ Approve", callback_data=f"pay:ok:{pid}"), B("❌ Reject", callback_data=f"pay:no:{pid}")]])
    cap = f"💰 Payment #{pid}\n👤 {update.effective_user.full_name} ({uid})\n💎 {days} din | {config.CURRENCY}{price}"
    for aid in config.ADMIN_IDS:
        try:
            await ctx.bot.send_photo(aid, fid, caption=cap, reply_markup=kb)
        except Exception:
            pass


# ================= text (admin input) =================
async def on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not await guard(update):
        return
    uid = update.effective_user.id
    mode = ctx.user_data.get("await")
    msg = update.effective_message
    if not mode or not is_admin(uid):
        return await msg.reply_text("📤 File upload karne ke liye <code>.py</code> file bhejo ya /start dabao.", parse_mode=HTML)
    ctx.user_data.pop("await", None)
    text = (msg.text or "").strip()

    if mode == "bc":
        sent = fail = 0
        status = await msg.reply_text("📢 Broadcast chal raha hai...")
        for u in db.all_users():
            if u["banned"]:
                continue
            try:
                await ctx.bot.send_message(u["id"], f"📢 <b>{e(config.BOT_NAME)}</b>\n{LINE}\n{e(text)}", parse_mode=HTML)
                sent += 1
            except Exception:
                fail += 1
            await asyncio.sleep(0.05)
        return await status.edit_text(f"✅ Done!\n📨 Sent: {sent}\n❌ Failed: {fail}", reply_markup=back_kb("adm:home"))

    parts = text.split()
    if not parts or not parts[0].isdigit():
        return await msg.reply_text("❌ Galat ID. Dobara try karo.", reply_markup=back_kb("adm:home"))
    target = int(parts[0])
    if not db.get_user(target):
        return await msg.reply_text("❌ Ye user bot use nahi karta.", reply_markup=back_kb("adm:home"))

    if mode == "ban":
        db.set_ban(target, True)
        for f in db.list_files(target):
            manager.stop(f["id"])
            db.set_auto(f["id"], 0)
        await msg.reply_text(f"🚫 <code>{target}</code> BAN ho gaya (scripts stop).", parse_mode=HTML, reply_markup=back_kb("adm:home"))
    elif mode == "unban":
        db.set_ban(target, False)
        await msg.reply_text(f"✅ <code>{target}</code> UNBAN ho gaya.", parse_mode=HTML, reply_markup=back_kb("adm:home"))
    elif mode == "prem":
        if len(parts) < 2 or not parts[1].isdigit():
            return await msg.reply_text("❌ Format: <code>USER_ID DAYS</code>", parse_mode=HTML, reply_markup=back_kb("adm:home"))
        db.add_premium(target, int(parts[1]))
        await msg.reply_text(f"💎 <code>{target}</code> ko {parts[1]} din premium mila.", parse_mode=HTML, reply_markup=back_kb("adm:home"))
        try:
            await ctx.bot.send_message(target, f"💎 <b>Mubarak ho!</b> Aapko {parts[1]} din ka PREMIUM mila.", parse_mode=HTML)
        except Exception:
            pass
    elif mode == "unprem":
        db.remove_premium(target)
        await msg.reply_text(f"❌ <code>{target}</code> ka premium hata diya.", parse_mode=HTML, reply_markup=back_kb("adm:home"))


# ================= file upload =================
SAFE = re.compile(r"[^A-Za-z0-9_.\-]")


async def on_document(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not await guard(update):
        return
    uid = update.effective_user.id
    msg = update.effective_message
    doc = msg.document
    name = SAFE.sub("_", os.path.basename(doc.file_name or "file"))
    ext = os.path.splitext(name)[1].lower()

    if doc.file_size and doc.file_size > config.MAX_FILE_MB * 1024 * 1024:
        return await msg.reply_text(f"❌ File bohot badi hai (max {config.MAX_FILE_MB} MB).")
    if ext != ".py" and name != "requirements.txt":
        return await msg.reply_text("❌ Sirf <code>.py</code> ya <code>requirements.txt</code> allowed hai.", parse_mode=HTML)

    udir = os.path.join(config.USERS_DIR, str(uid))
    os.makedirs(udir, exist_ok=True)
    path = os.path.join(udir, name)

    if name == "requirements.txt":
        tg = await doc.get_file()
        await tg.download_to_drive(path)
        status = await msg.reply_text("📦 Libraries install ho rahi hain... ⏳")
        try:
            proc = await asyncio.create_subprocess_exec(
                sys.executable, "-m", "pip", "install", "-r", path,
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
            out, _ = await asyncio.wait_for(proc.communicate(), timeout=300)
            ok = proc.returncode == 0
            tail = out.decode("utf-8", "ignore")[-1200:]
        except asyncio.TimeoutError:
            ok, tail = False, "Timeout (5 min)"
        return await status.edit_text(
            f"{'✅ Install complete' if ok else '❌ Install failed'}\n<pre>{e(tail)}</pre>", parse_mode=HTML)

    existing = db.get_file_by_name(uid, name)
    if not existing and db.count_files(uid) >= limit_for(uid):
        return await msg.reply_text(
            f"⚠️ Aapki limit ({limit_for(uid)} files) poori ho gayi.\n💎 Premium ke liye {e(config.OWNER_USERNAME)} se contact karo.",
            parse_mode=HTML)

    if existing:
        manager.stop(existing["id"])
    tg = await doc.get_file()
    await tg.download_to_drive(path)
    fid = existing["id"] if existing else db.add_file(uid, name, path)

    kb = M([[B("▶️ Start Now", callback_data=f"fa:{fid}:start")],
            [B("📂 My Files", callback_data="files")]])
    await msg.reply_text(head("✅ 𝗨𝗣𝗟𝗢𝗔𝗗𝗘𝗗") + f"📄 <code>{e(name)}</code>\nAb Start dabao 👇", parse_mode=HTML, reply_markup=kb)

    for aid in config.ADMIN_IDS:
        if aid != uid:
            try:
                await ctx.bot.send_message(aid, f"📥 Nayi file: <code>{e(name)}</code> | user <code>{uid}</code>", parse_mode=HTML)
            except Exception:
                pass


# ================= boot =================
async def post_init(app: Application):
    for f in db.autostart_files():
        if os.path.exists(f["path"]):
            manager.start(f["id"], f["path"], log_path(f["id"]))
            log.info("auto-started %s", f["name"])


def main():
    if not config.BOT_TOKEN or ":" not in config.BOT_TOKEN:
        sys.exit("❌ SETTINGS.txt me BOT_TOKEN daalo (BOX 1)!")
    if not config.ADMIN_IDS:
        sys.exit("❌ SETTINGS.txt me ADMIN_IDS daalo (BOX 2)!")
    db.init()
    app = Application.builder().token(config.BOT_TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("admin", cmd_admin))
    app.add_handler(CallbackQueryHandler(on_cb))
    app.add_handler(MessageHandler(filters.Document.ALL, on_document))
    app.add_handler(MessageHandler(filters.PHOTO, on_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    log.info("VIP Hosting Bot started")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
