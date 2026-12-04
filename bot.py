
import discord
from discord import app_commands
from discord.ext import commands
import json
import os

TOKEN = os.getenv("DISCORD_TOKEN")
ROLE_NAME = "성장도움단"
DATA_FILE = "data.json"

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "blocked": [],
        "requests": {},
        "on_duty": [],
        "reports": [],
        "next_report_id": 1
    }

data = load_data()

def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def is_team(member):
    return any(role.name == ROLE_NAME for role in member.roles)

def is_admin(member):
    return member.guild_permissions.administrator

def team_only(interaction):
    return is_team(interaction.user)

def admin_only(interaction):
    return is_admin(interaction.user)

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"로그인 완료: {bot.user}")

# 1. 배움 신청
@bot.tree.command(name="배움신청", description="배움을 신청합니다")
@app_commands.describe(내용="배우고 싶은 내용을 입력하세요")
async def 배움신청(interaction: discord.Interaction, 내용: str):
    uid = str(interaction.user.id)

    if uid in data["blocked"]:
        return await interaction.response.send_message(
            "현재 배움 신청이 차단된 상태입니다.", ephemeral=True
        )

    data["requests"][uid] = {
        "name": interaction.user.display_name,
        "content": 내용,
        "status": "신청"
    }
    save_data()

    await interaction.response.send_message(
        f"📚 {interaction.user.mention} 배움 신청 완료!\n내용: {내용}"
    )

# 2. 배움 차단
@bot.tree.command(name="배움차단", description="배움 신청을 차단합니다")
@app_commands.check(admin_only)
@app_commands.describe(대상="차단할 사용자", 사유="차단 사유")
async def 배움차단(
    interaction: discord.Interaction,
    대상: discord.Member,
    사유: str
):
    uid = str(대상.id)
    if uid not in data["blocked"]:
        data["blocked"].append(uid)
    save_data()

    await interaction.response.send_message(
        f"🚫 {대상.mention} 배움 신청 차단\n사유: {사유}"
    )

# 3. 배움 완료
@bot.tree.command(name="배움완료", description="배움 신청을 완료 처리합니다")
@app_commands.check(team_only)
@app_commands.describe(대상="완료 처리할 사용자")
async def 배움완료(interaction: discord.Interaction, 대상: discord.Member):
    uid = str(대상.id)

    if uid not in data["requests"]:
        return await interaction.response.send_message(
            "해당 사용자의 신청 기록이 없습니다.", ephemeral=True
        )

    data["requests"][uid]["status"] = "완료"
    save_data()

    await interaction.response.send_message(
        f"✅ {대상.mention}님의 배움이 완료 처리되었습니다!"
    )

# 4. 업무 보고
@bot.tree.command(name="업무보고", description="성장도움단 업무를 보고합니다")
@app_commands.check(team_only)
@app_commands.describe(내용="업무 보고 내용")
async def 업무보고(interaction: discord.Interaction, 내용: str):
    report_id = data["next_report_id"]

    data["reports"].append({
        "id": report_id,
        "user": interaction.user.display_name,
        "content": 내용,
        "status": "확인 대기"
    })
    data["next_report_id"] += 1
    save_data()

    await interaction.response.send_message(
        f"📝 업무 보고 완료!\n보고 번호: {report_id}\n내용: {내용}"
    )

# 5. 보고 확인 완료
@bot.tree.command(name="보고확인완료", description="업무 보고를 확인 완료합니다")
@app_commands.check(admin_only)
@app_commands.describe(보고번호="확인할 보고 번호")
async def 보고확인완료(interaction: discord.Interaction, 보고번호: int):
    for report in data["reports"]:
        if report["id"] == 보고번호:
            report["status"] = "확인 완료"
            save_data()
            return await interaction.response.send_message(
                f"✅ 보고 #{보고번호} 확인 완료!"
            )

    await interaction.response.send_message(
        "해당 보고 번호를 찾을 수 없습니다.", ephemeral=True
    )

# 6. 출근
@bot.tree.command(name="출근", description="성장도움단 업무를 시작합니다")
@app_commands.check(team_only)
async def 출근(interaction: discord.Interaction):
    uid = str(interaction.user.id)

    if uid in data["on_duty"]:
        return await interaction.response.send_message(
            "이미 출근 상태입니다.", ephemeral=True
        )

    data["on_duty"].append(uid)
    save_data()

    await interaction.response.send_message(
        f"🟢 {interaction.user.mention} 출근 완료!"
    )

# 7. 퇴근
@bot.tree.command(name="퇴근", description="성장도움단 업무를 종료합니다")
@app_commands.check(team_only)
async def 퇴근(interaction: discord.Interaction):
    uid = str(interaction.user.id)

    if uid not in data["on_duty"]:
        return await interaction.response.send_message(
            "현재 출근 상태가 아닙니다.", ephemeral=True
        )

    data["on_duty"].remove(uid)
    save_data()

    await interaction.response.send_message(
        f"🔴 {interaction.user.mention} 퇴근 완료!"
    )

# 8. 대기열
@bot.tree.command(name="대기열", description="출근 중인 성장도움단을 확인합니다")
async def 대기열(interaction: discord.Interaction):
    members = [
        f"<@{uid}>" for uid in data["on_duty"]
    ]

    if not members:
        message = "현재 출근 중인 성장도움단이 없습니다."
    else:
        message = "🟢 출근 중인 성장도움단\n" + "\n".join(members)

    await interaction.response.send_message(message)

# 9. 강제퇴근
@bot.tree.command(name="강제퇴근", description="성장도움단을 강제 퇴근시킵니다")
@app_commands.check(admin_only)
@app_commands.describe(대상="강제 퇴근시킬 사용자")
async def 강제퇴근(interaction: discord.Interaction, 대상: discord.Member):
    uid = str(대상.id)

    if uid not in data["on_duty"]:
        return await interaction.response.send_message(
            "해당 사용자는 출근 상태가 아닙니다.", ephemeral=True
        )

    data["on_duty"].remove(uid)
    save_data()

    await interaction.response.send_message(
        f"⚠️ {대상.mention} 강제 퇴근 처리되었습니다."
    )

@bot.tree.error
async def on_app_command_error(
    interaction: discord.Interaction,
    error: app_commands.AppCommandError
):
    if isinstance(error, app_commands.CheckFailure):
        message = "이 명령어를 사용할 권한이 없습니다."
    else:
        message = "명령어 실행 중 오류가 발생했습니다."

    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)

if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN 설정을 확인하세요.")

bot.run(TOKEN)

