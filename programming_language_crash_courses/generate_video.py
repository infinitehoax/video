# generate_video.py
import os
import sys
import json
import math
import subprocess
import asyncio
import urllib.request
from PIL import Image, ImageDraw, ImageFont

# Import script definitions
try:
    from video_script import SCENES
except ImportError:
    print("Error: video_script.py not found or invalid.")
    sys.exit(1)

# Configuration constants
FFPROBE_CMD = "ffprobe"
FFMPEG_CMD = "ffmpeg"
DEFAULT_FPS = 30
OUTPUT_WIDTH = 1920
OUTPUT_HEIGHT = 1080
AUDIO_DIR = "assets/audio"
FRAME_DIR = "assets/frames"
BGM_URL = "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3"
BGM_PATH = "assets/soundhelix_bgm.mp3"

os.makedirs(AUDIO_DIR, exist_ok=True)
os.makedirs(FRAME_DIR, exist_ok=True)


def download_bgm():
    """Downloads the background music track if it does not already exist."""
    if not os.path.exists(BGM_PATH):
        print(f"Downloading background music from {BGM_URL}...")
        try:
            urllib.request.urlretrieve(BGM_URL, BGM_PATH)
            print("Background music downloaded successfully.")
        except Exception as e:
            print(f"Warning: Failed to download BGM ({e}). Background music will be simulated or skipped.")


async def generate_tts_for_scene(scene_id, text):
    """Generates a TTS narration file and extracts word boundaries for exact word-level synchronization."""
    import edge_tts
    output_audio_path = f"{AUDIO_DIR}/{scene_id}.mp3"
    output_timing_path = f"{AUDIO_DIR}/{scene_id}_words.json"

    if os.path.exists(output_audio_path) and os.path.exists(output_timing_path):
        print(f"TTS audio and word timings for {scene_id} already exist. Skipping generation.")
        with open(output_timing_path, "r") as f:
            return output_audio_path, json.load(f)

    print(f"Generating TTS and extracting WordBoundary events for scene {scene_id}...")
    voice = "en-US-AriaNeural" if int(scene_id[1:]) % 2 == 0 else "en-US-GuyNeural"

    communicate = edge_tts.Communicate(text, voice, boundary="WordBoundary")
    submaker = edge_tts.SubMaker()

    with open(output_audio_path, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                submaker.feed(chunk)

    # Gather precise word boundaries in seconds
    word_boundaries = []
    for cue in submaker.cues:
        word_boundaries.append({
            "word": cue.content,
            "start": cue.start.total_seconds(),
            "end": cue.end.total_seconds()
        })

    with open(output_timing_path, "w") as f:
        json.dump(word_boundaries, f, indent=2)

    print(f"TTS audio and word timings saved for {scene_id}")
    return output_audio_path, word_boundaries


def get_audio_duration(file_path):
    """Calculates the exact duration in seconds of an audio file using ffprobe."""
    try:
        cmd = [
            FFPROBE_CMD, "-v", "error", "-show_entries",
            "format=duration", "-of", "default=noprint_wrappers=1:nokey=1",
            file_path
        ]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
        return float(result.stdout.strip())
    except Exception as e:
        print(f"Warning: ffprobe failed on {file_path}. Estimating duration using word count.")
        scene_id = os.path.basename(file_path).split('.')[0].replace('_words', '')
        scene = next((s for s in SCENES if s["id"] == scene_id), None)
        if scene:
            words = len(scene["voiceover"].split())
            return max(5.0, (words / 2.5) + 1.5)
        return 5.0


def generate_fluid_gradient_bg(width, height, frame_idx, total_frames):
    """Generates an abstract, shifting fluid gradient background (PIL backup)."""
    img = Image.new("RGBA", (width, height))
    draw = ImageDraw.Draw(img)

    t = (frame_idx / total_frames) * 2 * math.pi
    r1 = int(12 + 8 * math.sin(t))
    g1 = int(12 + 10 * math.cos(t))
    b1 = int(22 + 12 * math.sin(t + 1))

    r2 = int(35 + 15 * math.sin(t + 2))
    g2 = int(25 + 12 * math.cos(t + 3))
    b2 = int(75 + 20 * math.sin(t + 4))

    for y in range(height):
        factor = y / height
        r = int(r1 + (r2 - r1) * factor)
        g = int(g1 + (g2 - g1) * factor)
        b = int(b1 + (b2 - b1) * factor)
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))

    return img


def draw_circular_timer(draw, center, radius, progress, number, elapsed_time):
    """Draws a premium shrinking circular progress timer with a pulsing center number (PIL backup)."""
    cx, cy = center
    angle = 360 * progress
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], outline=(50, 50, 70, 255), width=6)
    if progress > 0:
        bbox = [cx - radius, cy - radius, cx + radius, cy + radius]
        draw.arc(bbox, start=-90, end=int(-90 + angle), fill=(124, 108, 255, 255), width=8)

    pulse = 1.0 + 0.15 * math.sin(elapsed_time * 2 * math.pi)
    font_size = int(50 * pulse)
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except IOError:
        font = ImageFont.load_default()

    text = str(number)
    tw, th = draw.textsize(text, font=font) if hasattr(draw, "textsize") else (font_size * 0.6, font_size)
    draw.text((cx - tw/2, cy - th/2), text, font=font, fill=(255, 255, 255, 255))


