# Video Generation Template Folder

This template folder allows you to easily pump out highly engaging, professional educational videos with automated voiceover and beautiful transitions using HyperFrames and Python.

## Structure

- `video_script.py`: Defines the video script content, sections, narrator voiceovers, and dynamic visual configurations (bullet points, sentence syntax highlighting, quizzes, etc.).
- `generate_video.py`: Handles downloading the background music track, calling TTS services, measuring audio duration, and compiling the final interactive WebGL-compatible HTML composition `index.html`.
- `preview.html`: Lets you preview the built HTML composition dynamically inside your browser using the `@hyperframes/player` runtime.

## How to create a new Video Idea

1. **Copy this folder** to a new directory named after your new video idea:
   ```bash
   cp -r template my_awesome_new_video
   ```
2. **Update the script** inside `my_awesome_new_video/video_script.py` with your new content, voiceover, and custom visual types.
3. **Commit and Push** your changes:
   ```bash
   git add my_awesome_new_video
   git commit -m "feat: add my awesome new video project"
   git push origin main
   ```
4. **The GitHub Actions workflow** will auto-detect the newly created or updated directory, compile the TTS, build the synchronized HTML/WebGL package, render the video, and save it in the `export/` directory of the repository or upload it as an artifact!
