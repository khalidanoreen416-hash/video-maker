import asyncio
import glob
import os
import re
import edge_tts
from moviepy.editor import (
    AudioFileClip,
    CompositeAudioClip,
    CompositeVideoClip,
    ImageClip,
    concatenate_videoclips,
)
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def extract_details_from_filename(image_files):
    # Jis photo ke naam mein '-' ya 'RS' ho usay main photo samjhein
    chosen_file = image_files[0]
    for f in image_files:
        if "-" in f or "rs" in f.lower():
            chosen_file = f
            break

    base_name = os.path.splitext(os.path.basename(chosen_file))[0]
    # Price dhoondein (jaise RS 1340, Rs. 2200, 1500)
    price_match = re.search(r'(?:rs\.?\s*)?(\d{3,6})', base_name, re.IGNORECASE)
    if price_match:
        price_num = price_match.group(1)
        product_price = f"RS. {price_num}"
        # Naam se price wala hissa hata dein
        clean_name = re.sub(r'[-_]?\s*(?:rs\.?\s*)?\d{3,6}.*$', '', base_name, flags=re.IGNORECASE).strip()
    else:
        product_price = "SPECIAL OFFER"
        clean_name = base_name.replace("-", " ").replace("_", " ").strip()

    if not clean_name or clean_name.isdigit():
        clean_name = "Premium Quality Product"

    return clean_name, product_price

# Photos dhoondein
image_files = sorted(
    glob.glob("*.webp") + glob.glob("*.jpg") + glob.glob("*.jpeg") + glob.glob("*.png")
)
image_files = [f for f in image_files if not f.startswith("banner_") and not f.startswith("clean_")]

if not image_files:
    raise FileNotFoundError("Repository mein koi product photo nahi mili!")

PRODUCT_NAME, PRODUCT_PRICE = extract_details_from_filename(image_files)

# Agli file (upload_youtube.py) ke liye details save karein
with open("meta.txt", "w", encoding="utf-8") as f:
    f.write(f"{PRODUCT_NAME}\n{PRODUCT_PRICE}")

price_speech = f"Sirf {PRODUCT_PRICE.replace('RS. ', '')} rupay mein" if "RS." in PRODUCT_PRICE else "Behtareen discount offer ke sath"

SCRIPT_TEXT = (
    f"Dosto! Aaj hum aap ke liye laye hain {PRODUCT_NAME}. "
    f"{price_speech}, zabardast quality aur shandar design ke sath. "
    "Stock mehdood hai, poore Pakistan mein Cash on Delivery ke sath abhi order karne ke liye "
    "link par click karein!"
)

VOICE = "ur-PK-AsadNeural"
AUDIO_FILE = "voiceover.mp3"
OUTPUT_VIDEO = "promo_video.mp4"

async def generate_voice():
    communicate = edge_tts.Communicate(SCRIPT_TEXT, VOICE, rate="+5%")
    await communicate.save(AUDIO_FILE)

def create_banner_image(text, width, height, bg_color, text_color, output_path):
    img = Image.new("RGBA", (width, height), bg_color)
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
    except Exception:
        font = ImageFont.load_default()

    display_text = text[:36] + ("..." if len(text) > 36 else "")
    bbox = draw.textbbox((0, 0), display_text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    x = (width - text_w) // 2
    y = (height - text_h) // 2
    draw.text((x, y), display_text, font=font, fill=text_color)
    img.save(output_path, "PNG")

def zoom_effect(clip, zoom_ratio=0.03):
    def effect(get_frame, t):
        img = get_frame(t)
        h, w, _ = img.shape
        scale = 1 + (zoom_ratio * t)
        new_w, new_h = int(w * scale), int(h * scale)
        pil_img = Image.fromarray(img).resize((new_w, new_h), Image.Resampling.LANCZOS)
        left = (new_w - w) // 2
        top = (new_h - h) // 2
        return np.array(pil_img.crop((left, top, left + w, top + h)))

    return clip.fl(effect)

def create_video():
    asyncio.run(generate_voice())
    voice_audio = AudioFileClip(AUDIO_FILE)
    total_duration = voice_audio.duration + 0.5

    if os.path.exists("background.mp3"):
        bg_music = AudioFileClip("background.mp3").volumex(0.12)
        if bg_music.duration < total_duration:
            bg_music = bg_music.audio_loop(duration=total_duration)
        else:
            bg_music = bg_music.subclip(0, total_duration)
        final_audio = CompositeAudioClip([voice_audio, bg_music])
    else:
        final_audio = voice_audio

    create_banner_image(PRODUCT_NAME.upper(), 980, 120, (20, 20, 20, 240), (255, 255, 255, 255), "banner_top.png")
    create_banner_image(f"ONLY {PRODUCT_PRICE} • ORDER NOW", 980, 110, (220, 38, 38, 245), (255, 255, 255, 255), "banner_bottom.png")

    top_banner = ImageClip("banner_top.png").set_position(("center", 160)).set_duration(total_duration)
    bottom_banner = ImageClip("banner_bottom.png").set_position(("center", 1620)).set_duration(total_duration)

    duration_per_img = total_duration / len(image_files)
    clips = []

    for idx, img_path in enumerate(image_files):
        clean_path = f"clean_{idx}.jpg"
        img = Image.open(img_path).convert("RGBA")
        white_bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        final_img = Image.alpha_composite(white_bg, img).convert("RGB")
        final_img.save(clean_path, "JPEG", quality=95)

        img_clip = ImageClip(clean_path).resize(width=940).set_position("center").set_duration(duration_per_img)
        bg = ImageClip(np.full((1920, 1080, 3), 245, dtype=np.uint8)).set_duration(duration_per_img)
        combined = CompositeVideoClip([bg, img_clip], size=(1080, 1920))
        combined = zoom_effect(combined, zoom_ratio=0.03)
        clips.append(combined)

    slides = concatenate_videoclips(clips, method="compose")
    final_video = CompositeVideoClip([slides, top_banner, bottom_banner], size=(1080, 1920)).set_audio(final_audio)

    final_video.write_videofile(
        OUTPUT_VIDEO,
        fps=30,
        codec="libx264",
        audio_codec="aac",
        preset="ultrafast"
    )

if __name__ == "__main__":
    create_video()
