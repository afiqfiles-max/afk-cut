"""Every measurable threshold lives here, tagged with the AC that needs it."""

# AC-01
MIN_PYTHON = (3, 10)
MAX_PYTHON = (3, 13)
MIN_FFMPEG = 6
MIN_NODE = (22, 19)
MIN_RAM_GB = 8
MIN_DISK_GB = 10

# AC-02
SAMPLE_SECONDS = 60
MAX_TRANSCRIBE_RATIO = 2.0

# EC-08: free disk needed, as a multiple of the footage size
DISK_FACTOR = 2
# EC-02: gap between average and nominal frame rate that marks a variable-rate clip
VFR_TOLERANCE = 0.01
# EC-03: a log picture never reaches deep black or white and has little colour
LOG_MIN_BLACK = 40
LOG_MAX_WHITE = 200
LOG_MAX_SATURATION = 45
# EC-04
SILENT_DB = -60.0
WIND_LOW_SHARE = 0.85
# EC-05: a word must rise this far above the clip's own noise floor
WORD_ABOVE_FLOOR_DB = 6.0
SOUND_GAP_SECONDS = 0.35
# AC-12: how far a word edge may move to meet the sound
WORD_GAP_SECONDS = 0.16
WORD_SNAP_SECONDS = 0.14

PROXY_HEIGHT = 540
SCORE_FPS = 5
SHARP_TILES = 4
SOUND_TAIL_SECONDS = 0.5
SPEECH_GAP_MS = 400
SPEECH_PAD_MS = 150
SPEECH_MAX_SECONDS = 28
# Below this Whisper has too little context and invents sentences
HEARD_TOGETHER_SECONDS = 10.0
HEARD_ALONE_SECONDS = 1.0
STOCK_PHRASES = (
    "terima kasih",
    "terimakasih",
    "selamat menikmati",
    "sampai jumpa",
    "jangan lupa like",
    "thank you",
    "thanks for watching",
)

# Lampiran F
MAX_SHEETS = 40
SHEET_COLUMNS, SHEET_ROWS = 6, 5
SHEET_MIN_INTERVAL = 2.0
SHEET_MIN_TILES = 3

# AC-09: a cut is a spike in frame difference, relative to its neighbours
CUT_MIN_CHANGE = 2.0
CUT_RATIO = 4.0
CUT_NEIGHBOURS = 3
CUT_NEIGHBOUR_SECONDS = 0.3
DUPLICATE_SHARE = 0.1
# Spikes closer than this belong to one flash or whip, not to two cuts
CUT_CLUSTER_SECONDS = 0.15
TRANSITION_SECONDS = 0.2
# Share of the picture that changes colour bin, and how far above its neighbours (0..1).
CUT_COLOUR = 0.2
CUT_COLOUR_RATIO = 3.0
CUT_MOVING_RATIO = 1.5
BLEND_HALF_SECONDS = (0.2, 0.4, 0.6)
BLEND_MIN_CHANGE = 12.0
BLEND_MAX_ERROR = 0.2
BLEND_STILL = 0.3
DIP_LUMA = 8.0
# F04: a zoom is at least this much scale change
ZOOM_MIN_SCALE = 0.05
ZOOM_FPS = 5

# AC-11: how alike two openings must be to count as another try at the same sentence
PHRASE_GAP = 0.45
RETAKE_MIN_WORDS = 3
RETAKE_LIKENESS = 0.75
RETAKE_REACH = 4
RETAKE_WHOLE = 0.8
# A sentence repeated without a breath can be this long
STUTTER_MAX_WORDS = 40
STUTTER_LIKENESS = 0.85
# Fewer words than this may be deliberate reduplication
DOUBLE_MIN_WORDS = 2
# AC-40: a longer pause is closed up
PAUSE_MAX = 0.25
ROOM_BEFORE, ROOM_AFTER = 0.08, 0.12
# AC-12: room every kept word needs around it at a cut
MIN_ROOM = 0.03
MIN_SHOT_FRAMES = 3
# AC-38: every film is delivered at this rate
OUTPUT_FPS = 25
# Anti-slop
MAX_SLOW_MOTION = 2
ZOOM_MAX = 2.5
# AC-29: how far a number may stray from the style profile
PROFILE_TOLERANCE = 0.25
# Asked and delivered length may differ this much before it is reported
LENGTH_TOLERANCE = 0.5

