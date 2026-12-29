"""Pictures and motion. Rules and tested wording: references/pictures-and-motion.md of the skill."""
STY = "Screenshot from a high-budget Japanese TV anime, clean cel shading with two-tone shadows, crisp dark line art, vivid colors, dramatic anime lighting. No text, no letters, no watermark."
MOVE_STY = "Japanese TV anime, cel shading, high quality key animation."
LOOK = "a woman of 20 with short messy white hair, orange goggles pushed up on her forehead, light green eyes, dark blue courier jacket with a high collar, long red scarf"
GIRL = f"The woman from image 1, {LOOK}: "                                      # repeat the whole look in every prompt, it holds the figure together

REF = {}                                                                         # name: path inside the project, for figures that exist already
ENDS = {}                                                                        # "s01": ("s01a", "s01") moves from the first key picture to the second

# id: (kind, refs, prompt). still = new picture, edit = with 1 to 3 references (name in REF or key:<id>), keep = change only what the prompt names, plate = finished picture of the project
KEY = {
    "girl": ("still", [], f"Character design, {LOOK}, brown gloves, small leather mail bag. Standing, front view, from head to knees, clean face without marks, calm confident look, plain light grey background."),
    "s01": ("edit", ["key:girl"], GIRL + "She stands on the edge of a high roof at night, seen from behind and slightly from the side, her long red scarf blows in the wind. Below her a huge Japanese city with thousands of "
            "warm lights, full moon, dark blue sky, wide shot."),
    "s02": ("edit", ["key:girl"], GIRL + "She dives head first straight at the viewer, extreme foreshortening, one arm stretched toward the camera with a sealed white letter in her hand, mouth wide open in a battle cry, scarf and "
            "hair fly upward, night city far below, speed."),
    "s03": ("edit", ["key:girl"], GIRL + "Close-up portrait, she lands and looks up at the viewer with a proud grin, hair moves in the wind, blurred city lights, golden rim light. Her face is in the upper right half of the picture."),
}

SIZE = {}                                                                        # "girl": (928, 1664) for a tall still or edit; keep always takes the size of its first reference

# id: (mode, frames 4n+1, motion score, what moves). smooth: 16 fps, brought to 24 fps, needs shot frames * 2 / 3 + 6. fast: runs 1:1 at 24 fps, needs shot frames + 6
MOVE = {
    "s01": ("smooth", 45, 2.5, "The scarf and her hair blow in the wind, city lights flicker, clouds pass the moon, the camera pushes in slowly."),
    "s02": ("fast", 45, 5.0, "She plunges toward the camera at high speed, screaming, the hand with the letter comes closer and closer until it fills the picture, the scarf whips behind her."),
    "s03": ("smooth", 45, 2.5, "She lifts her head and grins, blinks once, the hair and the scarf move in the wind, city lights shimmer."),
}

# Camera through a still instead of motion, for places and pauses: anime NAME camera s01. The words are explained by anime NAME camera help
CAMERA = {}                                                                      # "s01": dict(move=(110, 0), plate="key:s01bg") sideways, "s04": dict(dolly=0.05, ease="both") slowly in
