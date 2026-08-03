#!/usr/bin/env python3
import os
import sys
import argparse
import subprocess
import shutil

def get_changed_directories():
    """Detects directories changed in the latest git commits."""
    try:
        # Check files modified in the last commit
        result = subprocess.run(
            ["git", "diff", "--name-only", "HEAD~1", "HEAD"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        if result.returncode != 0:
            return []

        changed_files = result.stdout.splitlines()
        dirs = set()
        for f in changed_files:
            parts = f.split('/')
            if len(parts) > 1:
                # ignore hidden folders like .github, templates, and root level files
                if parts[0] not in [".github", "template", "export", "assets"] and not parts[0].startswith('.'):
                    dirs.add(parts[0])
        return list(dirs)
    except Exception:
        return []

def get_all_renderable_directories():
    """Lists all directories that contain a generate_video.py file (excluding template)."""
    renderable = []
    for d in os.listdir('.'):
        if os.path.isdir(d) and d not in ["template", "export", ".git", ".github", "assets"]:
            if os.path.exists(os.path.join(d, "generate_video.py")):
                renderable.append(d)
    return renderable

def detect_target_directory():
    """Determines the target directory to render based on priority:
    1. CLI Argument
    2. RENDER_DIR Environment Variable
    3. Interactive selection (if stdin is a TTY and user is running manually)
    4. Git diff detection (most recently modified folders)
    5. Most recently modified renderable directory
    6. Fallback: parts_of_speech
    """
    parser = argparse.ArgumentParser(description="Educational Video Pipeline Orchestrator")
    parser.add_argument("--dir", help="Directory of the video project to render")
    args, unknown = parser.parse_known_args()

    if args.dir:
        print(f"Target directory specified via CLI: {args.dir}")
        return args.dir

    env_dir = os.environ.get("RENDER_DIR")
    if env_dir:
        print(f"Target directory specified via Environment Variable: {env_dir}")
        return env_dir

    renderable_dirs = get_all_renderable_directories()

    # If stdin is a TTY (interactive terminal session), ask the user to select
    if sys.stdin.isatty():
        if renderable_dirs:
            print("\nAvailable directories to render:")
            for idx, d in enumerate(renderable_dirs, 1):
                print(f"  {idx}. {d}")
            try:
                choice = input(f"\nSelect a directory to render (1-{len(renderable_dirs)}) [default: {renderable_dirs[0]}]: ").strip()
                if not choice:
                    target = renderable_dirs[0]
                elif choice.isdigit() and 1 <= int(choice) <= len(renderable_dirs):
                    target = renderable_dirs[int(choice) - 1]
                elif choice in renderable_dirs:
                    target = choice
                else:
                    print(f"Invalid choice. Falling back to default: {renderable_dirs[0]}")
                    target = renderable_dirs[0]
                print(f"Selected target directory: {target}")
                return target
            except (KeyboardInterrupt, EOFError):
                print("\nExecution cancelled or input stream ended.")
                sys.exit(1)
        else:
            print("No renderable directories found.")

    # Try Git diff detection
    changed_dirs = get_changed_directories()
    # Filter to only renderable directories
    changed_renderable = [d for d in changed_dirs if d in renderable_dirs]
    if changed_renderable:
        target = changed_renderable[0]
        print(f"Target directory auto-detected via Git diff: {target}")
        return target

    if renderable_dirs:
        # Sort by last modified time of generate_video.py
        renderable_dirs.sort(key=lambda d: os.path.getmtime(os.path.join(d, "generate_video.py")), reverse=True)
        target = renderable_dirs[0]
        print(f"Target directory auto-detected via last modification time: {target}")
        return target

    return "parts_of_speech"

def main():
    target_dir = detect_target_directory()

    if not os.path.isdir(target_dir):
        print(f"Error: Target directory '{target_dir}' does not exist.")
        sys.exit(1)

    gen_script = os.path.join(target_dir, "generate_video.py")
    if not os.path.exists(gen_script):
        print(f"Error: No 'generate_video.py' found in '{target_dir}'.")
        sys.exit(1)

    print(f"=========================================")
    print(f"ORCHESTRATING RENDER FOR: {target_dir}")
    print(f"=========================================")

    # Ensure export directory exists at the root
    os.makedirs("export", exist_ok=True)

    # Execute generate_video.py inside the target directory
    print(f"Running generation script in {target_dir}...")

    # We run the command using python inside target_dir
    cmd = [sys.executable, "generate_video.py"]
    result = subprocess.run(cmd, cwd=target_dir)

    if result.returncode != 0:
        print(f"Error: generate_video.py in {target_dir} failed.")
        sys.exit(result.returncode)

    print("\nGeneration script completed successfully!")

    # Check for outputs and copy them to root's export/ folder with well-named outputs
    # Possible outputs:
    # 1. index.html, preview.html, video_script.py (useful for rendering and artifacts)
    # 2. final video output (if render_scene_to_mp4 or direct compilation occurred)

    # Since we want to let the GitHub action or local runner compile the index.html or render via HyperFrames,
    # let's write a file pointing out what the active render dir is, or handle copying index.html to root for HyperFrames rendering.
    # Actually, let's copy the compiled index.html to the root so the root-level hyperframes render command works seamlessly,
    # and also copy the assets folder to the root so the root-level hyperframes render can find audio and images!
    # Wait, copying assets back and forth can be heavy, but running hyperframes render inside the directory is even cleaner!
    # Let's write the target directory path to a file so the GitHub Action workflow knows where to run the hyperframes command!
    with open("active_render_dir.txt", "w") as f:
        f.write(target_dir)

    # Copy generated assets and video files to export if they were created
    # E.g., if parts_of_speech_final.mp4 or final_output.mp4 exists in target_dir, or parts_of_speech_final_pil.mp4
    # Let's search for .mp4 files in the target_dir or target_dir/assets and move/copy them to export/
    for item in os.listdir(target_dir):
        if item.endswith(".mp4"):
            src_path = os.path.join(target_dir, item)
            # Rename output using target_dir name for clean naming
            clean_name = f"{target_dir}_{item}"
            dest_path = os.path.join("export", clean_name)
            print(f"Copying video output '{item}' to '{dest_path}'...")
            shutil.copy2(src_path, dest_path)

    print(f"Orchestration completed successfully for {target_dir}!")

if __name__ == "__main__":
    main()
