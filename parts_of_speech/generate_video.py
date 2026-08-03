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
    """Generates a TTS narration file for a specific scene using edge-tts."""
    import edge_tts
    output_path = f"{AUDIO_DIR}/{scene_id}.mp3"
    if os.path.exists(output_path):
        print(f"TTS audio for {scene_id} already exists. Skipping generation.")
        return output_path

    print(f"Generating TTS for scene {scene_id}...")
    voice = "en-US-AriaNeural" if int(scene_id[1:]) % 2 == 0 else "en-US-GuyNeural"
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_path)
    print(f"TTS audio saved to {output_path}")
    return output_path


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
        scene_id = os.path.basename(file_path).split('.')[0]
        scene = next((s for s in SCENES if s["id"] == scene_id), None)
        if scene:
            words = len(scene["voiceover"].split())
            return max(5.0, (words / 2.5) + 1.5)
        return 5.0


def generate_fluid_gradient_bg(width, height, frame_idx, total_frames):
    """Generates an abstract, shifting fluid gradient background."""
    img = Image.new("RGBA", (width, height))
    draw = ImageDraw.Draw(img)

    t = (frame_idx / total_frames) * 2 * math.pi
    r1 = int(15 + 10 * math.sin(t))
    g1 = int(15 + 12 * math.cos(t))
    b1 = int(25 + 15 * math.sin(t + 1))

    r2 = int(45 + 20 * math.sin(t + 2))
    g2 = int(35 + 15 * math.cos(t + 3))
    b2 = int(85 + 25 * math.sin(t + 4))

    for y in range(height):
        factor = y / height
        r = int(r1 + (r2 - r1) * factor)
        g = int(g1 + (g2 - g1) * factor)
        b = int(b1 + (b2 - b1) * factor)
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))

    return img


def draw_circular_timer(draw, center, radius, progress, number, elapsed_time):
    """Draws a premium shrinking circular progress timer with a pulsing center number."""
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
    """Renders individual frames for a scene and compiles them into an MP4 clip with the voiceover."""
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