def render_scene_to_mp4(scene, duration, output_path):
    """Renders individual frames for a scene and compiles them into an MP4 clip with the voiceover (PIL backup)."""
    print(f"PIL Rendering scene {scene['id']} ({scene['title']}) for {duration:.2f}s...")
    total_frames = int(duration * DEFAULT_FPS)
    audio_path = f"{AUDIO_DIR}/{scene['id']}.mp3"

    try:
        font_title = ImageFont.truetype("arial.ttf", 48)
        font_body = ImageFont.truetype("arial.ttf", 36)
    except IOError:
        font_title = ImageFont.load_default()
        font_body = ImageFont.load_default()

    ffmpeg_cmd = [
        FFMPEG_CMD, "-y",
        "-f", "image2pipe",
        "-vcodec", "png",
        "-r", str(DEFAULT_FPS),
        "-i", "-",
        "-i", audio_path,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-shortest",
        output_path
    ]

    try:
        p = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
    except Exception as e:
        print(f"Error opening FFmpeg pipeline for writing: {e}")
        return False

    for f in range(total_frames):
        bg = generate_fluid_gradient_bg(OUTPUT_WIDTH, OUTPUT_HEIGHT, f, total_frames)
        draw = ImageDraw.Draw(bg)
        draw.text((80, 50), f"Section: {scene['section']}", font=font_body, fill=(180, 180, 200, 255))

        t_normalized = min(1.0, f / (DEFAULT_FPS * 1.5))
        cubic_ease = 1 - math.pow(1 - t_normalized, 3)
        title_y = int(120 + 40 * cubic_ease)
        title_alpha = int(255 * t_normalized)
        draw.text((80, title_y), scene["title"], font=font_title, fill=(255, 255, 255, title_alpha))

        v_type = scene["visuals"].get("type")
        if v_type == "interactive_quiz":
            sentence = scene["visuals"]["sentence"]
            draw.text((80, 280), "Quiz Question: Identify the target words!", font=font_body, fill=(255, 223, 0, 255))
            draw.text((80, 360), sentence, font=font_title, fill=(255, 255, 255, 255))
            countdown_duration = scene["visuals"]["timer"]
            elapsed_time = f / DEFAULT_FPS
            quiz_start_time = max(0.0, duration - countdown_duration - 1.0)

            if elapsed_time >= quiz_start_time:
                timer_elapsed = elapsed_time - quiz_start_time
                timer_progress = max(0.0, 1.0 - (timer_elapsed / countdown_duration))
                seconds_remaining = max(0, math.ceil(countdown_duration - timer_elapsed))
                draw_circular_timer(draw, (960, 680), 100, timer_progress, seconds_remaining, elapsed_time)
            else:
                draw.text((80, 500), "Prepare for the countdown...", font=font_body, fill=(150, 150, 170, 255))

        elif v_type == "sentence_highlight":
            sentence = scene["visuals"]["sentence"]
            draw.text((80, 280), "Live Syntax Highlights:", font=font_body, fill=(150, 150, 170, 255))
            draw.text((80, 360), sentence, font=font_title, fill=(255, 255, 255, 255))
            highlights = scene["visuals"]["highlights"]
            for idx, h in enumerate(highlights):
                reveal_time = 1.0 + idx * 1.5
                if (f / DEFAULT_FPS) >= reveal_time:
                    bullet_y = 500 + idx * 70
                    draw.rounded_rectangle([80, bullet_y, 110, bullet_y + 30], radius=5, fill=h["color"])
                    draw.text((130, bullet_y - 5), f"{h['word']} -> {h['label']}", font=font_body, fill=(255, 255, 255, 255))

        elif v_type == "content_deep":
            categories = scene["visuals"]["categories"]
            draw.text((80, 260), "Key Classifications:", font=font_body, fill=(150, 150, 170, 255))
            for idx, cat in enumerate(categories):
                reveal_time = 1.0 + idx * 1.2
                if (f / DEFAULT_FPS) >= reveal_time:
                    cat_y = 340 + idx * 80
                    bar_progress = min(1.0, ((f / DEFAULT_FPS) - reveal_time) * 2)
                    bar_width = int(600 * bar_progress)
                    draw.rectangle([80, cat_y + 45, 80 + bar_width, cat_y + 50], fill=(124, 108, 255, 255))
                    draw.text((80, cat_y), f"• {cat}", font=font_body, fill=(255, 255, 255, 255))

        else:
            bullets = scene["visuals"].get("highlights", [])
            draw.text((80, 280), "Core Foundations:", font=font_body, fill=(150, 150, 170, 255))
            for idx, bullet in enumerate(bullets):
                reveal_time = 1.5 + idx * 1.2
                if (f / DEFAULT_FPS) >= reveal_time:
                    bullet_y = 360 + idx * 80
                    draw.text((120, bullet_y), f"➔ {bullet}", font=font_body, fill=(255, 223, 0, 255))

        try:
            bg.save(p.stdin, "PNG")
        except IOError:
            break

    p.stdin.close()
    p.wait()
    return True


