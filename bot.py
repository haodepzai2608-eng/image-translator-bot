import io
import os
import discord
from discord import app_commands
from discord.ext import commands
from google import genai
from PIL import Image

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Thay số 0 bằng Channel ID nếu muốn khóa bot chỉ chạy trong 1 kênh duy nhất
ALLOWED_CHANNEL_ID = 0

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
      "Bạn là chuyên gia phân tích và dịch thuật game Dungeon Slasher. Hãy tìm"
      " và đọc CHÍNH XÁC DUY NHẤT phần điều kiện mở khóa ('Unlock Requirement',"
      " 'Unlocking Requirement(s)' hoặc 'Unlock Condition') trong ảnh chụp màn"
      " hình này. BỎ QUA hoàn toàn mô tả kỹ năng, chỉ số, hiệu ứng, nội tại,"
      " cốt truyện hay văn bản khác không liên quan đến điều kiện mở khóa.\n\n"
      "Dịch phần đó sang tiếng Việt theo đúng các quy tắc sau:\n"
      "1. **Văn phong logic & học thuật:** Diễn đạt mạch lạc, chặt chẽ về điều"
      " kiện - kết quả. Không dịch thoát ý lan man hay dùng từ lóng.\n"
      "2. **Quy ước thuật ngữ bắt buộc:**\n"
      "   - Chuyển đổi từ 'tier' / 'Tier' thành 'level' / 'Level' (ví dụ: Tier"
      " 3 -> Level 3).\n"
      "   - Giữ nguyên tiếng Anh đối với TOÀN BỘ danh từ chuyên ngành, tên"
      " riêng, tên nhân vật, tên boss, tên kỹ năng, tên vật"
      " phẩm/Artifact/Weapon, hiệu ứng trạng thái, synergy và chỉ số viết tắt"
      " (ví dụ: Bleed, Burn, Crit, Cooldown, Dash, Sub-skill, Main skill,"
      " Akron, CH05 Final Boss, Lightning Synergies, Unlock Requirement...).\n"
      "3. **Độ chính xác tuyệt đối:** Giữ nguyên các con số, phần trăm (%), ký"
      " hiệu toán học và điều kiện so sánh.\n\n"
      "Nếu trong ảnh không có phần điều kiện mở khóa, hãy trả về duy nhất câu:"
      " 'Không tìm thấy điều kiện mở khóa trong ảnh.'\n\n"
      "Nếu có, CHỈ trả về theo đúng định dạng sau:\n"
      "- **Gốc:** [chép chính xác văn bản tiếng Anh của phần điều kiện mở"
      " khóa]\n"
      "- **Dịch:** [bản dịch tiếng Việt chuẩn logic, học thuật]"
  )
  response = ai_client.models.generate_content(
      model="gemini-3.5-flash-lite", contents=[prompt, image]
  )
  return response.text


@bot.tree.command(
    name="translate",
    description="Chỉ dịch phần điều kiện mở khóa trong ảnh Dungeon Slasher",
)
@app_commands.describe(image="Ảnh chụp màn hình game cần dịch")
async def translate(
    interaction: discord.Interaction, image: discord.Attachment
):
  if ALLOWED_CHANNEL_ID != 0 and interaction.channel_id != ALLOWED_CHANNEL_ID:
    await interaction.response.send_message(
        f"Bot chỉ hoạt động ở kênh <#{ALLOWED_CHANNEL_ID}> nhé!", ephemeral=True
    )
    return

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
