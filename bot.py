import io
import os
import discord
from discord import app_commands
from discord.ext import commands
from google import genai
from PIL import Image

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

ai_client = genai.Client(api_key=GEMINI_API_KEY)

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
  await bot.tree.sync()
  print(f"Bot da online duoi ten: {bot.user}")


async def dich_anh(image_bytes: bytes) -> str:
  image = Image.open(io.BytesIO(image_bytes))
  prompt = (
      "Bạn là một chuyên gia phân tích và dịch thuật game Dungeon Slasher."
      " Hãy đọc chính xác toàn bộ văn bản (đặc biệt là 'Unlock Condition', mô"
      " tả kỹ năng, chỉ số, hiệu ứng, nội tại) trong ảnh chụp màn hình này và"
      " dịch sang tiếng Việt theo đúng các quy tắc nghiêm ngặt sau:\n\n1. **Văn"
      " phong logic & học thuật:** Diễn đạt mạch lạc, rõ ràng, chặt chẽ về mặt"
      " điều kiện - kết quả (ví dụ: cơ chế kích hoạt, điều kiện mở khóa, tương"
      " tác chỉ số). Không dịch thoát ý lan man hay dùng từ lóng.\n2. **Quy ước"
      " thuật ngữ bắt buộc:**\n   - Chuyển đổi từ 'tier' / 'Tier' thành 'level'"
      " / 'Level' (ví dụ: Tier 3 -> Level 3).\n   - Giữ nguyên tiếng Anh đối"
      " với TOÀN BỘ danh từ chuyên ngành, tên riêng, tên nhân vật, tên kỹ năng,"
      " tên vật phẩm/Artifact/Weapon, hiệu ứng trạng thái và chỉ số viết tắt"
      " (ví dụ: Bleed, Burn, Crit, Cooldown, Dash, Sub-skill, Main skill, Unlock"
      " Condition...).\n3. **Độ chính xác tuyệt đối:** Giữ nguyên các con số,"
      " phần trăm (%), ký hiệu toán học và điều kiện so sánh.\n\nChỉ trả về"
      " theo đúng định dạng sau:\n- **Gốc:** [chép chính xác văn bản tiếng"
      " Anh]\n- **Dịch:** [bản dịch tiếng Việt chuẩn logic, học thuật]"
  )
  response = ai_client.models.generate_content(
      model="gemini-3.5-flash-lite", contents=[prompt, image]
  )
  return response.text


@bot.tree.command(
    name="translate",
    description="Dịch ảnh game Dungeon Slasher (logic, học thuật, giữ tên riêng)",
)
@app_commands.describe(image="Ảnh chụp màn hình game cần dịch")
async def translate(
    interaction: discord.Interaction, image: discord.Attachment
):
  if not image.content_type or not image.content_type.startswith("image/"):
    await interaction.response.send_message(
        "Tệp đính kèm không phải là hình ảnh!", ephemeral=True
    )
    return

  await interaction.response.defer()
  try:
    img_bytes = await image.read()
    ket_qua = await dich_anh(img_bytes)
    await interaction.followup.send(ket_qua)
  except Exception as e:
    await interaction.followup.send(f"Lỗi khi gọi Gemini API: {e}")


bot.run(DISCORD_TOKEN)
