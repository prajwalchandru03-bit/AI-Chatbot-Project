from typing import Dict, List, Set

# Exercise classification by intensity
HIGH_INTENSITY_EXERCISES: Set[str] = {
    "burpee", "burpees", "box jump", "box jumps", "jump squat", "jump squats",
    "sprint", "sprints", "mountain climber", "mountain climbers", "plyo push up",
    "kettlebell swing", "snatch", "clean and jerk", "hiit sprint", "tuck jump",
    "heavy deadlift", "heavy bench press", "max effort squat"
}

MODERATE_INTENSITY_EXERCISES: Set[str] = {
    "bodyweight squat", "squats", "push-up", "push-ups", "lunges", "plank",
    "jumping jack", "jumping jacks", "glute bridge", "step touch", "brisk walk",
    "bird-dog", "bicycle crunch", "high knees"
}

LOW_INTENSITY_EXERCISES: Set[str] = {
    "gentle walking", "walking", "chair sit-to-stand", "seated leg lift",
    "seated shoulder circles", "wall push-up", "wall pushups", "diaphragmatic breathing",
    "cat-cow stretch", "seated torso twist", "ankle circles", "light calf raises",
    "arm circles", "standing hip stretch", "doorway chest stretch", "seated knee lift"
}

# Collision matrix: movements prohibited by condition or body area
AVOIDED_MOVEMENTS_BY_CONDITION: Dict[str, List[str]] = {
    "knee pain": ["squat", "jump", "lunge", "burpee", "run", "box jump", "plyometrics"],
    "osteoarthritis": ["jump", "burpee", "high-impact", "sprint", "deep squat"],
    "hypertension": ["valsalva", "heavy overhead press", "max isometric", "prolonged plank", "heavy deadlift"],
    "high blood pressure": ["valsalva", "heavy overhead press", "max isometric", "prolonged plank", "heavy deadlift"],
    "cardiovascular": ["sprint", "hiit", "heavy lifting", "burpee", "isometric hold"],
    "heart": ["sprint", "hiit", "heavy lifting", "burpee", "isometric hold"],
    "lower back pain": ["deadlift", "full sit-up", "weighted twist", "heavy spinal load", "toe touch with rounded back"],
    "back pain": ["deadlift", "full sit-up", "weighted twist", "heavy spinal load"],
    "shoulder pain": ["overhead press", "behind-neck press", "dip", "upright row"],
    "neck pain": ["behind-neck press", "heavy shrug", "neck flexion under load"],
    "pregnancy": ["burpee", "sprint", "prone", "supine on back", "heavy lifting", "box jump", "contact sports"],
    "asthma": ["outdoor cold sprint", "uncontrolled hiit", "max-effort cardio"],
    "diabetes": ["barefoot exercise", "prolonged high-intensity without fuel"],
    "wrist pain": ["push-up", "handstand", "plank on palms"]
}

# Safe replacement recommendations
SAFE_EXERCISE_REPLACEMENTS: Dict[str, Dict[str, str]] = {
    "burpee": {
        "name": "Wall Push-Up with Step-Back",
        "duration_or_reps": "8-10 reps",
        "how_to": "Place hands on wall at shoulder height, lower chest towards wall, then step back smoothly.",
        "modification_if_hard": "Stand closer to wall",
        "modification_if_easy": "Slow down the tempo for 3 seconds per rep"
    },
    "box jump": {
        "name": "Step Touch with Arm Swing",
        "duration_or_reps": "30-45 seconds",
        "how_to": "Step gently side-to-side while swinging arms in a rhythmic motion.",
        "modification_if_hard": "Reduce arm movement",
        "modification_if_easy": "Add a slight knee bend"
    },
    "jump squat": {
        "name": "Chair Sit-to-Stand",
        "duration_or_reps": "8-10 reps",
        "how_to": "Sit on a sturdy chair, lean slightly forward, stand up smoothly, and lower back down.",
        "modification_if_hard": "Use armrests for support",
        "modification_if_easy": "Do not fully rest on chair at the bottom"
    },
    "sprint": {
        "name": "Brisk Flat Walk",
        "duration_or_reps": "3-5 minutes",
        "how_to": "Walk at a steady, conversational pace on a flat even surface.",
        "modification_if_hard": "Slow down pace to gentle walking",
        "modification_if_easy": "Increase arm pump while walking"
    },
    "heavy deadlift": {
        "name": "Glute Bridge",
        "duration_or_reps": "10-12 reps",
        "how_to": "Lie on back with knees bent and feet flat, lift hips toward ceiling, hold for 1 sec.",
        "modification_if_hard": "Smaller range of motion",
        "modification_if_easy": "Hold at top for 3 seconds"
    },
    "overhead press": {
        "name": "Chest-Level Band Pull-Apart / Arm Reach",
        "duration_or_reps": "10-12 reps",
        "how_to": "Hold arms at shoulder height in front, open outward squeezing shoulder blades gently.",
        "modification_if_hard": "Reduce range of motion",
        "modification_if_easy": "Hold open position for 2 seconds"
    },
    "plank": {
        "name": "Bird-Dog / Seated Core Brace",
        "duration_or_reps": "6-8 reps each side",
        "how_to": "On hands and knees, extend opposite arm and leg while keeping torso steady.",
        "modification_if_hard": "Lift only one leg or one arm at a time",
        "modification_if_easy": "Hold extension for 3 seconds"
    }
}

DEFAULT_SAFE_EXERCISE = {
    "name": "Gentle Seated / Standing Step Touch",
    "duration_or_reps": "30-60 seconds",
    "how_to": "Gently step from side to side at an easy, comfortable rhythm while breathing smoothly.",
    "modification_if_hard": "Perform seated in a stable chair",
    "modification_if_easy": "Add gentle rhythmic arm swings"
}