# F05/F06 sound
MIX_RATE = 48000
JOIN_FADE = 0.03
SPEECH_LEVEL = -20.0
MUSIC_LEVEL = -16.0
# AC-26 asks for 10 dB; the mix aims lower so a loud bar still passes
MUSIC_UNDER_SPEECH = 14.0
MUSIC_MIN_GAP = 10.0
AMBIENCE_DROP = 14.0
DUCK_IN, DUCK_OUT = 0.25, 0.5
MUSIC_FADE_OUT = 1.2
TARGET_LUFS = -14.0
LUFS_TOLERANCE = 1.0
MAX_TRUE_PEAK = -1.0
# AAC can overshoot what the limiter left, so the limiter stops earlier
LIMIT_PEAK = -2.0

# F08: captions, taken from what the talking-head references share
CAPTION_WORDS = 4
CAPTION_LETTERS = 20
CAPTION_GAP = 0.3
CAPTION_POSITION = 0.6
CAPTION_SIZE = 0.042
SUBTITLE_LETTERS = 42
# Interface buttons of Reels, TikTok and Shorts cover the edges outside this box
SAFE_TOP, SAFE_BOTTOM, SAFE_SIDE = 0.12, 0.8, 0.08

# AC-25
BLACK_LUMA = 10.0
# Frames the look `gelap` may be black between two scenes
DARK_BLINK = 3
FREEZE_CHANGE = 0.05
FREEZE_SECONDS = 0.5
# AC-47: a flash differs this much (0-255) from both frames around it, which are alike there
FLASH_CHANGE = 30
FLASH_ALIKE = 0.25
FLASH_SHARE = 0.015
# In a fast move every frame differs, so a flash counts only where the rest is this calm
FLASH_CALM_CHANGE = 20
FLASH_CALM = 0.3
CLICK_RATIO = 4
CLICK_MIN = 0.05
# AC-13, AC-23
WORD_LIKENESS = 0.6
CAPTION_TOLERANCE = 0.1
# AC-13: this many words missing in a row is a hole, not a spelling difference
MISSING_RUN = 2
# A doubted word is heard again on its own, with this much sound around it
LISTEN_AROUND = 2.5

# Render
QUICK_ZOOM_SECONDS = 1.5
COLOUR_GAIN = (0.85, 1.18)
COLOUR_SAMPLES = 8

# AC-15: moment sheet
MOMENTS_MIN = 12
MOMENTS_MAX = 24
MOMENT_GAP_SECONDS = 2.0
MOMENT_SOUND_JUMP_DB = 8.0
MOMENT_BLUR_SHARE = 0.2
MOMENT_SHAKE = 12.0
MOMENT_FAULTY_SECONDS = 1.5
# AC-17: beats
BEAT_FRAMES = 2
BEAT_SHARE = 0.8
BEAT_CLARITY = 2.0
BEATS_PER_PHRASE = 16
SAME_LENGTH_SHARE = 0.8
SAME_LENGTH_MIN_SHOTS = 6
# Fewer words than this in a cut are a stray shout, not a speech excerpt
EXCERPT_MIN_WORDS = 3
EXCERPT_SHARE = 0.5
# AC-18: three in a row from one clip; a clip this blurry is no alternative
SAME_CLIP_RUN = 3
USABLE_SHARPNESS = 0.3
# AC-19: music search
MUSIC_LICENSES = ("cc0", "pdm", "by")
MUSIC_TIMEOUT = 30
MUSIC_MAX_BYTES = 80_000_000
MUSIC_MIN_SECONDS = 20
# AC-48: picture search. The site only draws a few fixed widths
ASSET_RESULTS = 20
ASSET_MIN_SIDE = 800
ASSET_SMALL, ASSET_WIDTH = 330, 1920
ASSET_MAX_BYTES = 40_000_000
ASSET_TRIES, ASSET_WAIT = 5, 2.0

# AC-20: layout audit of graphics
AUDIT_STEP = 0.1
AUDIT_VISIBLE = 0.2
# Text that travels faster than this share of the width per step is still arriving
AUDIT_MOVE = 0.01
AUDIT_HELD_SAMPLES = 2
AUDIT_SHOWN = 0.98
AUDIT_OVERLAP = 0.05
# Lines of one paragraph are measured by their tallest letters, so they may touch a little
AUDIT_LINES_OVERLAP = 0.3
# Arriving text crosses edges and neighbours; only what lasts this many samples is a fault
AUDIT_FAULT_SAMPLES = 3
AUDIT_MOVING_SAMPLES = 5
SAFE_WIDE = 0.05
# A finished title may rest this long; footage may not
GRAPHIC_HOLD_SECONDS = 5.0
FACT_HELD_SAMPLES = 5
# F10: the critic's contact sheet
CRITIC_STEP = 0.5
CRITIC_OPENING_SECONDS = 3.0
CRITIC_OPENING_STEP = 0.25

