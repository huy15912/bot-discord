import discord
import time
import json
import os

TOKEN = os.getenv("DISCORD_TOKEN")


DATA_FILE = "data.json"

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)

pending = []   # chờ ký
debts = []     # nợ chính thức


# =====================
# LOAD / SAVE DATA
# =====================
def load_data():
    global debts
    if not os.path.exists(DATA_FILE):
        debts = []
        return
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            content = f.read().strip()
            debts = json.loads(content) if content else []
    except:
        debts = []


def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(debts, f, indent=4)


load_data()


@client.event
async def on_ready():
    print(f"Bot đã online: {client.user}")


@client.event
async def on_message(message):
    if message.author.bot:
        return

    content = message.content.strip()
    now = time.time()

    # =====================
    # XÓA YÊU CẦU HẾT HẠN
    # =====================
    for p in pending[:]:
        if now - p["time"] > 60:
            pending.remove(p)
            await p["channel"].send(
                f"⏰ Khoản vay của <@{p['debtor']}> đã hết hạn (60s)"
            )

    # =====================
    # ^^cv @user <số>
    # =====================
    if content.startswith("^^cv "):
        if not message.mentions:
            await message.reply("❌ Cú pháp: `^^cv @user <số>`")
            return

        parts = content.split()
        if len(parts) < 3:
            await message.reply("❌ Cú pháp: `^^cv @user <số>`")
            return

        try:
            money = int(parts[-1])
            if money <= 0:
                raise ValueError
        except:
            await message.reply("❌ Số tiền phải là số nguyên dương")
            return

        debtor = message.mentions[0]

        pending.append({
            "owner": message.author.id,
            "debtor": debtor.id,
            "money": money,
            "time": now,
            "channel": message.channel
        })

        await message.channel.send(
            f"💸 <@{debtor.id}>, bạn có khoản vay **{money}** từ <@{message.author.id}>\n"
            f"Gõ `^^kyten yes` hoặc `^^kyten no` (hết hạn sau 60s)"
        )
        return

    # =====================
    # ^^kyten yes / no
    # =====================
    if content in ("^^kyten yes", "^^kyten no"):
        req = None
        for p in pending:
            if p["debtor"] == message.author.id:
                req = p
                break

        if not req:
            await message.reply("❌ Không có khoản vay nào để ký")
            return

        pending.remove(req)

        if content.endswith("yes"):
            found = False
            for d in debts:
                if d["debtor"] == req["debtor"] and d["owner"] == req["owner"]:
                    d["money"] += req["money"]
                    found = True
                    break

            if not found:
                debts.append({
                    "debtor": req["debtor"],
                    "owner": req["owner"],
                    "money": req["money"]
                })

            save_data()
            await message.channel.send("✅ Đã ký & chỉnh sửa khoản vay")
        else:
            await message.channel.send("❌ Đã từ chối khoản vay")
        return

    # =====================
    # ^^xn @user <số/all>
    # =====================
    if content.startswith("^^xn "):
        if not message.mentions:
            await message.reply("❌ Cú pháp: `^^xn @user <số/all>`")
            return

        target = message.mentions[0]
        value = content.split()[-1]

        for d in debts[:]:
            if d["debtor"] == target.id and d["owner"] == message.author.id:
                if value == "all":
                    debts.remove(d)
                    save_data()
                    await message.channel.send("🗑️ Đã xóa toàn bộ khoản nợ")
                    return

                try:
                    sub = int(value)
                    if sub <= 0:
                        raise ValueError
                except:
                    await message.reply("❌ Số tiền không hợp lệ")
                    return

                if sub >= d["money"]:
                    debts.remove(d)
                    await message.channel.send("🗑️ Đã xóa hết khoản nợ")
                else:
                    d["money"] -= sub
                    await message.channel.send(f"➖ Đã trừ {sub} vào khoản nợ,con nợ này còn thiếu {d['money']}")

                save_data()
                return

        await message.reply("❌ Không tìm thấy khoản nợ")
        return

    # =====================
    # ^^list
    # =====================
    if content == "^^list":
        if not debts:
            await message.channel.send("📭 Không có khoản nợ nào")
            return

        lines = []
        for i, d in enumerate(debts, 1):
            debtor = await client.fetch_user(d["debtor"])
            owner = await client.fetch_user(d["owner"])
            lines.append(
                f"{i}. {debtor.name} nợ {owner.name} {d['money']}"
            )

        await message.channel.send("```\n" + "\n".join(lines) + "\n```")
        return


client.run(TOKEN)



#