def build_hyperframes_html(scene_durations, scene_word_timings):
    """Builds a highly premium, synchronized, single-file index.html with exact audio timings."""
    print("Generating premium synchronized index.html for HyperFrames...")

    # 1. Compute timeline offsets
    current_time = 5.0 # Intro takes first 5 seconds
    scene_offsets = {}
    for scene in SCENES:
        scene_offsets[scene["id"]] = current_time
        current_time += scene_durations[scene["id"]]

    total_duration = current_time

    # Generate HTML content dynamically
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=1920, height=1080">
  <title>Python in 30 Mins Masterclass</title>
  <!-- GSAP for robust transitions and typography highlights -->
  <script src="https://cdn.jsdelivr.net/npm/gsap@3.12.2/dist/gsap.min.js"></script>
  <!-- Three.js for slow-rotating 3D abstract geometry background -->
  <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/@hyperframes/core/dist/hyperframe.runtime.iife.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/@hyperframes/shader-transitions/dist/index.global.js"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;700&family=JetBrains+Mono&display=swap" rel="stylesheet">

  <style>
    :root {{
      --bg: #030303;
      --surface: #0a0a0c;
      --accent: #306998;
      --accent-secondary: #ffd43b;
      --accent-glow: rgba(48, 105, 152, 0.4);
      --highlight: #f59e0b;
      --text: #f4f4f5;
      --text-muted: #a1a1aa;
      --font-display: 'Space Grotesk', sans-serif;
      --font-mono: 'JetBrains Mono', monospace;
    }}

    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    html, body {{
      width: 1920px; height: 1080px; overflow: hidden;
      background: var(--bg); color: var(--text); font-family: var(--font-display);
    }}

    /* Dynamic Visual Background Layer with CSS fluid gradient and grain overlay */
    .fluid-bg {{
      position: absolute; inset: 0;
      background: radial-gradient(circle at 10% 20%, #112233 0%, transparent 60%),
                  radial-gradient(circle at 90% 80%, #221133 0%, transparent 60%);
      filter: blur(100px); opacity: 0.75; z-index: 0;
    }}

    /* Three.js canvas in the background */
    #three-bg-canvas {{
      position: absolute; inset: 0;
      width: 100%; height: 100%;
      z-index: 1;
      pointer-events: none;
    }}

    .b-roll-bg-video {{
      position: absolute; inset: 0;
      width: 100%; height: 100%;
      object-fit: cover;
      opacity: 0.15;
      z-index: 2;
      pointer-events: none;
    }}

    .grid-overlay {{
      position: absolute; inset: 0; background-size: 60px 60px;
      background-image:
        linear-gradient(to right, rgba(255, 255, 255, 0.015) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(255, 255, 255, 0.015) 1px, transparent 1px);
      z-index: 3;
    }}

    .scene {{ position: absolute; top: 0; left: 0; width: 1920px; height: 1080px; overflow: hidden; z-index: 10; }}
    .scene-content {{
      width: 100%; height: 100%; padding: 80px 140px;
      display: flex; flex-direction: row; justify-content: space-between; align-items: center; position: relative; z-index: 20;
    }}

    .text-column {{
      display: flex; flex-direction: column; justify-content: center;
      max-width: 900px;
    }}

    .visual-column {{
      width: 640px; height: 640px;
      display: flex; align-items: center; justify-content: center;
      position: relative;
    }}

    .intro-title {{
      font-size: 110px; font-weight: 700; line-height: 1.05; letter-spacing: -2px;
      background: linear-gradient(135deg, #ffffff 0%, #306998 50%, #ffd43b 100%);
      -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }}

    .section-kicker {{
      font-family: var(--font-mono); font-size: 24px; color: var(--accent-secondary);
      text-transform: uppercase; letter-spacing: 4px; margin-bottom: 16px;
    }}

    .headline {{ font-size: 64px; font-weight: 700; line-height: 1.15; margin-bottom: 24px; }}
    .body-large {{ font-size: 28px; line-height: 1.5; color: var(--text-muted); max-width: 1200px; }}

    /* Kinetic Typography Styles */
    .word-word {{
      display: inline-block;
      opacity: 0.35;
      transform: scale(0.95);
      transition: all 0.15s ease-out;
      margin-right: 12px;
      font-size: 40px;
      font-weight: 700;
    }}
    .word-active {{
      opacity: 1;
      transform: scale(1.15);
      color: #ffffff;
      text-shadow: 0 0 20px var(--accent-glow);
    }}

    /* SVG METAPHORS */
    /* Variable Storage Box Metaphor */
    .variable-box {{
      width: 400px; height: 400px;
      border: 4px dashed var(--accent);
      border-radius: 24px;
      background: rgba(48, 105, 152, 0.1);
      display: flex; flex-direction: column; align-items: center; justify-content: center;
      position: relative;
      overflow: hidden;
    }}
    .variable-label {{
      position: absolute; top: 20px; font-family: var(--font-mono); font-size: 32px; color: var(--accent-secondary);
    }}
    .variable-value-container {{
      width: 200px; height: 200px; background: var(--surface); border-radius: 16px;
      border: 3px solid #ffffff; display: flex; align-items: center; justify-content: center;
      font-size: 72px; font-weight: 700; color: #ffffff;
    }}

    /* Data Type Badge layout */
    .badges-layout {{
      display: flex; flex-direction: column; gap: 24px;
    }}
    .datatype-badge {{
      background: rgba(255, 255, 255, 0.03); border: 2px solid rgba(255, 255, 255, 0.08);
      border-radius: 16px; padding: 24px 32px; display: flex; align-items: center; gap: 24px;
      font-size: 28px; width: 500px;
    }}
    .badge-icon {{
      width: 48px; height: 48px; display: flex; align-items: center; justify-content: center;
      background: var(--accent); color: #ffffff; font-weight: 700; border-radius: 50%;
    }}

    /* Fork in the Road Metaphor (Conditional) */
    .fork-road-svg {{
      width: 500px; height: 500px;
    }}

    /* Circular Loop Track Metaphor */
    .loop-track-container {{
      position: relative; width: 400px; height: 400px;
    }}
    .loop-track-circle {{
      width: 100%; height: 100%; border: 6px dashed #ffffff; border-radius: 50%;
      animation: rotate 20s linear infinite;
    }}
    .loop-car-dot {{
      position: absolute; width: 36px; height: 36px; background: var(--accent-secondary);
      border-radius: 50%; top: -18px; left: calc(50% - 18px);
    }}
    .loop-counter-number {{
      position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
      font-size: 110px; font-weight: 700; font-family: var(--font-mono); color: #ffffff;
    }}

    /* Function Factory Machine Metaphor */
    .factory-container {{
      width: 500px; height: 400px; position: relative;
    }}
    .factory-machine {{
      width: 320px; height: 200px; background: var(--accent); border-radius: 20px;
      position: absolute; top: 100px; left: 90px;
      border: 4px solid #ffffff; display: flex; align-items: center; justify-content: center;
      font-weight: 700; font-size: 32px;
    }}
    .factory-input {{
      position: absolute; width: 80px; height: 80px; background: #e06c75; border-radius: 12px;
      display: flex; align-items: center; justify-content: center; font-size: 18px; font-weight: 700;
      top: 160px; left: 0px;
    }}
    .factory-output {{
      position: absolute; width: 100px; height: 80px; background: #98c379; border-radius: 12px;
      display: flex; align-items: center; justify-content: center; font-size: 20px; font-weight: 700;
      top: 160px; right: 0px; color: #000;
    }}

    /* OOP blueprint metaphor */
    .blueprint-svg {{
      width: 500px; height: 500px;
    }}

    /* Quiz Timer and Options Layout */
    .quiz-container {{ display: flex; gap: 100px; align-items: center; margin-top: 40px; }}
    .quiz-options {{ display: flex; flex-direction: column; gap: 20px; width: 600px; }}
    .option-card {{
      background: var(--surface); border: 2px solid rgba(255, 255, 255, 0.05);
      padding: 24px 32px; border-radius: 16px; font-size: 28px; font-weight: 700;
      transition: all 0.4s cubic-bezier(0.16, 1, 0.3, 1);
    }}

    .timer-wrap {{ position: relative; width: 240px; height: 240px; }}
    .timer-svg {{ transform: rotate(-90deg); }}
    .timer-bg {{ fill: none; stroke: rgba(255, 255, 255, 0.05); stroke-width: 12; }}
    .timer-fill {{
      fill: none; stroke: var(--accent-secondary); stroke-width: 12; stroke-linecap: round;
      stroke-dasharray: 628; stroke-dashoffset: 0;
    }}

    .timer-number {{
      position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
      font-size: 64px; font-weight: 700; font-family: var(--font-mono);
    }}

    .grain {{
      position: absolute; inset: 0; pointer-events: none; z-index: 500; opacity: 0.06;
      background-image:
        radial-gradient(rgba(255, 255, 255, 0.08) 1px, transparent 1.2px),
        radial-gradient(rgba(0, 0, 0, 0.18) 1px, transparent 1.2px);
      background-size: 3px 3px, 5px 5px; mix-blend-mode: overlay;
    }}

    @keyframes rotate {{
      100% {{ transform: rotate(360deg); }}
    }}
  </style>
</head>
<body>

  <!-- Dynamic CSS fluid background + Three.js canvas + static grain -->
  <div class="fluid-bg"></div>
  <canvas id="three-bg-canvas"></canvas>
  <div class="grid-overlay"></div>
  <div class="grain"></div>

  <!-- Space / technology stock background video overlay -->
  <video class="b-roll-bg-video" autoplay loop muted playsinline>
    <source src="https://assets.mixkit.co/videos/preview/mixkit-futuristic-technology-background-animation-31518-large.mp4" type="video/mp4">
  </video>

  <div id="main" data-composition-id="main" data-width="1920" data-height="1080" data-start="0" data-duration="{total_duration:.2f}">

    <!-- 5-Second Premium Intro Scene -->
    <div class="scene clip" id="s0" data-start="0" data-duration="5" data-track-index="0">
      <div class="scene-content" style="flex-direction: column; align-items: center; text-align: center; justify-content: center; width: 100%;">
        <div id="intro-kicker" class="section-kicker">Masterclass</div>
        <h1 id="intro-title" class="intro-title">Python<br>in 30 Minutes</h1>
        <p id="intro-sub" class="body-large" style="margin-top: 24px; font-size: 24px; letter-spacing: 2px; text-transform: uppercase; color: var(--accent-secondary);">The Ultimate Beginner's Crash Course</p>
      </div>
    </div>
"""

    # Generate Scenes inside index.html
    for scene in SCENES:
        scene_id = scene["id"]
        start_t = scene_offsets[scene_id]
        dur = scene_durations[scene_id]
        section = scene["section"]
        title = scene["title"]
        v_type = scene["visuals"].get("type")

        html += f"""
    <!-- SCENE {scene_id} ({section} - {title}) -->
    <div class="scene clip" id="{scene_id}" data-start="{start_t:.2f}" data-duration="{dur:.2f}" data-track-index="0" style="visibility:hidden;">
      <div class="scene-content">

        <!-- Text Column with Word-Level Audio Synchronized Subtitles -->
        <div class="text-column">
          <div class="section-kicker" id="kicker-{scene_id}">{section}</div>
          <h2 class="headline" id="title-{scene_id}">{title}</h2>

          <div id="subtitles-{scene_id}" style="margin-top: 20px; max-width: 800px; display: flex; flex-wrap: wrap; line-height: 1.6;">
"""
        # Convert plain voiceover into distinct spans for kinetic typography word alignment
        words_list = scene_word_timings[scene_id]
        for idx, w_obj in enumerate(words_list):
            clean_word = w_obj["word"].strip(".,'\"?!()[]{}").replace('"', '&quot;')
            html += f'            <span class="word-word word-{scene_id}" id="w-{scene_id}-{idx}" data-start="{w_obj["start"]:.3f}" data-end="{w_obj["end"]:.3f}">{w_obj["word"]}</span>\n'

        html += f"""          </div>
        </div>

        <!-- Visual Column showcasing Advanced Visual Metaphors -->
        <div class="visual-column">
"""

        # Metaphor elements matching each concept
        if v_type == "metaphor_variable":
            box_label = scene["visuals"]["box_label"]
            box_value = scene["visuals"]["box_value"]
            html += f"""
          <div class="variable-box" id="metaphor-{scene_id}">
            <div class="variable-label">&lt;{box_label}&gt;</div>
            <div class="variable-value-container" id="variable-val-{scene_id}">{box_value}</div>
          </div>
"""
        elif v_type == "sentence_highlight":
            sentence = scene["visuals"]["sentence"]
            highlights = scene["visuals"]["highlights"]
            # Construct colorful sentence words
            words = sentence.split()
            formatted_sentence = ""
            for word_idx, w in enumerate(words):
                clean_w = w.strip(".,'\"?!")
                matching_hl = next((h for h in highlights if h["word"].lower() in clean_w.lower()), None)
                if matching_hl:
                    formatted_sentence += f'<span class="word-pill" id="pill-{scene_id}-{word_idx}" style="color: #ffffff; background: rgba(255,255,255,0.05);">{w}</span> '
                else:
                    formatted_sentence += f'<span class="word-plain" id="word-{scene_id}-{word_idx}">{w}</span> '

            html += f"""
          <div class="badges-layout" style="width: 100%;">
            <div class="sentence-container" id="sentence-container-{scene_id}" style="font-size: 32px; line-height: 1.6; margin-bottom: 30px;">{formatted_sentence}</div>
            <div class="bullets-container" style="display: flex; flex-direction: column; gap: 16px;">
"""
            for hl_idx, hl in enumerate(highlights):
                html += f"""              <div class="datatype-badge" id="bullet-{scene_id}-{hl_idx}" style="width: 100%; padding: 16px 24px;">
                <div class="badge-icon" style="background: {hl['color']}; min-width: 36px; height: 36px; font-size: 16px;">{hl['word'][0].upper()}</div>
                <span style="font-size: 20px;"><strong>{hl['word']}</strong> &mdash; {hl['label']}</span>
              </div>\n"""
            html += f"""            </div>
          </div>\n"""

        elif v_type == "interactive_quiz":
            sentence = scene["visuals"]["sentence"]
            options = scene["visuals"]["options"]
            html += f"""
          <div style="display: flex; flex-direction: column; align-items: center; gap: 30px; width: 100%;">
            <div class="quiz-container" style="flex-direction: column; gap: 30px; margin-top: 0;">
              <div class="quiz-options" style="width: 500px;">
"""
            for opt_idx, opt in enumerate(options):
                html += f"""                <div class="option-card" id="opt-{scene_id}-{opt_idx}">{opt}</div>\n"""
            html += f"""
              </div>
              <div class="timer-wrap" id="timer-wrap-{scene_id}" style="width: 160px; height: 160px;">
                <svg class="timer-svg" width="160" height="160" viewBox="0 0 240 240">
                  <circle class="timer-bg" cx="120" cy="120" r="100" />
                  <circle class="timer-fill" id="timer-fill-{scene_id}" cx="120" cy="120" r="100" />
                </svg>
                <div class="timer-number" id="timer-num-{scene_id}" style="font-size: 48px;">5</div>
              </div>
            </div>
          </div>
"""
        elif v_type == "content_deep":
            categories = scene["visuals"]["categories"]
            html += f"""          <div class="badges-layout" id="metaphor-{scene_id}">\n"""
            for cat_idx, cat in enumerate(categories):
                html += f"""            <div class="datatype-badge" id="badge-{scene_id}-{cat_idx}">
              <div class="badge-icon">{cat_idx + 1}</div>
              <div>{cat}</div>
            </div>\n"""
            html += f"""          </div>\n"""

        elif v_type == "metaphor_list":
            items = scene["visuals"]["list_items"]
            html += f"""
          <div class="variable-box" id="metaphor-{scene_id}" style="width: 500px; height: 300px; flex-direction: row; gap: 20px;">
            <div style="position: absolute; top: 15px; font-family: var(--font-mono); font-size: 24px; color: var(--accent-secondary);">List: [fruits]</div>
"""
            for item_idx, item in enumerate(items):
                html += f"""            <div class="variable-value-container" id="list-item-{scene_id}-{item_idx}" style="width: 110px; height: 110px; font-size: 20px; border-color: var(--accent-secondary);">
              <div>
                <div style="font-size: 14px; color: var(--text-muted); text-align: center;">[{item_idx}]</div>
                <div style="font-weight: 700;">{item}</div>
              </div>
            </div>\n"""
            html += f"""          </div>\n"""

        elif v_type == "metaphor_dict":
            pairs = scene["visuals"]["dict_pairs"]
            html += f"""
          <div class="variable-box" id="metaphor-{scene_id}" style="width: 520px; height: 420px; justify-content: flex-start; padding-top: 80px; gap: 16px;">
            <div style="position: absolute; top: 20px; font-family: var(--font-mono); font-size: 24px; color: var(--accent-secondary);">Dictionary: {{user}}</div>
"""
            for pair_idx, p_obj in enumerate(pairs):
                html += f"""            <div class="datatype-badge" id="dict-pair-{scene_id}-{pair_idx}" style="width: 440px; padding: 12px 24px; border: 2px solid var(--accent); justify-content: space-between;">
              <span style="font-family: var(--font-mono); color: var(--accent-secondary); font-size: 24px;">"{p_obj['key']}"</span>
              <span style="font-size: 24px;">&rarr;</span>
              <span style="font-weight: 700; font-size: 24px;">"{p_obj['val']}"</span>
            </div>\n"""
            html += f"""          </div>\n"""

        elif v_type == "metaphor_conditional":
            expr = scene["visuals"]["condition_expr"]
            p_true = scene["visuals"]["path_true"]
            p_false = scene["visuals"]["path_false"]
            html += f"""
          <!-- SVG Flow Chart Tree for Conditional fork road -->
          <svg class="fork-road-svg" id="metaphor-{scene_id}" viewBox="0 0 500 500">
            <g stroke="#ffffff" stroke-width="4" fill="none">
              <!-- Main road -->
              <path id="road-main" d="M 250 50 L 250 200" stroke-dasharray="10 5" />
              <!-- Left fork -->
              <path id="road-left" d="M 250 200 C 200 250, 100 280, 100 380" />
              <!-- Right fork -->
              <path id="road-right" d="M 250 200 C 300 250, 400 280, 400 380" />
            </g>

            <!-- Decision Diamond Box -->
            <g transform="translate(180, 150)">
              <polygon points="70,0 140,50 70,100 0,50" fill="var(--surface)" stroke="var(--accent-secondary)" stroke-width="3" />
              <text x="70" y="58" font-family="var(--font-mono)" font-size="16" fill="#ffffff" text-anchor="middle">{expr}</text>
            </g>

            <!-- True Label (Left Fork) -->
            <g id="fork-true-group" transform="translate(30, 390)">
              <rect width="140" height="60" rx="10" fill="var(--surface)" stroke="#98c379" stroke-width="3" />
              <text x="70" y="36" font-size="18" fill="#ffffff" text-anchor="middle" font-weight="700">TRUE: {p_true}</text>
            </g>

            <!-- False Label (Right Fork) -->
            <g id="fork-false-group" transform="translate(330, 390)">
              <rect width="140" height="60" rx="10" fill="var(--surface)" stroke="#e06c75" stroke-width="3" />
              <text x="70" y="36" font-size="18" fill="#ffffff" text-anchor="middle" font-weight="700">FALSE: {p_false}</text>
            </g>
          </svg>
"""

        elif v_type == "metaphor_loop_for":
            loop_var = scene["visuals"]["loop_var"]
            html += f"""
          <div class="loop-track-container" id="metaphor-{scene_id}">
            <div class="loop-track-circle"></div>
            <div class="loop-car-dot" id="loop-car-{scene_id}"></div>
            <div class="loop-counter-number" id="loop-counter-{scene_id}">0</div>
            <div style="position: absolute; bottom: -40px; width: 100%; text-align: center; font-family: var(--font-mono); font-size: 24px; color: var(--accent-secondary);">for {loop_var} in fruits</div>
          </div>
"""

        elif v_type == "metaphor_loop_while":
            cond = scene["visuals"]["condition"]
            act = scene["visuals"]["action"]
            html += f"""
          <div class="loop-track-container" id="metaphor-{scene_id}">
            <div class="loop-track-circle" style="border-color: #e06c75; border-style: solid;"></div>
            <div class="loop-car-dot" id="loop-car-{scene_id}" style="background: #e06c75;"></div>
            <div class="loop-counter-number" id="loop-text-{scene_id}" style="font-size: 32px; font-weight: 700; text-align: center; padding: 20px;">{act}<br><span style="font-size: 18px; color: var(--text-muted); font-family: var(--font-mono);">while {cond}</span></div>
          </div>
"""

        elif v_type == "metaphor_function":
            name = scene["visuals"]["func_name"]
            inputs = scene["visuals"]["inputs"]
            output = scene["visuals"]["output"]
            html += f"""
          <div class="factory-container" id="metaphor-{scene_id}">
            <div class="factory-input" id="func-input-{scene_id}">{"+".join(inputs)}</div>
            <div class="factory-machine">def {name}()</div>
            <div class="factory-output" id="func-output-{scene_id}" style="opacity: 0;">{output}</div>
          </div>
"""

        elif v_type == "metaphor_oop":
            blueprint_class = scene["visuals"]["class_name"]
            attribs = scene["visuals"]["attributes"]
            methods = scene["visuals"]["methods"]
            html += f"""
          <svg class="blueprint-svg" id="metaphor-{scene_id}" viewBox="0 0 500 500">
            <!-- Blueprint / grid background to show design draft -->
            <rect width="500" height="500" fill="rgba(48,105,152,0.15)" stroke="var(--accent)" stroke-width="4" stroke-dasharray="8 4" />
            <line x1="250" y1="0" x2="250" y2="500" stroke="rgba(255,255,255,0.1)" stroke-width="2" />
            <line x1="0" y1="250" x2="500" y2="250" stroke="rgba(255,255,255,0.1)" stroke-width="2" />

            <g transform="translate(50, 50)" stroke="#ffffff" stroke-width="3" fill="none">
              <!-- Class box -->
              <rect width="400" height="400" rx="16" fill="var(--surface)" />
              <line x1="0" y1="80" x2="400" y2="80" />
              <line x1="0" y1="240" x2="400" y2="240" />

              <!-- Blueprint Labels -->
              <text x="200" y="50" font-size="28" font-family="var(--font-mono)" fill="var(--accent-secondary)" text-anchor="middle" stroke="none">class {blueprint_class}:</text>

              <!-- Attributes (Data) Section -->
              <text x="40" y="120" font-size="18" fill="var(--text-muted)" stroke="none">ATTRIBUTES (Data / States):</text>
"""
            for attrib_idx, attr in enumerate(attribs):
                html += f"""              <text x="60" y="{160 + attrib_idx * 40}" font-size="22" font-family="var(--font-mono)" fill="#ffffff" stroke="none">self.{attr}</text>\n"""

            html += f"""
              <!-- Methods (Actions) Section -->
              <text x="40" y="280" font-size="18" fill="var(--text-muted)" stroke="none">METHODS (Behaviors / Actions):</text>
"""
            for method_idx, meth in enumerate(methods):
                html += f"""              <text x="60" y="{320 + method_idx * 40}" font-size="22" font-family="var(--font-mono)" fill="#ffffff" stroke="none">def {meth}</text>\n"""

            html += """            </g>
          </svg>
"""

        else:
            # Welcome/Outro Title Scene backup highlights list
            bullets = scene["visuals"].get("highlights", [])
            html += f"""          <div class="badges-layout" id="metaphor-{scene_id}">\n"""
            for bullet_idx, bullet in enumerate(bullets):
                html += f"""            <div class="datatype-badge" id="badge-{scene_id}-{bullet_idx}">
              <div class="badge-icon">&bull;</div>
              <div>{bullet}</div>
            </div>\n"""
            html += f"""          </div>\n"""

        html += f"""
        </div>

      </div>
    </div>
"""

    # Add background music references and TTS elements dynamically matching the tracks
    html += "\n    <!-- Synchronized Audio Tracks -->\n"
    html += f"""    <audio id="bg-music" data-start="0" data-duration="{total_duration:.2f}" data-track-index="1" data-volume="0.08" src="{BGM_PATH}"></audio>\n"""
    for scene in SCENES:
        scene_id = scene["id"]
        start_t = scene_offsets[scene_id]
        dur = scene_durations[scene_id]
        html += f"""    <audio id="audio-{scene_id}" data-start="{start_t:.2f}" data-duration="{dur:.2f}" data-track-index="2" src="{AUDIO_DIR}/{scene_id}.mp3"></audio>\n"""

    html += f"""
  </div>

  <script>
    window.__timelines = window.__timelines || {{}};
    var tl = gsap.timeline({{ paused: true }});

    // --- Dynamic Background WebGL rotating geometry ---
    var scene3D, camera3D, renderer3D, shape3D;
    function initThreeJS() {{
      var canvas = document.getElementById('three-bg-canvas');
      scene3D = new THREE.Scene();
      camera3D = new THREE.PerspectiveCamera(60, 1920/1080, 0.1, 1000);
      camera3D.position.z = 8;

      renderer3D = new THREE.WebGLRenderer({{ canvas: canvas, alpha: true, antialias: true }});
      renderer3D.setSize(1920, 1080);

      // Create abstract wireframe shape (Rotating Torus Knot)
      var geometry = new THREE.TorusKnotGeometry(2.5, 0.7, 120, 16);
      var material = new THREE.MeshBasicMaterial({{
        color: 0x306998,
        wireframe: true,
        transparent: true,
        opacity: 0.3
      }});
      shape3D = new THREE.Mesh(geometry, material);
      scene3D.add(shape3D);

      // Add subtle rotating helper starfield particles in background
      var starsGeom = new THREE.BufferGeometry();
      var starsCount = 300;
      var starPositions = new Float32Array(starsCount * 3);
      for (var i = 0; i < starsCount * 3; i++) {{
        starPositions[i] = (Math.random() - 0.5) * 20;
      }}
      starsGeom.setAttribute('position', new THREE.BufferAttribute(starPositions, 3));
      var starsMat = new THREE.PointsMaterial({{ color: 0xffd43b, size: 0.05, transparent: true, opacity: 0.6 }});
      var starField = new THREE.Points(starsGeom, starsMat);
      scene3D.add(starField);
    }}

    var params = new URLSearchParams(window.location.search);
    if (!params.has('no_three')) {{
      try {{
        initThreeJS();
      }} catch(e) {{
        console.log("ThreeJS initialization deferred or bypassed: ", e);
      }}
    }} else {{
      console.log("ThreeJS WebGL disabled via query parameter.");
    }}

    // Animation loop sync-hooked to GSAP timeline playhead
    function renderThreeFrame(progressSec) {{
      if (shape3D) {{
        shape3D.rotation.x = progressSec * 0.12;
        shape3D.rotation.y = progressSec * 0.18;
        // Pulse color intensity with timelines
        var colorPulse = Math.sin(progressSec * 0.5) * 0.5 + 0.5;
        shape3D.material.color.setHex(colorPulse > 0.5 ? 0x306998 : 0xffd43b);
        renderer3D.render(scene3D, camera3D);
      }}
    }}

    // Register GSAP listener update hook
    tl.eventCallback("onUpdate", function() {{
      renderThreeFrame(tl.time());
    }});

    // 1. Scene Visibility Toggles (autoAlpha)
    tl.set("#s0", {{ autoAlpha: 0 }}, 5.0);
"""

    for idx, scene in enumerate(SCENES):
        scene_id = scene["id"]
        start_t = scene_offsets[scene_id]
        dur = scene_durations[scene_id]
        end_t = start_t + dur

        # Toggle scene visibility
        html += f"    tl.set('#{scene_id}', {{ autoAlpha: 1 }}, {start_t:.2f});\n"
        if idx < len(SCENES) - 1:
            html += f"    tl.set('#{scene_id}', {{ autoAlpha: 0 }}, {end_t:.2f});\n"

    # 2. Intro Scene Animations
    html += """
    tl.from("#intro-kicker", { y: -20, opacity: 0, duration: 0.8, ease: "power3.out" }, 0.2);
    tl.from("#intro-title", { scale: 0.9, opacity: 0, duration: 1.2, ease: "expo.out" }, 0.4);
    tl.from("#intro-sub", { y: 20, opacity: 0, duration: 0.8, ease: "power2.out" }, 0.8);
"""

    # 3. Dynamic Scene Content and Metaphor Animations
    for scene in SCENES:
        scene_id = scene["id"]
        start_t = scene_offsets[scene_id]
        dur = scene_durations[scene_id]
        v_type = scene["visuals"].get("type")

        # Smooth entrance for headers
        html += f"""
    // SCENE {scene_id} Entrance
    tl.from("#kicker-{scene_id}", {{ y: -15, opacity: 0, duration: 0.5, ease: "power2.out" }}, {start_t + 0.1:.2f});
    tl.from("#title-{scene_id}", {{ y: 25, opacity: 0, duration: 0.7, ease: "power3.out" }}, {start_t + 0.2:.2f});
"""

        # Word-Level kinetic typography active highlighting
        words_list = scene_word_timings[scene_id]
        for idx, w_obj in enumerate(words_list):
            w_start = start_t + w_obj["start"]
            w_end = start_t + w_obj["end"]
            # Brighten and enlarge active spoken word exactly on boundaries
            html += f"    tl.to('#w-{scene_id}-{idx}', {{ opacity: 1, scale: 1.15, color: '#ffffff', textShadow: '0 0 20px rgba(48,105,152,0.4)', duration: 0.1 }}, {w_start:.3f});\n"
            html += f"    tl.to('#w-{scene_id}-{idx}', {{ opacity: 0.35, scale: 0.95, color: '#a1a1aa', textShadow: 'none', duration: 0.1 }}, {w_end:.3f});\n"

        # Concept-driven visual metaphor animations
        if v_type == "metaphor_variable":
            html += f"""    tl.from("#metaphor-{scene_id}", {{ scale: 0.7, opacity: 0, duration: 0.8, ease: "back.out(1.2)" }}, {start_t + 0.5:.2f});\n"""
            html += f"""    tl.from("#variable-val-{scene_id}", {{ y: -100, opacity: 0, rotation: -15, duration: 0.6, ease: "bounce.out" }}, {start_t + 1.5:.2f});\n"""

        elif v_type == "content_deep":
            categories = scene["visuals"]["categories"]
            for cat_idx, cat in enumerate(categories):
                bullet_start = start_t + 1.0 + cat_idx * 1.2
                html += f"""    tl.from("#badge-{scene_id}-{cat_idx}", {{ x: -50, opacity: 0, duration: 0.5, ease: "power2.out" }}, {bullet_start:.2f});\n"""

        elif v_type == "metaphor_list":
            items = scene["visuals"]["list_items"]
            html += f"""    tl.from("#metaphor-{scene_id}", {{ scale: 0.8, opacity: 0, duration: 0.6 }}, {start_t + 0.5:.2f});\n"""
            for idx, item in enumerate(items):
                html += f"""    tl.from("#list-item-{scene_id}-{idx}", {{ scale: 0, opacity: 0, rotation: 45, duration: 0.5, ease: "back.out(1.7)" }}, {start_t + 1.2 + idx * 0.4:.2f});\n"""

        elif v_type == "metaphor_dict":
            pairs = scene["visuals"]["dict_pairs"]
            html += f"""    tl.from("#metaphor-{scene_id}", {{ scale: 0.8, opacity: 0, duration: 0.6 }}, {start_t + 0.5:.2f});\n"""
            for idx, p_obj in enumerate(pairs):
                html += f"""    tl.from("#dict-pair-{scene_id}-{idx}", {{ x: 50, opacity: 0, duration: 0.5, ease: "power2.out" }}, {start_t + 1.2 + idx * 0.5:.2f});\n"""

        elif v_type == "metaphor_conditional":
            # Fork road group reveal and path animations
            html += f"""    tl.from("#metaphor-{scene_id}", {{ opacity: 0, scale: 0.8, duration: 0.8 }}, {start_t + 0.5:.2f});\n"""
            html += f"""    tl.from("#fork-true-group", {{ scale: 0, opacity: 0, duration: 0.5, ease: "back.out(1.4)" }}, {start_t + 2.5:.2f});\n"""
            html += f"""    tl.from("#fork-false-group", {{ scale: 0, opacity: 0, duration: 0.5, ease: "back.out(1.4)" }}, {start_t + 3.5:.2f});\n"""

        elif v_type == "metaphor_loop_for":
            html += f"""    tl.from("#metaphor-{scene_id}", {{ opacity: 0, scale: 0.8, duration: 0.6 }}, {start_t + 0.5:.2f});\n"""
            # Animate loop counter numbering and runner dot rotating
            for loop_run in range(1, 4):
                run_start = start_t + 1.5 + (loop_run - 1) * 2.5
                html += f"""    tl.to("#loop-car-{scene_id}", {{ rotation: {loop_run * 360}, duration: 2, ease: "power1.inOut" }}, {run_start:.2f});\n"""
                html += f"""    tl.set("#loop-counter-{scene_id}", {{ textContent: "{loop_run}" }}, {run_start + 2.0:.2f});\n"""

        elif v_type == "metaphor_loop_while":
            html += f"""    tl.from("#metaphor-{scene_id}", {{ opacity: 0, scale: 0.8, duration: 0.6 }}, {start_t + 0.5:.2f});\n"""
            # Bouncing bumper animation
            html += f"""    tl.to("#loop-car-{scene_id}", {{ x: 100, y: 100, duration: 1.5, repeat: 3, yoyo: true, ease: "power1.inOut" }}, {start_t + 1.5:.2f});\n"""

        elif v_type == "metaphor_function":
            html += f"""    tl.from("#metaphor-{scene_id}", {{ scale: 0.8, opacity: 0, duration: 0.6 }}, {start_t + 0.5:.2f});\n"""
            # Input sliding into machine
            html += f"""    tl.to("#func-input-{scene_id}", {{ x: 150, duration: 1.2, ease: "power1.in" }}, {start_t + 1.5:.2f});\n"""
            html += f"""    tl.to("#func-input-{scene_id}", {{ opacity: 0, duration: 0.1 }}, {start_t + 2.7:.2f});\n"""
            # Machine pulsing/vibrating
            html += f"""    tl.to(".factory-machine", {{ scale: 1.08, duration: 0.1, repeat: 5, yoyo: true }}, {start_t + 2.7:.2f});\n"""
            # Output popping out of machine
            html += f"""    tl.to("#func-output-{scene_id}", {{ opacity: 1, x: 50, duration: 1.0, ease: "back.out" }}, {start_t + 3.3:.2f});\n"""

        elif v_type == "metaphor_oop":
            html += f"""    tl.from("#metaphor-{scene_id}", {{ scale: 0.7, opacity: 0, duration: 0.8, ease: "power2.out" }}, {start_t + 0.5:.2f});\n"""

        elif v_type == "sentence_highlight":
            highlights = scene["visuals"]["highlights"]
            for hl_idx, hl in enumerate(highlights):
                bullet_start = start_t + 1.0 + hl_idx * 1.5
                html += f"""    tl.from("#bullet-{scene_id}-{hl_idx}", {{ x: -30, opacity: 0, duration: 0.5 }}, {bullet_start:.2f});\n"""

                # Dynamic real-time sentence color highlights (Pills expanding and color change)
                word_idx = -1
                for w_idx, w in enumerate(scene["visuals"]["sentence"].split()):
                    if hl["word"].lower() in w.lower().strip(".,'\"?!"):
                        word_idx = w_idx
                        break
                if word_idx >= 0:
                    html += f"""    tl.to("#pill-{scene_id}-{word_idx}", {{ color: "{hl['color']}", backgroundColor: "rgba(48, 105, 152, 0.18)", scale: 1.08, duration: 0.4 }}, {bullet_start:.2f});\n"""

        elif v_type == "interactive_quiz":
            # Quiz Entrance
            html += f"""    tl.from("#opt-{scene_id}-0", {{ x: -30, opacity: 0, duration: 0.5 }}, {start_t + 0.5:.2f});
    tl.from("#opt-{scene_id}-1", {{ x: -30, opacity: 0, duration: 0.5 }}, {start_t + 0.65:.2f});
    tl.from("#opt-{scene_id}-2", {{ x: -30, opacity: 0, duration: 0.5 }}, {start_t + 0.8:.2f});
"""
            # Interactive 5-second circular countdown timer
            countdown_dur = scene["visuals"]["timer"]
            timer_start = start_t + dur - countdown_dur - 1.0 # starts 1s before end
            html += f"""
    tl.from("#timer-wrap-{scene_id}", {{ scale: 0.8, opacity: 0, duration: 0.6, ease: "back.out(1.5)" }}, {timer_start:.2f});
    tl.to("#timer-fill-{scene_id}", {{ strokeDashoffset: 628, duration: {countdown_dur}, ease: "none" }}, {timer_start + 0.5:.2f});
"""
            # Animate the counting numbers
            for sec in range(countdown_dur, -1, -1):
                sec_offset = countdown_dur - sec
                html += f"""    tl.set("#timer-num-{scene_id}", {{ textContent: "{sec}" }}, {timer_start + 0.5 + sec_offset:.2f});\n"""

        else:
            bullets = scene["visuals"].get("highlights", [])
            for bullet_idx, bullet in enumerate(bullets):
                bullet_start = start_t + 1.5 + bullet_idx * 1.2
                html += f"""    tl.from("#badge-{scene_id}-{bullet_idx}", {{ x: -20, opacity: 0, duration: 0.5 }}, {bullet_start:.2f});\n"""

    # Add shader transitions at boundaries of each major Section to make it cinema-worthy
    transition_scenes = ["s0", "s3", "s6", "s10", "s11", "s14", "s15"]
    transitions_js = []

    # Initialize the WebGL transition manager
    for idx, s_anchor in enumerate(transition_scenes[:-1]):
        next_anchor = transition_scenes[idx + 1]
        boundary = scene_offsets[next_anchor]
        shader_name = "cinematic-zoom" if idx % 2 == 0 else "cross-warp-morph"
        transitions_js.append(f"{{ time: {boundary - 0.25:.2f}, shader: '{shader_name}', duration: 0.5 }}")

    transitions_str = ",\n        ".join(transitions_js)

    html += f"""
    // 4. WebGL High-Production Transitions
    window.HyperShader.init({{
      bgColor: "#030303",
      scenes: {json.dumps(transition_scenes)},
      timeline: tl,
      transitions: [
        {transitions_str}
      ]
    }});

    window.__timelines["main"] = tl;
  </script>
</body>
</html>
"""

    with open("index.html", "w") as f:
        f.write(html)
    print("Successfully built premium synchronized index.html!")


async def main():
    print("=========================================")
    print("Python Crash Course Video Orchestration Pipeline")
    print("=========================================")

    # Download royalty free background music track
    download_bgm()

    scene_durations = {}
    scene_word_timings = {}
    clips_to_concat = []

    # 1. Generate Voiceover Audios and Word-Level Timings for all 16 scenes
    print("\n--- Phase 1: Generating TTS Voiceovers & Extracting Word Boundaries ---")
    for scene in SCENES:
        audio_path, word_boundaries = await generate_tts_for_scene(scene["id"], scene["voiceover"])
        duration = get_audio_duration(audio_path)
        if scene["visuals"].get("type") == "interactive_quiz":
            # Quizzes need to accommodate the quiz counting duration safely
            duration = max(duration, 9.0)
        scene_durations[scene["id"]] = duration
        scene_word_timings[scene["id"]] = word_boundaries
        print(f"Scene {scene['id']} duration: {duration:.2f}s")

    # Write timed metadata to files for synchronization
    with open("assets/durations.json", "w") as f:
        json.dump(scene_durations, f, indent=2)
    print("Scene durations metadata saved.")

    # 2. Compile full index.html for HyperFrames
    build_hyperframes_html(scene_durations, scene_word_timings)

    # 3. Render individual scenes locally if backup local rendering is run
    print("\n--- Phase 3: Compiling Individual Scene Clips (PIL Frame Synthesis Backup) ---")
    # To satisfy user guidelines, we prepare but do not block long-running CPU renders inside sandbox
    # We will try rendering a short preview frame or skip CPU heavy local MP4 generation unless explicitly run.
    # In the sandbox environment, we only render s1 to avoid heavy computation.
    short_scenes_to_render = [SCENES[0]]
    for scene in short_scenes_to_render:
        scene_mp4 = f"assets/{scene['id']}.mp4"
        success = render_scene_to_mp4(scene, scene_durations[scene["id"]], scene_mp4)
        if success:
            clips_to_concat.append(scene_mp4)

    # 4. Concatenate and apply DYNAMIC MUSIC DUCKING via FFmpeg sidechaincompress
    if len(clips_to_concat) > 0:
        print("\n--- Phase 4: Concatenating and Dynamic Music Ducking ---")
        # Build the sidechain compressor command
        # This compress filter dynamically ducks BGM (input 1) whenever the Narrator (input 0) is speaking
        # during narration and lifts BGM up during silences or quizzes!
        # [0:a] is the narration voice track; [1:a] is the BGM track
        # We split voice track so we can use it both as trigger for sidechain and to amix together at the end.
        concat_file = "assets/concat_list.txt"
        with open(concat_file, "w") as f:
            for clip in clips_to_concat:
                f.write(f"file '{os.path.basename(clip)}'\n")

        concat_mp4 = "assets/concatenated_raw.mp4"
        merge_cmd = [
            FFMPEG_CMD, "-y", "-f", "concat", "-safe", "0",
            "-i", concat_file, "-c", "copy", concat_mp4
        ]

        try:
            subprocess.run(merge_cmd, check=True, cwd="assets")
            print("Successfully merged video segment.")

            print("Applying dynamic audio ducking via sidechaincompress...")
            final_output = "python_crash_course_preview.mp4"

            # FFmpeg dynamic sidechain compression:
            # - [0:a] is voice track, split into [sc] and [mix]
            # - [1:a] is the BGM track
            # - sidechaincompress is applied to BGM with [sc] as sidechain key input
            # - We mix the ducked BGM [bgm_ducked] and voice [mix] back together using amix
            mix_cmd = [
                FFMPEG_CMD, "-y",
                "-i", concat_mp4,
                "-stream_loop", "-1", "-i", BGM_PATH,
                "-filter_complex", "[0:a]asplit=2[sc][mix];[1:a][sc]sidechaincompress=threshold=0.015:ratio=6:attack=50:release=400[bgm_ducked];[bgm_ducked][mix]amix=inputs=2:duration=first[audio]",
                "-map", "0:v", "-map", "[audio]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                final_output
            ]
            subprocess.run(mix_cmd, check=True)
            print(f"SUCCESS: Dynamic music ducked video compiled completely: {final_output}")
        except Exception as e:
            print(f"Dynamic assembly skipped or failed: {e}")


if __name__ == "__main__":
    asyncio.run(main())