# AC-35: big words stacked over the speaker's head. Sizes are pixels on a 1080-wide frame
HEAD_FPS = 30
LOCATE_SECONDS = 0.25
PERSON_MIN_SHARE = 0.015
WORD_SIZES = {"kunci": 330, "tegas": 160, "biasa": 112, "kuas": 178, "kecil": 74}
WORD_WIDTHS = {"kunci": 900, "tegas": 830}
ROW_WIDTH = 860
STACK_MARGIN = 48
# How far the lowest row dips behind the hair, and the least room above the head it needs
HEAD_DIP = 58
HEAD_CLEAR = 120
# Hair to chin with some air, in head widths
HEAD_TALL = 1.75
STACK_MIN_SCALE = 0.6
STACK_LEAST_SCALE = 0.45
STACK_HOLD = 0.4
SWAP_GAP = 0.25
# Speech without a big word shows as a small caption, except stray joining words
CAPTION_MIN_RUN = 3
# AC-36: camera, in natural-log scale and seconds
FASTEST = 3.0
CAMERA_START = 1.04
CAMERA_START_TOUR = 1.09
# A landing may show this much (log) beyond the edge, hidden by its own blur
EDGE_SPARE = 0.03
CAMERA_DRIFT = 0.035
CAMERA_DRIFT_MOST = 0.08
CAMERA_PUNCH = 0.17
CAMERA_MOST = 0.36
# A push needs this long before the camera may pull back out
CAMERA_REST = 0.3
CAMERA_SOFTEN = 0.085
PUSH_SECONDS = 0.24
PUSH = 0.11
PUSH_STRONG = 0.18
MELT_SECONDS = 0.2
# A repeated frame changes this little, also next to its neighbours
REPEAT_CHANGE = 0.45
# 15 fps footage saved as 60 shows every frame four times
REPEAT_REACH = 3
SCENE_CHANGE = 25.0
# A jump cut between two alike pictures changes less, but far more than the frames around it
JUMP_CHANGE = 6.0
JUMP_RATIO = 2.5
# Where both halves of an in-between frame differ this much (0-255) in the worst twentieth of
# the picture, the motion was misread and arms come out doubled
FLOW_MISMATCH = 30.0
# Cuts this close in one take are the same shot with a pause taken out
SAME_SHOT_SECONDS = 4.0
CHUNK_FRAMES = 120
RAMP = 0.3
WORK_SCALE = 1.35
TRACK_WIDTH = 540
TRACK_THREADS = 3
GOLD = "C2953F"
KEY_COLOUR = "427AB2"
KEY_COLOUR_BW = "F56E5A"
KEY_LIFT_BW = 0.5
KEY_DIM_BW = 0.55

# AC-37: seconds the shutter is open, pixels between two moments of it, and the most moments
SHUTTER = 0.028
# Sharpening of an enlarged speaker: blur width, strength, and the difference left alone.
RECOVER = ((1.5, 1.35, 0.002), (3.6, 0.6, 0.003))
RECOVER_MOST = 0.08
# A speaker moved back: the smallest height of the picture, how much of the empty height goes
# above it, and the share of the picture that melts into the blurred continuation.
BACK_LEAST = 0.7
BACK_ABOVE = 0.3
BACK_MELT = 0.14
# Light left at the very bottom, and where above the picture's edge the fall begins.
BACK_DARK = 0.12
BACK_FALL = 0.3
BLUR_STEP = 4.5
BLUR_MOST = 64
# Moments per moving word in the dynamic look, and per frame of a quick zoom
WORD_MOMENTS = 14
ZOOM_MOMENTS = 8
# Sped-up footage carries too little blur of its own above this speed
FAST_FOOTAGE = 1.2
# AC-39: share of the frame from which a shape, and size from which a word, may not be plain
FLAT_SHARE = 0.01
FLAT_LETTERS = 0.09
# AC-42: scene pages
SCENE_WORDS = 5
SCENE_LETTERS = 24
SCENE_WORKERS = 6
SCENE_BATCH = 25
EFFECT_GAP = 0.09
# A film may hold its last picture this long after the last word
LAST_HOLD = 1.0
# AC-44: how long a voice-over film stays on its last picture
VOICE_TAIL = 0.7
# AC-46: resting text keeps this share of the frame free at every edge
FRAME_EDGE = 0.03
# Letters this tall fill the frame on purpose; tilted by a blow they may lean out this little
GIANT_LETTERS, GIANT_SPARE = 0.12, 0.01
# AC-40: a breath is this long, this far under the speech, and has no pitch
BREATH_SECONDS = 0.12
BREATH_BELOW_DB = 14.0
BREATH_PITCH = 0.45
BREATH_LEFT = 0.04
# Seconds one batch of a scene may take before the browser counts as stuck
SCENE_PATIENCE = 900

