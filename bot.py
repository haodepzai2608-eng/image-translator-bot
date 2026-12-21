import os
import base64
import logging

import aiohttp
import discord
from discord import app_commands

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("image-translator")

DISCORD_TOKEN = os.environ["DISCORD_TOKEN"]
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-6")
DEFAULT_LANG = os.environ.get("TARGET_LANG", "Vietnamese")
DEFAULT_SECTION = os.environ.get("TARGET_SECTION", "Unlocking Requirement(s)")

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # giới hạn ảnh của API
IMAGE_TYPES = {"image/png", "image/jpeg", "image/gif", "image/webp"}

intents = discord.Intents.default()
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)


async def translate_image(session: aiohttp.ClientSession, url: str, media_type: str, lang: str, section: str = DEFAULT_SECTION) -> str:
    async with session.get(url) as r:
        r.raise_for_status()
        data = await r.read()
    if len(data) > MAX_IMAGE_BYTES:
        return "Ảnh quá lớn (tối đa 5 MB)."

    prompt = (
        f"Trong ảnh này, tìm mục có tiêu đề \"{section}\" và chỉ dịch nội dung của mục đó sang {lang}. "
        "Yêu cầu:\n"
        "- Dùng văn phong học thuật, trang trọng, chính xác, mạch lạc; ưu tiên thuật ngữ chuẩn và cấu trúc câu rõ ràng.\n"
        "- GIỮ NGUYÊN, không dịch và không đổi chữ hoa/thường, tất cả danh từ riêng và thuật ngữ trong game: "
        "tên vật phẩm, NPC, kỹ năng (kể cả subskill), kẻ địch, địa điểm, hiệu ứng trạng thái (ví dụ Burn), "
        "cùng các nhãn trong ngoặc như (NPC), (Subskill), (Greater Artifact).\n"
        "- Giữ đúng các con số và ý nghĩa gốc, không thêm hay bớt thông tin.\n"
        "- Trình bày: dòng đầu là tiêu đề mục đã dịch, các dòng sau là nội dung đã dịch.\n"
        f"- Nếu ảnh không có mục \"{section}\", hãy nói ngắn gọn là không tìm thấy mục đó. "
        "Chỉ trả về bản dịch, không giải thích thêm."
    )
    payload = {
        "model": MODEL,
        "max_tokens": 1500,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image", "source": {
                    "type": "base64",
                    "media_type": media_type,
                    "data": base64.b64encode(data).decode(),
                }},
                {"type": "text", "text": prompt},
            ],
        }],
    }
    headers = {
        "x-api-key": ANTHROPIC_API_KEY,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    async with session.post("https://api.anthropic.com/v1/messages", json=payload, headers=headers) as r:
        body = await r.json()
        if r.status != 200:
            log.error("API error %s: %s", r.status, body)
            return "Lỗi khi gọi API dịch, thử lại sau nhé."
    return "".join(b.get("text", "") for b in body["content"] if b["type"] == "text").strip()


def chunk(text: str, size: int = 1900):
    for i in range(0, len(text), size):
        yield text[i:i + size]


@tree.command(name="translate", description="Dịch chữ trong ảnh")
@app_commands.describe(image="Ảnh cần dịch", language="Ngôn ngữ đích (mặc định: tiếng Việt)", section="Tên mục cần dịch (mặc định: Unlocking Requirement(s))")
async def translate(interaction: discord.Interaction, image: discord.Attachment, language: str = DEFAULT_LANG, section: str = DEFAULT_SECTION):
    if image.content_type not in IMAGE_TYPES:
        await interaction.response.send_message("Chỉ hỗ trợ PNG, JPEG, GIF, WebP.", ephemeral=True)
        return
    await interaction.response.defer(thinking=True)
    async with aiohttp.ClientSession() as session:
        result = await translate_image(session, image.url, image.content_type, language, section)
    parts = list(chunk(result)) or ["(trống)"]
    await interaction.followup.send(parts[0])
    for p in parts[1:]:
        await interaction.followup.send(p)


@tree.context_menu(name="Dịch ảnh")
async def translate_message(interaction: discord.Interaction, message: discord.Message):
    images = [a for a in message.attachments if a.content_type in IMAGE_TYPES]
    if not images:
        await interaction.response.send_message("Tin nhắn này không có ảnh.", ephemeral=True)
        return
    await interaction.response.defer(thinking=True)
    async with aiohttp.ClientSession() as session:
        for img in images[:4]:
            result = await translate_image(session, img.url, img.content_type, DEFAULT_LANG)
            for p in chunk(result):
                await interaction.followup.send(p)


@client.event
async def on_ready():
    await tree.sync()
    log.info("Đã đăng nhập: %s", client.user)


client.run(DISCORD_TOKEN)
