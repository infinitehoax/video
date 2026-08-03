# video_script.py
# Template educational video script containing demo scenes of various visual types.

SCENES = [
    {
        "id": "s1",
        "title": "Welcome to Your New Video",
        "section": "Introduction",
        "voiceover": "Welcome to your brand new video project. This template is designed to help you quickly pump out highly engaging, professional educational videos with automated narration and synchronized high-production visuals. Let us explore the template capabilities.",
        "visuals": {
            "type": "title_intro",
            "highlights": []
        }
    },
    {
        "id": "s2",
        "title": "Stunning Visual Features",
        "section": "Core Concept",
        "voiceover": "This template supports multiple visual types. You can have content introductions with highlight points, deep category listings, syntax or sentence highlighting with real-time word pills, and interactive quiz sessions with circular countdown timers.",
        "visuals": {
            "type": "content_intro",
            "highlights": ["Automated Narrations", "Synchronized Timings", "Interactive Quizzes", "Dynamic Highlights"]
        }
    },
    {
        "id": "s3",
        "title": "Interactive Learning",
        "section": "Interactive Quiz",
        "voiceover": "Quizzes are extremely effective at boosting viewer retention. Can you identify the correct option on your screen? Look at the circular countdown timer in the center as it counts down, and try to find the answer before the five-second countdown is over. Your time starts now.",
        "visuals": {
            "type": "interactive_quiz",
            "sentence": "Learning is a lifelong and rewarding adventure.",
            "options": ["Learning, lifelong", "lifelong, rewarding", "adventure, lifelong"],
            "correct": "Learning, lifelong",
            "timer": 5
        }
    }
]
