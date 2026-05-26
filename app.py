import os
import logging
import sys
import asyncio
import io
from collections import Counter
from PIL import Image
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import BufferedInputFile
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

# Check for BOT_TOKEN
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    logger.error("❌ BOT_TOKEN not set!")
    sys.exit(1)

logger.info("✅ BOT_TOKEN loaded")

# Initialize bot
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

def rgb_to_hex(rgb):
    """Convert RGB tuple to hex color code"""
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"

def get_dominant_colors(image_bytes, num_colors=5):
    """Extract dominant colors from image"""
    image = Image.open(io.BytesIO(image_bytes))
    
    # Convert to RGB if needed
    if image.mode != 'RGB':
        image = image.convert('RGB')
    
    # Resize for faster processing
    image.thumbnail((150, 150))
    
    # Get all pixels
    pixels = list(image.getdata())
    
    # Count color frequencies
    color_counts = Counter(pixels)
    
    # Get most common colors
    dominant = color_counts.most_common(num_colors)
    
    return [(rgb, count) for rgb, count in dominant]

def create_color_preview(colors):
    """Create a visual preview of the color palette"""
    # Create a 500x100 image with color swatches
    preview = Image.new('RGB', (500, 100), color='white')
    
    swatch_width = 500 // len(colors)
    for i, (rgb, _) in enumerate(colors):
        # Draw swatch
        for x in range(i * swatch_width, (i + 1) * swatch_width):
            for y in range(100):
                if x < 500:
                    preview.putpixel((x, y), rgb)
    
    # Save to bytes
    output = io.BytesIO()
    preview.save(output, format='PNG')
    output.seek(0)
    return output.getvalue()

@dp.message(Command("start"))
async def start_command(message: types.Message):
    logger.info(f"/start from {message.from_user.id}")
    await message.answer(
        "🎨 *Image Color Picker Bot*\n\n"
        "Send me any image, and I'll extract its dominant colors!\n\n"
        "📌 *How to use:*\n"
        "1. Send me a photo (JPG, PNG, WEBP)\n"
        "2. I'll identify the top 5 colors\n"
        "3. You'll get hex codes and a color palette\n\n"
        "✨ *Features:*\n"
        "- Extracts dominant colors\n"
        "- Shows hex codes (e.g., #FF5733)\n"
        "- Creates visual color palette\n"
        "- Perfect for designers!\n\n"
        "Send me an image to start!",
        parse_mode="Markdown"
    )

@dp.message(Command("help"))
async def help_command(message: types.Message):
    await message.answer(
        "📖 *Commands:*\n"
        "/start - Start the bot\n"
        "/help - Show this help\n\n"
        "🎯 *How it works:*\n"
        "1. Send any image\n"
        "2. Bot analyzes pixel colors\n"
        "3. Returns the 5 most common colors\n\n"
        "💡 *Use cases:*\n"
        "- Extract brand colors from logos\n"
        "- Get color schemes from photos\n"
        "- Find matching colors for design\n\n"
        "Send an image to get started!",
        parse_mode="Markdown"
    )

@dp.message(lambda message: message.photo or (message.document and message.document.mime_type and message.document.mime_type.startswith('image/')))
async def handle_image(message: types.Message):
    try:
        # Get the image file
        if message.photo:
            file_id = message.photo[-1].file_id
        else:
            file_id = message.document.file_id
        
        # Send processing message
        processing_msg = await message.answer("🎨 Analyzing colors...")
        
        # Download image
        file = await bot.get_file(file_id)
        file_bytes = await bot.download_file(file.file_path)
        
        # Extract colors
        dominant_colors = get_dominant_colors(file_bytes.getvalue(), 5)
        
        if not dominant_colors:
            await processing_msg.delete()
            await message.answer("❌ Could not extract colors. Try another image.")
            return
        
        # Create result message
        result = "🎨 *Dominant Colors*\n\n"
        for i, (rgb, count) in enumerate(dominant_colors, 1):
            hex_code = rgb_to_hex(rgb)
            percentage = (count / sum(c for _, c in dominant_colors)) * 100
            result += f"{i}. `{hex_code}` - {rgb}\n"
        
        # Create color palette preview
        palette_bytes = create_color_preview(dominant_colors)
        
        # Send results
        await message.answer_photo(
            photo=BufferedInputFile(palette_bytes, filename="palette.png"),
            caption=result,
            parse_mode="Markdown"
        )
        
        await processing_msg.delete()
        
    except Exception as e:
        logger.error(f"Error: {e}")
        await message.answer("❌ Failed to process image. Please try another image.")

@dp.message()
async def unknown_message(message: types.Message):
    await message.answer(
        "📸 Please send an image (photo or file) to extract colors.\n\n"
        "Send /start for instructions.",
        parse_mode="Markdown"
    )

async def main():
    logger.info("=" * 45)
    logger.info("🎨 IMAGE COLOR PICKER BOT STARTING")
    me = await bot.get_me()
    logger.info(f"🤖 Bot: @{me.username}")
    logger.info(f"🆔 Bot ID: {me.id}")
    logger.info("=" * 45)
    
    # Delete any existing webhook
    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("✅ Webhook deleted")
    
    logger.info("✅ Bot is polling for messages...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
