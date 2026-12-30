"""How a box character (Toybox Closet doll or BROBOX boy: 19 bones, plus Skirt1-12) goes onto the game's
skeleton. Plain Python, no Blender, so tests/test_boxmap.py can check it anywhere."""
import re

_MIDDLE = {"Hips": {"Hips": 1.0}, "Spine": {"Spine": .5, "Spine1": .5}, "Chest": {"Spine2": .5, "Spine3": .5},
           "Neck": {"Neck": .5, "Neck1": .5}, "Head": {"Head": 1.0}}
_SIDED = {"Shoulder": "Shoulder", "UpperArm": "Arm", "LowerArm": "ForeArm", "Hand": "Hand",
          "UpperLeg": "UpLeg", "LowerLeg": "Leg", "Foot": "Foot"}

ACCESSORIES, BOTTOM, FOOTWEAR, HANDWEAR, HEADWEAR, TOP = range(6)   # the donor costume's parts
# These use two-layer pictures: the picture goes in twice, stacked (reskate-milady/WORKLOG.md, "Colour fix").
STACKED = {BOTTOM, FOOTWEAR, TOP}


def is_skirt(bone):
    return bone.startswith("Skirt")


def game_bones(bone):
    """{game bone: share} for a box bone. Skirts are not here: they follow the hips and legs by place."""
    if bone in _MIDDLE:
        return dict(_MIDDLE[bone])
    side, rest = re.fullmatch(r"(Left|Right)(\w+)", bone).groups() if bone.startswith(("Left", "Right")) else ("", bone)
    if not side:
        raise KeyError(bone)
    return {side + _SIDED[rest]: 1.0}


def part_of(bone):
    if bone in ("Head", "Neck"): return HEADWEAR
    if bone.endswith("Hand"): return HANDWEAR
    if bone.endswith("Foot"): return FOOTWEAR
    if bone == "Hips" or bone.endswith("Leg") or is_skirt(bone): return BOTTOM
    return TOP


# The head needs one picture, but hair (outfit) and the face have three. (u, v, width, height), v up.
HEAD_SLOTS = {"outfit": (0, 0, 1, .5), "face": (0, .5, .5, .5), "face_2": (.5, .5, .5, .5)}
_EDGE = .002   # keeps smaller copies of the picture from bleeding into the next slot


def head_uv(kind, u, v):
    x, y, w, h = HEAD_SLOTS[kind]
    return x + _EDGE + u * (w - 2 * _EDGE), y + _EDGE + v * (h - 2 * _EDGE)


def variant_name(title, taken):
    """A folder name ReSkate takes (a-z, 0-9, _), new for every build: a game that is running has the
    files of an earlier build open."""
    base = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:40] or "character"
    used = [int(m.group(1)) for name in taken if (m := re.fullmatch(re.escape(base) + r"_(\d+)", name))]
    return f"{base}_{max(used, default=0) + 1}"