def build_hyperframes_html(scene_durations):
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
  <title>The 9 Parts of Speech Masterclass</title>
  <script src="https://cdn.jsdelivr.net/npm/gsap@3.12.2/dist/gsap.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/@hyperframes/core/dist/hyperframe.runtime.iife.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/@hyperframes/shader-transitions/dist/index.global.js"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;700&family=JetBrains+Mono&display=swap" rel="stylesheet">

  <style>
    :root {{
      --bg: #09090b;
      --surface: #18181b;
      --accent: #7c6cff;
      --accent-glow: rgba(124, 108, 255, 0.4);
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

    .fluid-bg {{
      position: absolute; inset: 0;
      background: radial-gradient(circle at 20% 30%, #1e1b4b 0%, transparent 50%),
                  radial-gradient(circle at 80% 70%, #172554 0%, transparent 50%);
      filter: blur(100px); opacity: 0.85; z-index: 0;
    }}

    .grid-overlay {{
      position: absolute; inset: 0; background-size: 60px 60px;
      background-image:
        linear-gradient(to right, rgba(255, 255, 255, 0.02) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(255, 255, 255, 0.02) 1px, transparent 1px);
      z-index: 1;
    }}

    .scene {{ position: absolute; top: 0; left: 0; width: 1920px; height: 1080px; overflow: hidden; z-index: 10; }}
    .scene-content {{
      width: 100%; height: 100%; padding: 100px 160px;
      display: flex; flex-direction: column; justify-content: center; position: relative; z-index: 20;
    }}

    .intro-title {{
      font-size: 110px; font-weight: 700; line-height: 1.05; letter-spacing: -2px;
      background: linear-gradient(135deg, #ffffff 0%, #a1a1aa 100%);
      -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }}

    .section-kicker {{
      font-family: var(--font-mono); font-size: 24px; color: var(--accent);
      text-transform: uppercase; letter-spacing: 4px; margin-bottom: 16px;
    }}

    .headline {{ font-size: 72px; font-weight: 700; line-height: 1.15; margin-bottom: 24px; }}
    .body-large {{ font-size: 32px; line-height: 1.5; color: var(--text-muted); max-width: 1200px; }}

    .sentence-container {{ margin-top: 40px; font-size: 44px; line-height: 1.6; font-weight: 700; }}
    .word-pill {{
      display: inline-block; position: relative; padding: 4px 16px; border-radius: 99px; margin: 0 4px;
      transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
    }}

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
      fill: none; stroke: var(--accent); stroke-width: 12; stroke-linecap: round;
      stroke-dasharray: 628; stroke-dashoffset: 0;
    }}

    .timer-number {{
      position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
      font-size: 64px; font-weight: 700; font-family: var(--font-mono);
    }}

    .bullets-container {{ display: flex; flex-direction: column; gap: 20px; margin-top: 40px; }}
    .bullet-row {{ display: flex; align-items: center; gap: 24px; font-size: 28px; }}
    .bullet-dot {{ width: 16px; height: 16px; border-radius: 50%; background: var(--accent); }}

    .grain {{
      position: absolute; inset: 0; pointer-events: none; z-index: 500; opacity: 0.08;
      background-image:
        radial-gradient(rgba(255, 255, 255, 0.08) 1px, transparent 1.2px),
        radial-gradient(rgba(0, 0, 0, 0.18) 1px, transparent 1.2px);
      background-size: 3px 3px, 5px 5px; mix-blend-mode: overlay;
    }}
  </style>
</head>
<body>

  <div class="fluid-bg"></div>
  <div class="grid-overlay"></div>
  <div class="grain"></div>

  <div id="main" data-composition-id="main" data-width="1920" data-height="1080" data-start="0" data-duration="{total_duration:.2f}">

    <!-- 5-Second Intro Scene -->
    <div class="scene clip" id="s0" data-start="0" data-duration="5" data-track-index="0">
      <div class="scene-content" style="align-items: center; text-align: center;">
        <div id="intro-kicker" class="section-kicker">Masterclass</div>
        <h1 id="intro-title" class="intro-title">The 9 Parts<br>of Speech</h1>
        <p id="intro-sub" class="body-large" style="margin-top: 24px; font-size: 24px; letter-spacing: 2px; text-transform: uppercase;">Master the Foundations of Language</p>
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
        <div class="section-kicker" id="kicker-{scene_id}">{section}</div>
        <h2 class="headline" id="title-{scene_id}">{title}</h2>
"""

        if v_type == "interactive_quiz":
            sentence = scene["visuals"]["sentence"]
            options = scene["visuals"]["options"]
            html += f"""
        <p class="body-large" id="quiz-question-{scene_id}">Look closely at the sentence. Identify all the target words!</p>
        <div class="sentence-container" id="sentence-{scene_id}">{sentence}</div>
        <div class="quiz-container">
          <div class="quiz-options">
"""
            for opt_idx, opt in enumerate(options):
                html += f"""            <div class="option-card" id="opt-{scene_id}-{opt_idx}">{opt}</div>\n"""
            html += f"""
          </div>
          <div class="timer-wrap" id="timer-wrap-{scene_id}">
            <svg class="timer-svg" width="240" height="240" viewBox="0 0 240 240">
              <circle class="timer-bg" cx="120" cy="120" r="100" />
              <circle class="timer-fill" id="timer-fill-{scene_id}" cx="120" cy="120" r="100" />
            </svg>
            <div class="timer-number" id="timer-num-{scene_id}">5</div>
          </div>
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
        <div class="sentence-container" id="sentence-container-{scene_id}">{formatted_sentence}</div>
        <div class="bullets-container">
"""
            for hl_idx, hl in enumerate(highlights):
                html += f"""          <div class="bullet-row" id="bullet-{scene_id}-{hl_idx}">
            <div class="bullet-dot" style="background: {hl['color']};"></div>
            <span><strong>{hl['word']}</strong> &mdash; {hl['label']}</span>
          </div>\n"""
            html += f"""        </div>\n"""

        elif v_type == "content_deep":
            categories = scene["visuals"]["categories"]
            html += f"""        <div class="bullets-container">\n"""
            for cat_idx, cat in enumerate(categories):
                html += f"""          <div class="bullet-row" id="bullet-{scene_id}-{cat_idx}">
            <div class="bullet-dot"></div>
            <span>{cat}</span>
          </div>\n"""
            html += f"""        </div>\n"""

        else:
            bullets = scene["visuals"].get("highlights", [])
            html += f"""        <div class="bullets-container">\n"""
            for bullet_idx, bullet in enumerate(bullets):
                html += f"""          <div class="bullet-row" id="bullet-{scene_id}-{bullet_idx}">
            <div class="bullet-dot"></div>
            <span>{bullet}</span>
          </div>\n"""
            html += f"""        </div>\n"""

        html += f"""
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

    # 3. Dynamic Scene Content Animations
    for scene in SCENES:
        scene_id = scene["id"]
        start_t = scene_offsets[scene_id]
        dur = scene_durations[scene_id]
        v_type = scene["visuals"].get("type")

        # Smooth cubic entrance for headers
        html += f"""
    // SCENE {scene_id} Entrance
    tl.from("#kicker-{scene_id}", {{ y: -15, opacity: 0, duration: 0.5, ease: "power2.out" }}, {start_t + 0.1:.2f});
    tl.from("#title-{scene_id}", {{ y: 25, opacity: 0, duration: 0.7, ease: "power3.out" }}, {start_t + 0.2:.2f});
"""

        if v_type == "interactive_quiz":
            # Quiz Entrance
            html += f"""    tl.from("#quiz-question-{scene_id}", {{ opacity: 0, y: 15, duration: 0.5 }}, {start_t + 0.4:.2f});
    tl.from("#sentence-{scene_id}", {{ scale: 0.98, opacity: 0, duration: 0.6 }}, {start_t + 0.5:.2f});
"""
            options = scene["visuals"]["options"]
            for opt_idx, opt in enumerate(options):
                html += f"""    tl.from("#opt-{scene_id}-{opt_idx}", {{ x: -30, opacity: 0, duration: 0.5 }}, {start_t + 0.6 + opt_idx * 0.15:.2f});\n"""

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

        elif v_type == "sentence_highlight":
            highlights = scene["visuals"]["highlights"]
            # Bullet/staggered labels
            for hl_idx, hl in enumerate(highlights):
                bullet_start = start_t + 1.0 + hl_idx * 1.5
                html += f"""    tl.from("#bullet-{scene_id}-{hl_idx}", {{ x: -20, opacity: 0, duration: 0.5 }}, {bullet_start:.2f});\n"""

                # Dynamic real-time sentence color highlights (Pills expanding and color change)
                word_idx = -1
                for w_idx, w in enumerate(scene["visuals"]["sentence"].split()):
                    if hl["word"].lower() in w.lower().strip(".,'\"?!"):
                        word_idx = w_idx
                        break
                if word_idx >= 0:
                    html += f"""    tl.to("#pill-{scene_id}-{word_idx}", {{ color: "{hl['color']}", backgroundColor: "rgba(124, 108, 255, 0.15)", scale: 1.05, duration: 0.4 }}, {bullet_start:.2f});\n"""

        elif v_type == "content_deep":
            categories = scene["visuals"]["categories"]
            for cat_idx, cat in enumerate(categories):
                bullet_start = start_t + 1.0 + cat_idx * 1.2
                html += f"""    tl.from("#bullet-{scene_id}-{cat_idx}", {{ x: -20, opacity: 0, duration: 0.5 }}, {bullet_start:.2f});\n"""

        else:
            bullets = scene["visuals"].get("highlights", [])
            for bullet_idx, bullet in enumerate(bullets):
                bullet_start = start_t + 1.5 + bullet_idx * 1.2
                html += f"""    tl.from("#bullet-{scene_id}-{bullet_idx}", {{ x: -20, opacity: 0, duration: 0.5 }}, {bullet_start:.2f});\n"""

    # Add shader transitions at boundaries of each Part of Speech to make it highly cinema-worthy
    # We will put smooth transitions at the transition between each chapter (intro to next part)
    # The boundaries correspond to after scene 1, scene 5, scene 9, scene 13, scene 17, etc.
    transition_scenes = ["s0", "s5", "s9", "s13", "s17", "s21", "s25", "s29", "s33"]
    transitions_js = []

    # We will initialize the WebGL transition manager
    for idx, s_anchor in enumerate(transition_scenes[:-1]):
        next_anchor = transition_scenes[idx + 1]
        boundary = scene_offsets[next_anchor]
        # Choose high-production shaders
        shader_name = "cinematic-zoom" if idx % 2 == 0 else "cross-warp-morph"
        transitions_js.append(f"{{ time: {boundary - 0.25:.2f}, shader: '{shader_name}', duration: 0.5 }}")

    transitions_str = ",\n        ".join(transitions_js)

    html += f"""
    // 4. WebGL High-Production Transitions
    window.HyperShader.init({{
      bgColor: "#09090b",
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
    print("Parts of Speech Video Orchestration Pipeline")
    print("=========================================")

    # Download royalty free background music track
    download_bgm()

    scene_durations = {}
    clips_to_concat = []

    # 1. Generate Voiceover Audios for all 37 scenes
    print("\n--- Phase 1: Generating TTS Voiceovers ---")
    for scene in SCENES:
        audio_path = await generate_tts_for_scene(scene["id"], scene["voiceover"])
        duration = get_audio_duration(audio_path)
        if scene["visuals"].get("type") == "interactive_quiz":
            duration = max(duration, 9.0)
        scene_durations[scene["id"]] = duration
        print(f"Scene {scene['id']} duration: {duration:.2f}s")

    # Write timed metadata to file for synchronization
    with open("assets/durations.json", "w") as f:
        json.dump(scene_durations, f, indent=2)
    print("Scene durations metadata saved to assets/durations.json.")

    # 2. Compile full index.html for HyperFrames
    build_hyperframes_html(scene_durations)

    # 3. Render individual scenes locally if backup local rendering is run
    print("\n--- Phase 3: Compiling Individual Scene Clips (PIL Frame Synthesis Backup) ---")
    # For local rendering of the backup, the user can run this script to compile clips
    # If the user wishes, we render the scene segments as individual MP4 files
    for scene in SCENES:
        scene_mp4 = f"assets/{scene['id']}.mp4"
        success = render_scene_to_mp4(scene, scene_durations[scene["id"]], scene_mp4)
        if success:
            clips_to_concat.append(scene_mp4)

    # 4. Concatenate all final clips with BGM ducking if clips were successfully generated
    if clips_to_concat:
        print("\n--- Phase 4: Concatenating and Mixing Audio Beds ---")
        concat_file = "assets/concat_list.txt"
        with open(concat_file, "w") as f:
            for clip in clips_to_concat:
                f.write(f"file '{os.path.basename(clip)}'\n")

        concat_mp4 = "assets/concatenated_raw.mp4"
        print("Merging individual video segments...")
        merge_cmd = [
            FFMPEG_CMD, "-y", "-f", "concat", "-safe", "0",
            "-i", concat_file, "-c", "copy", concat_mp4
        ]

        try:
            subprocess.run(merge_cmd, check=True, cwd="assets")
            print("Successfully merged video segments.")

            print("Mixing background music with voiceover narration...")
            final_output = "parts_of_speech_final.mp4"

            mix_cmd = [
                FFMPEG_CMD, "-y",
                "-i", concat_mp4,
                "-stream_loop", "-1", "-i", BGM_PATH,
                "-filter_complex", "[1:a]volume=0.08[bgm];[0:a][bgm]amix=inputs=2:duration=first[audio]",
                "-map", "0:v", "-map", "[audio]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                final_output
            ]
            subprocess.run(mix_cmd, check=True)
            print(f"\n=========================================")
            print(f"SUCCESS: Final video rendered completely!")
            print(f"Output saved as: {final_output}")
            print(f"=========================================")
        except Exception as e:
            print(f"Error during final assembly: {e}")


if __name__ == "__main__":
    asyncio.run(main())