# Highlight looks (AC-50 to AC-55)
# AC-50: longest side of the footage held in memory, and of the picture its ground is read from
FOOTAGE_SIDE = 1920
GROUND_SIDE = 960
# 24 fps film plays frame for frame at 25: this much off the asked speed is not seen
FILM_RATE_SLACK = 0.06
# Source frames per film frame above which no frame is made between two, and above which
# several are averaged
WHOLE_FRAMES = 1.02
FAST_FRAMES = 1.5
PERSON_LEAST = 0.004
# Seconds between the three panels that show one movement
PANEL_APART = 0.28
# Speeds under this count as slow motion; the looks run many shots a little slower than life
SLOW_MOTION = 0.7
# Turning a shot further than this reads as a mistake
SHOT_TURN = 15.0
# AC-51: how close to a moment a still has to be, in seconds
STILL_REACH = 0.5
# AC-52: a title may shrink to this share of its size; one that still does not fit is refused
LETTERS_LEAST = 0.55
TITLE_BY = 4.0
TITLE_READ = 0.6
TITLE_LANDS = 0.7
# AC-53: share of the picture that must swing by this much light, and swings in one second
STROBE_SHARE = 0.25
STROBE_SWING = 0.10
STROBE_MOST = 3
# Longest side of the picture in patches, and the frames within which patches swing together
STROBE_PATCHES = 32
STROBE_TOGETHER = 3
# AC-54: a whip lasts this long on each side; the pictures averaged for it, and the pixels
# between two of them from which extra blur closes the gap
WHIP_SECONDS = 0.24
WHIP_MOMENTS, WHIP_MOMENTS_DRAFT = 44, 10
LAYER_MOMENTS, LAYER_MOMENTS_DRAFT = 32, 8
WHIP_GAP = 5.0
DISSOLVE = 0.6
# Fewest frames a picture in turn stays on screen
TURN_FRAMES = 3
# From here on one spot may be too light for a swing to count as a flash (WCAG 2.3.1)
FLASH_DARK = 0.8
# What a plan may ask of a shot: lowest and highest
SHOT_LIMITS = {
    "bagian gambar": (0, 1),
    "zoom": (1, ZOOM_MAX),
    "putar": (-SHOT_TURN, SHOT_TURN),
    "lama": (0.1, 0.6),
    "laju": (0.2, 4),
    "melambat": (0.05, 3),
    "terang": (0.4, 1.6),
    "hentak": (0, 0.6),
    "letak x": (300, 780),
    "letak y": (900, 1560),
    "saat": (0, 30),
    "detik": (0, 1e6),
    "rentang": (0.3, 6),
    "jumlah_pose": (4, 12),
    "tinggi": (300, 1500),
}
FIELD_LEAST = 0.05

# --- several looks in one film (AC-56 to AC-59) ---
LOOKS_LEAST, LOOKS_MOST, PARTS_MOST = 2, 3, 5
# Colours stronger than this follow the accent of the film
ACCENT_STRENGTH = 0.4
# So do light tints of it; cream papers, between these hues, keep their colour
TINT_STRENGTH, TINT_LIGHT, CREAM = 0.1, 0.75, (15, 60)
# Hues closer than this to the accent are drawn together to this share of their distance
ACCENT_NEAR, ACCENT_SPREAD = 100, 0.35
# What lies past the edge of the picture in a join: blur and melting border, shares of the width
EDGE_BLUR, EDGE_MELT = 0.06, 0.04
