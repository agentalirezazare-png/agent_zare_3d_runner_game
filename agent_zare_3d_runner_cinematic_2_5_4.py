"""
AGENT ZARE - GALACTIC RUNNER 2.5.4
Harder ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¢ Cleaner ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¢ More professional

Install :  pip install pygame
Run     :  python agent_zare_3d_runner_pro.py

Controls:
  LEFT / RIGHT  or  A / D   = steer
  SPACE / UP / W            = jump (avoid cars and rocks)
  TAP JUMP                  = mobile jump button
  ENTER / click             = start / resume / retry
  P / ESC                   = pause
"""

import sys
import os
import math
import random
import json
import datetime
import time
import traceback
import pygame

# Persistent crash diagnostics for packaged builds.
def _agent_zare_excepthook(exc_type, exc_value, exc_tb):
    try:
        log_dir = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "AgentZareGalacticRunner")
        os.makedirs(log_dir, exist_ok=True)
        log_path = os.path.join(log_dir, "crash.log")
        with open(log_path, "a", encoding="utf-8") as log:
            log.write("\n" + "=" * 68 + "\n")
            log.write(datetime.datetime.now().isoformat(timespec="seconds") + " | GALACTIC RUNNER 2.5.3\n")
            traceback.print_exception(exc_type, exc_value, exc_tb, file=log)
    except Exception:
        pass
    try:
        sys.__excepthook__(exc_type, exc_value, exc_tb)
    except Exception:
        pass

sys.excepthook = _agent_zare_excepthook
pygame.init()
W, H = 480, 800
try:
    screen = pygame.display.set_mode((W, H), pygame.SCALED | pygame.RESIZABLE)
except Exception:
    screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("AGENT ZARE | GALACTIC RUNNER 2.5.3")
clock = pygame.time.Clock()
canvas = pygame.Surface((W, H)).convert()

# Reuse full-screen translucent overlays instead of allocating them every frame.
SECTOR_HAZE = pygame.Surface((W, 120), pygame.SRCALPHA)
EDGE_OVERLAY = pygame.Surface((W, H), pygame.SRCALPHA)
pygame.draw.rect(EDGE_OVERLAY, (0, 0, 0, 45), (0, 0, W, H), 18)
BRAKE_GLOW = pygame.Surface((W, H), pygame.SRCALPHA)
FLASH_OVERLAY = pygame.Surface((W, H), pygame.SRCALPHA)
EVENT_OVERLAY = pygame.Surface((W, H), pygame.SRCALPHA)
NEBULA_BAND = pygame.Surface((W, 34), pygame.SRCALPHA)
# Small lamp-glow surfaces are generated once per size/color and reused every frame.
LAMP_GLOW_CACHE = {}


# Procedural city skyline tiles are generated once, then parallax-blitted.
def _make_city_skyline(seed, near=False):
    rng = random.Random(seed)
    layer = pygame.Surface((960, 180), pygame.SRCALPHA)
    x = -18
    while x < 960:
        bw = rng.randint(26, 58) if near else rng.randint(22, 48)
        bh = rng.randint(72, 158) if near else rng.randint(42, 112)
        top = 180 - bh
        base = rng.choice(((13, 20, 34), (17, 25, 41), (20, 27, 43), (24, 29, 45)))
        pygame.draw.rect(layer, base, (x, top, bw, bh))
        pygame.draw.rect(layer, (35, 45, 62), (x, top, bw, max(2, 3 if near else 2)))
        # Rooftop machinery and antennas break up the repeated skyline profile.
        if rng.random() < 0.38:
            aw = rng.randint(5, max(6, bw // 3))
            ah = rng.randint(5, 15)
            pygame.draw.rect(layer, (29, 39, 56), (x + rng.randint(2, max(2, bw-aw)), top-ah, aw, ah))
        if rng.random() < 0.22:
            ax = x + rng.randint(4, max(4, bw-4))
            pygame.draw.line(layer, (65, 76, 94), (ax, top), (ax, max(0, top-rng.randint(8, 22))), 1)
            if near:
                pygame.draw.circle(layer, (190, 42, 55), (ax, max(1, top-12)), 2)
        # Sparse warm and cool windows: deterministic and baked into the tile.
        cols = max(1, bw // (9 if near else 11))
        rows = max(2, bh // (13 if near else 16))
        for rr in range(rows):
            for cc in range(cols):
                if rng.random() < (0.38 if near else 0.30):
                    wx = x + 4 + cc * max(6, (bw-7)//cols)
                    wy = top + 7 + rr * (10 if near else 13)
                    if wx < x + bw - 2 and wy < 178:
                        wc = rng.choice(((224, 165, 91, 185), (105, 166, 207, 155), (235, 205, 145, 170)))
                        ww = 3 if near else 2
                        wh = 4 if near else 3
                        pygame.draw.rect(layer, wc, (wx, wy, ww, wh))
        # A few restrained vertical facade accents add urban depth.
        if near and rng.random() < 0.20:
            pygame.draw.line(layer, (75, 40, 57), (x+bw-3, top+8), (x+bw-3, 178), 2)
        x += bw + rng.randint(3, 9)
    return layer

CITY_SKYLINE_FAR = _make_city_skyline(314, False)
CITY_SKYLINE_NEAR = _make_city_skyline(927, True)


# Lightweight procedural sound design (no external audio files required).
AUDIO = {}
ENGINE_LOOP = None
try:
    pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
    import struct as _struct
    def _tone(freq0, freq1, duration, volume=0.25, noise=0.0):
        rate = 22050
        count = int(rate * duration)
        raw = bytearray()
        phase = 0.0
        for i in range(count):
            t = i / max(1, count - 1)
            freq = freq0 + (freq1 - freq0) * t
            phase += 2.0 * math.pi * freq / rate
            env = min(1.0, t * 18.0) * min(1.0, (1.0 - t) * 12.0)
            val = math.sin(phase) * 0.78 + math.sin(phase * 2.01) * 0.16
            if noise:
                val += random.uniform(-1.0, 1.0) * noise
            raw.extend(_struct.pack("<h", int(max(-1, min(1, val * env * volume)) * 32767)))
        return pygame.mixer.Sound(buffer=bytes(raw))
    AUDIO["jump"] = _tone(260, 760, .19, .34)
    AUDIO["coin"] = _tone(900, 1450, .105, .26)
    AUDIO["power"] = _tone(420, 1250, .34, .30)
    AUDIO["capsule"] = _tone(180, 980, .62, .42, .08)
    AUDIO["hit"] = _tone(150, 48, .42, .42, .18)
    AUDIO["crash"] = _tone(115, 28, .78, .48, .28)
    AUDIO["near"] = _tone(520, 980, .16, .20)
    AUDIO["land"] = _tone(115, 70, .12, .18)
    # Short rising rev burst gives a clear throttle response when nitro engages.
    AUDIO["rev"] = _tone(92, 310, .34, .38, .07)
    # Three blended engine bands create a rising motorcycle rev without external assets.
    ENGINE_LOOPS = [
        _tone(48, 68, 1.0, .22, .10),
        _tone(68, 112, 1.0, .20, .08),
        _tone(105, 172, 1.0, .18, .06),
    ]
    for _engine_sound in ENGINE_LOOPS:
        _engine_sound.set_volume(0.0)
        _engine_sound.play(-1)
except Exception:
    AUDIO = {}
    ENGINE_LOOPS = []

def sfx(name, volume=1.0):
    snd = AUDIO.get(name)
    if snd:
        try:
            snd.set_volume(volume)
            snd.play()
        except Exception:
            pass

# ------------------------------------------------------------------ constants
BANNER_TEXT = "AGENT ZARE"
BANNER_SUB  = "NEON HIGHWAY RUNNER"
BANNER_IMAGE = "agent_zare_banner.png"

HORIZON   = 250
PLAYER_Y  = 690
PH        = PLAYER_Y - HORIZON
ROAD_HALF = 230
ZS        = 100
FAR       = 1600
CURVE_PX  = 170
LANE_LAT  = (-2/3, 0.0, 2/3)

SAND0, SAND1 = (68, 70, 80), (84, 86, 98)
ROAD0, ROAD1 = (29, 31, 39), (37, 39, 48)
RED, WHITE   = (224, 28, 55), (245, 247, 250)
HAZE         = (138, 145, 160)
ACCENT       = (232, 30, 55)
SILVER       = (190, 198, 210)
CHARCOAL     = (18, 20, 27)
GOLD         = (255, 205, 90)
CYAN         = (80, 220, 255)
PURPLE       = (180, 90, 255)

# Six sector signatures: each difficulty tier gets a distinct visual identity.
SECTOR_ACCENTS = (
    (75, 190, 255),   # ROOKIE - ion blue
    (80, 225, 180),   # RACER - emerald
    (255, 205, 92),   # VETERAN - solar gold
    (255, 135, 88),   # ELITE - plasma orange
    (255, 88, 150),   # ACE - magenta
    (178, 112, 255),  # LEGEND - cosmic violet
)

BASE      = os.path.dirname(os.path.abspath(__file__))
BEST_FILE = os.path.join(BASE, "agent_zare_best_pro.txt")

# Persistent career profile lives outside the bundled EXE/temp directory.
PROFILE_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "AgentZareGalacticRunner")
PROFILE_FILE = os.path.join(PROFILE_DIR, "career_profile.json")
ACHIEVEMENTS = {
    "first_run": ("FIRST IGNITION", "Complete your first run"),
    "score_1000": ("ROOKIE PILOT", "Reach a score of 1,000"),
    "score_5000": ("HIGHWAY ACE", "Reach a score of 5,000"),
    "coins_50": ("GOLD COLLECTOR", "Collect 50 coins in total"),
    "capsule_1": ("CORE ACTIVATED", "Collect your first Nitro Core"),
    "runs_10": ("ROAD VETERAN", "Complete 10 runs"),
}
def load_profile():
    default = {"runs": 0, "total_coins": 0, "total_capsules": 0,
               "best_score": 0, "unlocked": [], "top_scores": [], "credits": 0, "daily": {}, "season": {}, "shop": {"engine": 0, "control": 0, "armor": 0}}
    try:
        with open(PROFILE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        for key, value in default.items():
            if key not in data:
                data[key] = value
        data["unlocked"] = list(data.get("unlocked", []))
        data["shop"] = {"engine": 0, "control": 0, "armor": 0, **data.get("shop", {})}
        return data
    except Exception:
        return default
def save_profile():
    try:
        os.makedirs(PROFILE_DIR, exist_ok=True)
        tmp = PROFILE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(PROFILE, f, ensure_ascii=False, indent=2)
        os.replace(tmp, PROFILE_FILE)
    except Exception:
        pass
def evaluate_achievements():
    checks = {
        "first_run": PROFILE["runs"] >= 1,
        "score_1000": PROFILE["best_score"] >= 1000,
        "score_5000": PROFILE["best_score"] >= 5000,
        "coins_50": PROFILE["total_coins"] >= 50,
        "capsule_1": PROFILE["total_capsules"] >= 1,
        "runs_10": PROFILE["runs"] >= 10,
    }
    newly = []
    for key, unlocked in checks.items():
        if unlocked and key not in PROFILE["unlocked"]:
            PROFILE["unlocked"].append(key)
            newly.append(key)
    return newly
PROFILE = load_profile()

def medal_for_score(score):
    if score >= 5000: return "GOLD"
    if score >= 2500: return "SILVER"
    if score >= 1000: return "BRONZE"
    return "UNRANKED"

DAILY_MISSIONS = (
    {"id": "score", "title": "SCORE HUNTER", "desc": "Reach 1,500 points in one run", "target": 1500, "reward": 120},
    {"id": "coins", "title": "GOLD RUSH", "desc": "Collect 12 coins in one run", "target": 12, "reward": 100},
    {"id": "core", "title": "CORE SEEKER", "desc": "Collect 1 Nitro Core in one run", "target": 1, "reward": 150},
)

def daily_mission():
    today = datetime.date.today()
    return DAILY_MISSIONS[today.toordinal() % len(DAILY_MISSIONS)], today.isoformat()

def season_key():
    today = datetime.date.today()
    iso = today.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"

def prepare_challenges():
    mission, today = daily_mission()
    daily = PROFILE.setdefault("daily", {})
    if daily.get("date") != today:
        daily.clear()
        daily.update({"date": today, "progress": 0, "claimed": False})
    season = PROFILE.setdefault("season", {})
    key = season_key()
    if season.get("week") != key:
        season.clear()
        season.update({"week": key, "runs": 0, "claimed": False})
    return mission, daily, season

def record_challenge_run(score, coins, capsules):
    mission, daily, season = prepare_challenges()
    value = score if mission["id"] == "score" else coins if mission["id"] == "coins" else capsules
    daily["progress"] = max(int(daily.get("progress", 0)), int(value))
    daily_reward = 0
    if not daily.get("claimed") and daily["progress"] >= mission["target"]:
        daily["claimed"] = True
        daily_reward = mission["reward"]
        PROFILE["credits"] = int(PROFILE.get("credits", 0)) + daily_reward
    season["runs"] = int(season.get("runs", 0)) + 1
    season_reward = 0
    if not season.get("claimed") and season["runs"] >= 5:
        season["claimed"] = True
        season_reward = 500
        PROFILE["credits"] = int(PROFILE.get("credits", 0)) + season_reward
    return daily_reward, season_reward

SHOP_ITEMS = {
    "engine": {"name": "NITRO ENGINE", "desc": "Longer boost duration", "prices": (250, 500)},
    "control": {"name": "RACE CONTROL", "desc": "Sharper steering response", "prices": (200, 400)},
    "armor": {"name": "IMPACT ARMOR", "desc": "+1 extra life per run", "prices": (300, 600)},
}

def shop_level(item):
    return min(2, max(0, int(PROFILE.setdefault("shop", {}).get(item, 0))))

def buy_shop_item(item):
    if item not in SHOP_ITEMS:
        return False, "UNKNOWN ITEM"
    level = shop_level(item)
    if level >= 2:
        return False, "MAX LEVEL"
    price = SHOP_ITEMS[item]["prices"][level]
    credits = int(PROFILE.get("credits", 0))
    if credits < price:
        return False, "NOT ENOUGH CREDITS"
    PROFILE["credits"] = credits - price
    PROFILE.setdefault("shop", {})[item] = level + 1
    save_profile()
    return True, f"{SHOP_ITEMS[item]['name']} UPGRADED"

# ------------------------------------------------------------------ helpers
def clamp(v, a, b):
    return max(a, min(b, v))

def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def font(size):
    return pygame.font.SysFont("arial,helvetica,dejavusans,verdana", size, bold=True)

F_XL, F_L, F_M, F_S, F_XS = font(52), font(40), font(26), font(18), font(14)

try:
    with open(BEST_FILE) as f:
        best = int(f.read().strip())
except Exception:
    best = 0

BANNER_IMG = None
_p = os.path.join(BASE, BANNER_IMAGE)
if os.path.exists(_p):
    try:
        BANNER_IMG = pygame.image.load(_p).convert_alpha()
    except Exception:
        BANNER_IMG = None


# ------------------------------------------------------------------ sprites
def make_banner(w, h, sub=True):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    r = max(6, h // 7)
    pygame.draw.rect(s, (14, 14, 36), (0, 0, w, h), border_radius=r)
    if BANNER_IMG is not None:
        pad = max(4, h // 10)
        iw, ih = BANNER_IMG.get_size()
        k = min((w - 2 * pad) / iw, (h - 2 * pad) / ih)
        img = pygame.transform.smoothscale(BANNER_IMG, (max(1, int(iw * k)), max(1, int(ih * k))))
        s.blit(img, img.get_rect(center=(w // 2, h // 2)))
    else:
        if h >= 60:
            for i in range(5):
                x0 = int(w * 0.03) + i * int(h * 0.12)
                for mirror in (False, True):
                    xa, xb = x0 + int(h * 0.25), x0
                    if mirror:
                        xa, xb = w - xa, w - xb
                    pygame.draw.line(s, ACCENT, (xa, int(h * 0.12)), (xb, int(h * 0.88)), max(1, int(h * 0.05)))
        size = int(h * (0.46 if sub else 0.56))
        f = font(size)
        while f.size(BANNER_TEXT)[0] > w * 0.72 and size > 8:
            size -= 2
            f = font(size)
        ty = int(h * (0.42 if sub else 0.5))
        shadow = f.render(BANNER_TEXT, True, (0, 0, 0))
        s.blit(shadow, shadow.get_rect(center=(w // 2 + max(1, h // 40), ty + max(1, h // 40))))
        t = f.render(BANNER_TEXT, True, (255, 255, 255))
        s.blit(t, t.get_rect(center=(w // 2, ty)))
        if sub:
            f2 = font(max(8, int(h * 0.15)))
            t2 = f2.render(BANNER_SUB, True, (255, 196, 90))
            s.blit(t2, t2.get_rect(center=(w // 2, int(h * 0.80))))
    pygame.draw.rect(s, ACCENT, (0, 0, w, h), max(2, h // 26), border_radius=r)
    return s
def make_bike():
    # Custom silver / charcoal / racing-red rider and superbike sprite.
    s = pygame.Surface((112, 174), pygame.SRCALPHA)
    rubber, metal, red = (13,15,21), (178,190,207), (226,27,54)
    # tyres and alloy rims
    pygame.draw.ellipse(s, rubber, (38,112,36,60))
    pygame.draw.ellipse(s, metal, (47,124,18,35), 3)
    pygame.draw.ellipse(s, (65,75,91), (51,130,10,23), 2)
    # rear body and tail lamp
    pygame.draw.polygon(s, (35,39,50), [(31,116),(42,92),(72,92),(84,119),(70,137),(39,137)])    pygame.draw.polygon(s, red, [(38,105),(48,89),(67,90),(78,109),(65,119),(43,117)])
    pygame.draw.rect(s, (255,85,90), (48,112,17,6), border_radius=3)
    # front fork and front fairing
    pygame.draw.polygon(s, metal, [(40,82),(48,83),(41,137),(34,137)])
    pygame.draw.polygon(s, metal, [(68,82),(76,84),(80,137),(72,137)])
    pygame.draw.polygon(s, (29,34,45), [(31,75),(43,58),(70,58),(83,78),(76,111),(56,123),(36,108)])
    pygame.draw.polygon(s, red, [(35,80),(48,64),(66,64),(79,81),(70,98),(43,98)])
    pygame.draw.polygon(s, (235,240,248), [(44,77),(55,68),(67,70),(72,80),(56,84)])
    pygame.draw.line(s, (255,255,255), (42,88),(69,91),2)
    # rider's racing suit and shoulders
    pygame.draw.polygon(s, (25,30,42), [(34,58),(39,34),(52,27),(70,33),(79,60),(70,81),(43,80)])
    pygame.draw.polygon(s, red, [(38,48),(49,36),(57,42),(51,71),(40,69)])
    pygame.draw.polygon(s, (185,195,210), [(60,39),(72,47),(70,70),(61,74),(56,51)])
    # arms reaching handlebars
    pygame.draw.line(s, (27,32,44), (40,48),(21,68),10)
    pygame.draw.line(s, (27,32,44), (72,48),(91,67),10)
    pygame.draw.line(s, metal, (20,68),(11,65),4)
    pygame.draw.line(s, metal, (91,67),(101,64),4)
    # helmet with dark visor and red racing stripe
    pygame.draw.ellipse(s, (195,204,218), (36,3,42,43))
    pygame.draw.ellipse(s, (31,38,52), (43,15,31,17))
    pygame.draw.arc(s, red, (36,3,42,43), 0.2, 2.8, 5)
    pygame.draw.line(s, (250,250,255), (48,8),(68,6),2)
    # headlight
    pygame.draw.ellipse(s, (255,247,205), (49,92,16,8))
    return s


def make_street_bike():
    # Distinct upright urban naked-bike silhouette: compact tank, exposed frame,
    # round headlamp, higher bars and a more upright rider posture.
    s = pygame.Surface((112, 174), pygame.SRCALPHA)
    rubber, metal, body, accent = (12, 15, 21), (174, 188, 205), (48, 57, 70), (225, 30, 56)
    # wheels and rims
    pygame.draw.ellipse(s, rubber, (39, 111, 34, 61))
    pygame.draw.ellipse(s, metal, (47, 124, 18, 34), 3)
    pygame.draw.ellipse(s, (70, 82, 98), (51, 130, 10, 22), 2)
    # exposed swingarm and compact chassis
    pygame.draw.line(s, (105, 116, 132), (55, 105), (54, 139), 5)
    pygame.draw.polygon(s, body, [(34, 88), (44, 72), (68, 73), (79, 96), (69, 120), (42, 119)])
    pygame.draw.polygon(s, accent, [(39, 87), (49, 77), (67, 79), (75, 96), (64, 106), (43, 103)])
    # upright fork and front fender
    pygame.draw.line(s, metal, (43, 83), (38, 137), 5)
    pygame.draw.line(s, metal, (69, 82), (77, 137), 5)
    pygame.draw.arc(s, accent, (30, 115, 53, 37), 3.25, 6.1, 5)
    # upright rider torso and arms
    pygame.draw.polygon(s, (27, 34, 47), [(37, 57), (40, 34), (51, 27), (68, 31), (76, 57), (68, 78), (42, 77)])
    pygame.draw.polygon(s, accent, [(41, 43), (51, 35), (58, 41), (53, 68), (42, 66)])
    pygame.draw.polygon(s, (183, 194, 210), [(61, 38), (70, 44), (69, 67), (60, 70), (56, 48)])
    pygame.draw.line(s, (28, 34, 45), (42, 43), (23, 61), 9)
    pygame.draw.line(s, (28, 34, 45), (70, 43), (91, 60), 9)
    pygame.draw.line(s, metal, (20, 61), (10, 58), 4)
    pygame.draw.line(s, metal, (91, 60), (102, 57), 4)
    # mirrors, round lamp and visor helmet
    pygame.draw.line(s, metal, (23, 59), (19, 39), 2)
    pygame.draw.circle(s, (205, 215, 228), (18, 36), 4)
    pygame.draw.line(s, metal, (90, 58), (96, 39), 2)
    pygame.draw.circle(s, (205, 215, 228), (97, 36), 4)
    pygame.draw.ellipse(s, (195, 205, 219), (37, 2, 40, 42))
    pygame.draw.ellipse(s, (29, 38, 53), (43, 14, 29, 17))
    pygame.draw.arc(s, accent, (37, 2, 40, 42), 0.2, 2.8, 4)
    pygame.draw.circle(s, (255, 244, 205), (56, 91), 9)
    pygame.draw.circle(s, (255, 255, 235), (56, 91), 4)
    return s


def make_car(col):
    s = pygame.Surface((120, 96), pygame.SRCALPHA)
    dark = mix(col, (0, 0, 0), 0.45)
    light = mix(col, (255, 255, 255), 0.35)
    pygame.draw.rect(s, (18, 18, 22), (6, 70, 24, 26), border_radius=6)
    pygame.draw.rect(s, (18, 18, 22), (90, 70, 24, 26), border_radius=6)
    pygame.draw.rect(s, col, (4, 26, 112, 58), border_radius=14)
    pygame.draw.rect(s, dark, (4, 70, 112, 14), border_radius=7)
    pygame.draw.rect(s, mix(col, (0, 0, 0), 0.2), (20, 2, 80, 40), border_radius=12)
    pygame.draw.rect(s, (26, 34, 52), (27, 8, 66, 28), border_radius=8)
    pygame.draw.rect(s, (70, 100, 140), (31, 11, 26, 6), border_radius=3)
    for x in (9, 87):
        pygame.draw.rect(s, (255, 50, 50), (x, 44, 24, 11), border_radius=4)
        pygame.draw.rect(s, (255, 175, 150), (x + 3, 46, 8, 4), border_radius=2)
    pygame.draw.rect(s, (240, 240, 240), (46, 60, 28, 12), border_radius=2)
    pygame.draw.line(s, light, (14, 30), (106, 30), 2)
    return s


def make_rock():
    s = pygame.Surface((84, 66), pygame.SRCALPHA)
    pts = [(4, 60), (10, 34), (26, 12), (50, 4), (70, 16), (80, 40), (78, 60)]
    pygame.draw.polygon(s, (110, 108, 118), pts)
    pygame.draw.polygon(s, (82, 80, 92), [(8, 56), (40, 38), (78, 44), (78, 60), (4, 60)])
    pygame.draw.polygon(s, (152, 150, 162), [(14, 36), (28, 16), (50, 8), (46, 26), (24, 40)])
    pygame.draw.polygon(s, (60, 58, 68), pts, 2)
    return s


def make_cactus():
    s = pygame.Surface((64, 150), pygame.SRCALPHA)
    g, gl, gd = (46, 142, 72), (96, 190, 108), (28, 98, 50)
    pygame.draw.rect(s, g, (24, 6, 16, 142), border_radius=8)
    pygame.draw.rect(s, g, (4, 52, 22, 10), border_radius=5)
    pygame.draw.rect(s, g, (4, 34, 10, 28), border_radius=5)
    pygame.draw.rect(s, g, (38, 72, 22, 10), border_radius=5)
    pygame.draw.rect(s, g, (50, 54, 10, 28), border_radius=5)
    pygame.draw.rect(s, gl, (27, 10, 4, 130), border_radius=2)
    pygame.draw.rect(s, gd, (35, 10, 5, 136), border_radius=2)
    return s


def make_powerup(kind):
    """kind: 'shield' | 'magnet' | 'boost'"""
    s = pygame.Surface((64, 64), pygame.SRCALPHA)
    if kind == "shield":
        col = CYAN
        pygame.draw.circle(s, (*col, 180), (32, 32), 28)
        pygame.draw.circle(s, (255, 255, 255), (32, 32), 22, 3)
        pygame.draw.circle(s, col, (32, 32), 14)
    elif kind == "magnet":
        col = PURPLE
        pygame.draw.circle(s, (*col, 180), (32, 32), 28)
        pygame.draw.rect(s, (255, 255, 255), (18, 14, 10, 36), border_radius=4)
        pygame.draw.rect(s, (255, 255, 255), (36, 14, 10, 36), border_radius=4)
        pygame.draw.arc(s, (255, 255, 255), (14, 8, 36, 28), 0.2, math.pi - 0.2, 4)
    else:  # boost
        col = (80, 255, 120)
        pygame.draw.circle(s, (*col, 180), (32, 32), 28)
        pts = [(32, 10), (44, 28), (36, 28), (36, 52), (28, 52), (28, 28), (20, 28)]
        pygame.draw.polygon(s, (255, 255, 255), pts)
    return s

def text(s, fnt, col, pos, anchor="topleft", shade=True):
    img = fnt.render(s, True, col)
    r = img.get_rect(**{anchor: pos})
    if shade:
        sh = fnt.render(s, True, (0, 0, 0))
        canvas.blit(sh, (r.x + 2, r.y + 2))
    canvas.blit(img, r)


def ent(kind, lat, dz, k=1.0, **kw):
    d = dict(kind=kind, lat=lat, dz=dz, k=k, old=dz)
    d.update(kw)
    return d


# hit radii (tighter than original = harder)
HIT = {"rock": 0.13, "car": 0.20, "barrier": 0.24, "cone": 0.14, "coin": 0.16, "power": 0.18, "capsule": 0.21}



# ------------------------------------------------------------------ world / projection
def road_offset(distance):
    # Long, overlapping bends: broad left/right sweep, not a repetitive wiggle.
    d = distance
    return CURVE_PX * (0.62 * math.sin(d * 0.00031) +
                       0.27 * math.sin(d * 0.00073 + 1.35) +
                       0.11 * math.sin(d * 0.00121 + 2.4))

def road_elevation(distance):
    # Gentle crests and dips add a subtle roller-coaster road profile.
    d = distance
    return 24.0 * math.sin(d * 0.00043 + 0.5) + 8.0 * math.sin(d * 0.00105)

def project(lat, dz, curve=0.0, travel=0.0):
    depth = ZS / max(1.0, ZS + dz)
    depth = clamp(depth, 0.0, 1.35)
    bend = (road_offset(travel + dz) - road_offset(travel)) * depth
    crest = (road_elevation(travel + dz) - road_elevation(travel)) * depth * 0.32
    y = HORIZON + PH * depth + crest
    x = W / 2 + lat * ROAD_HALF * depth + bend
    return x, y, depth

def shadow(x, y, width, color=(36, 36, 44)):
    width = max(2, int(width))
    h = max(2, int(width * 0.22))
    surf = pygame.Surface((width, h), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, (*color, 115), (0, 0, width, h))
    canvas.blit(surf, (int(x - width / 2), int(y - h / 2)))

def blit_bottom(sprite, x, y, w, h):
    w, h = max(1, int(w)), max(1, int(h))
    img = pygame.transform.smoothscale(sprite, (w, h))
    canvas.blit(img, img.get_rect(midbottom=(int(x), int(y))))

# Quantized billboard scaling cache: avoids re-sampling the same sign every frame.
_SCALE_CACHE = {}
def cached_scale(sprite, w, h):
    w = max(4, int(round(float(w) / 4.0)) * 4)
    h = max(4, int(round(float(h) / 4.0)) * 4)
    key = (id(sprite), w, h)
    img = _SCALE_CACHE.get(key)
    if img is None:
        if len(_SCALE_CACHE) > 180:
            _SCALE_CACHE.clear()
        img = pygame.transform.smoothscale(sprite, (w, h))
        _SCALE_CACHE[key] = img
    return img

# One scanline per visible road row; perspective expands toward the player.
ROW = []
for _i in range(H - HORIZON):
    _u = (_i + 1) / PH
    _hw = ROAD_HALF * _u
    _rw = max(1.0, 18.0 * _u)
    _lw = max(0.5, 2.0 * _u)
    ROW.append((_i * 3.0, _u, _hw, _rw, _lw, False,
                SAND0, SAND1, ROAD0, ROAD1, RED, WHITE, (225, 210, 185)))

def make_background():
    # Premium dusk palette: charcoal sky, cold silver haze and red horizon.
    surf = pygame.Surface((W, H))
    for yy in range(H):
        t = yy / max(1, H - 1)
        col = mix((10, 13, 23), (76, 82, 99), min(1.0, t * 1.65)) if yy < HORIZON else mix((76, 82, 99), (23, 25, 33), min(1.0, (yy-HORIZON)/430))
        pygame.draw.line(surf, col, (0, yy), (W, yy))
    rng = random.Random(19)
    x = -4
    while x < W + 8:
        bw, bh = rng.randint(13,34), rng.randint(18,68)
        base = HORIZON + 5
        pygame.draw.rect(surf, (19,22,31), (x,base-bh,bw,bh))
        if bw > 20:
            pygame.draw.line(surf,(115,124,142),(x+3,base-bh),(x+bw-3,base-bh),1)
        for wx in range(x+4,x+bw-2,8):
            for wy in range(base-bh+7,base-3,11):
                if rng.random() < .28:
                    pygame.draw.rect(surf,(178,185,199),(wx,wy,2,3))
        x += bw + rng.randint(2,7)
    pygame.draw.circle(surf, (224,34,58), (W-82,HORIZON-42), 26)
    pygame.draw.circle(surf, (255,110,125), (W-82,HORIZON-42), 34, 2)
    return surf

def make_mountains():
    surf = pygame.Surface((W + 180, 230), pygame.SRCALPHA)
    pygame.draw.polygon(surf,(37,43,57),[(0,220),(80,100),(145,165),(230,52),(310,150),(390,85),(500,185),(590,72),(700,165),(790,95),(900,220)])
    pygame.draw.polygon(surf,(58,65,81),[(0,220),(140,150),(245,188),(365,115),(470,190),(610,125),(740,190),(900,145),(900,230)])
    pygame.draw.line(surf,(145,153,170),(230,52),(310,150),2)
    pygame.draw.line(surf,(145,153,170),(590,72),(700,165),2)
    return surf

BG = make_background()
MOUNT = make_mountains()
MH = MOUNT.get_height()
CACT = [make_cactus(), pygame.transform.flip(make_cactus(), True, False)]
CARS = [make_car((190, 45, 48)), make_car((45, 95, 175)),
        make_car((210, 175, 55)), make_car((65, 150, 95))]
ROCK = make_rock()
PWR_SHIELD = make_powerup("shield")
PWR_MAGNET = make_powerup("magnet")
PWR_BOOST = make_powerup("boost")
BIKE_S = make_bike()
BIKE_STREET = make_street_bike()
BIKE_TINTS = []
for _tint in ((70, 225, 255), (255, 75, 105), (170, 105, 255), (255, 205, 65)):
    _bike = BIKE_S.copy()
    _shade = pygame.Surface(_bike.get_size(), pygame.SRCALPHA)
    _shade.fill((*_tint, 255))
    _bike.blit(_shade, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    BIKE_TINTS.append(_bike)
GLOW = pygame.Surface((100, 34), pygame.SRCALPHA)
pygame.draw.ellipse(GLOW, (255, 130, 45, 55), (0, 0, 100, 34))
pygame.draw.ellipse(GLOW, (255, 210, 110, 90), (18, 8, 64, 18))
DIM = pygame.Surface((W, H), pygame.SRCALPHA)
DIM.fill((5, 7, 20, 175))
BOARD_SIGN = make_banner(420, 150, sub=True)
BOARD_GANTRY = make_banner(600, 112, sub=False)
HUD_BANNER = make_banner(170, 46, sub=False)
MENU_BANNER = make_banner(390, 150, sub=True)
SMALL_BANNER = make_banner(250, 70, sub=False)

def load_sign_font(size, role="title"):
    """Use Unicode-capable Windows fonts; legacy bundled fonts lack Arabic presentation glyphs."""
    candidates = ("Arial", "Tahoma") if role == "latin" else ("Tahoma", "Arial")
    for family in candidates:
        try:
            candidate = pygame.font.SysFont(family, size, bold=(role != "body"))
            if candidate:
                return candidate
        except Exception:
            pass
    return pygame.font.Font(None, size)


def make_neon_persian_label(value):
    """Render a crisp RTL Persian label once for reuse on distant neon signs."""
    import arabic_reshaper
    from bidi.algorithm import get_display
    shaped = get_display(arabic_reshaper.reshape(value))
    return load_sign_font(15, "body").render(shaped, True, (245, 248, 255))

NEON_PERSIAN_LABELS = {
    "SARA": make_neon_persian_label("\u0633\u0631\u0627\u06cc \u0627\u06cc\u0631\u0627\u0646\u06cc"),
    "AFSARIYEH": make_neon_persian_label("\u0633\u0647\u200c\u0631\u0627\u0647 \u0627\u0641\u0633\u0631\u06cc\u0647"),
}

def make_ad_board(title, subtitle, accent):
    # 2x artwork + proper RTL shaping keeps Persian lettering crisp at distance.
    import arabic_reshaper
    from bidi.algorithm import get_display
    scale = 2
    w, h = 1040, 340
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(s, (255, 255, 255), (0, 0, w, h), border_radius=28)
    pygame.draw.rect(s, accent, (8, 8, w-16, h-16), 6, border_radius=25)
    pygame.draw.rect(s, accent, (24, 22, w-48, 88), border_radius=15)
    def rtl(text, size, color):
        shaped = get_display(arabic_reshaper.reshape(text))
        f = load_sign_font(size, "title" if size >= 65 else "body")
        return f.render(shaped, True, color)
    t = rtl(title, 72, (255, 255, 255))
    s.blit(t, t.get_rect(center=(w//2, 66)))
    st = rtl(subtitle, 54, (190, 20, 45))
    s.blit(st, st.get_rect(center=(w//2, 190)))
    pygame.draw.line(s, accent, (130, 252), (w-130, 252), 6)
    en = "SARAYE IRANI  |  TEHRAN" if "\u0633\u0631\u0627\u06cc" in title else "AFSARIYEH CROSSROADS"
    foot = load_sign_font(25, "latin").render(en, True, (190, 20, 45))
    s.blit(foot, foot.get_rect(center=(w//2, 296)))
    return s

AD_BOARD = make_ad_board("\u0633\u0631\u0627\u06cc \u0627\u06cc\u0631\u0627\u0646\u06cc", "\u062a\u0647\u0631\u0627\u0646 | \u0633\u0647\u200c\u0631\u0627\u0647 \u0627\u0641\u0633\u0631\u06cc\u0647", (220, 26, 52))
AFSA_BOARD = make_ad_board("\u0633\u0647\u200c\u0631\u0627\u0647 \u0627\u0641\u0633\u0631\u06cc\u0647", "\u0645\u0633\u06cc\u0631 \u0627\u0635\u0644\u06cc | \u062a\u0647\u0631\u0627\u0646", (220, 26, 52))


def make_overhead_board(title, subtitle, accent, persian=False):
    """High-legibility overhead boards: one bold brand line, no tiny subtitle text."""
    surf = pygame.Surface((1600, 300), pygame.SRCALPHA)
    pygame.draw.rect(surf, (255, 255, 255), (0, 0, 1600, 300), border_radius=24)
    pygame.draw.rect(surf, (205, 20, 45), (6, 6, 1588, 288), 10, border_radius=22)
    pygame.draw.rect(surf, (205, 20, 45), (28, 28, 1544, 244), border_radius=16)
    if persian:
        import arabic_reshaper
        from bidi.algorithm import get_display
        display_title = get_display(arabic_reshaper.reshape(title))
        fnt = load_sign_font(164, "title")
    else:
        display_title = title
        fnt = pygame.font.SysFont("Arial", 164, bold=True)
    label = fnt.render(display_title, True, (255, 255, 255))
    # Fit the title once while retaining its aspect ratio and stroke clarity.
    if label.get_width() > 1460:
        ratio = 1460 / label.get_width()
        fnt = pygame.font.SysFont("Arial", max(64, int(164 * ratio)), bold=True) if not persian else load_sign_font(max(64, int(164 * ratio)), "title")
        label = fnt.render(display_title, True, (255, 255, 255))
    surf.blit(label, label.get_rect(center=(800, 150)))
    return surf


OVERHEAD_BOARDS = {
    "agent_a": make_overhead_board("AGENT ZARE", "CREATIVE HIGHWAY", (225, 28, 55)),
    "agent_b": make_overhead_board("AGENT ZARE", "FILM / DESIGN / TECHNOLOGY", (225, 28, 55)),
    "saray": make_overhead_board("\u0633\u0631\u0627\u06cc \u0627\u06cc\u0631\u0627\u0646\u06cc", "\u062a\u0647\u0631\u0627\u0646 | \u0633\u0647\u200c\u0631\u0627\u0647 \u0627\u0641\u0633\u0631\u06cc\u0647", (225, 28, 55), True),
    "aylin": make_overhead_board("AYLIN PICTURES Co.", "INDEPENDENT FILM & CREATIVE STUDIO", (225, 28, 55)),
}
OVERHEAD_SEQUENCE = ("agent_a", "agent_b", "saray", "aylin")


# Player-selectable setup: SPORT/STREET motorcycle, DESERT/CITY route, CLEAR/CLOUDY/RAIN.
SETTINGS = {"bike": 0, "route": 1, "weather": 0}
MENU_HITBOXES = {
    "bike": pygame.Rect(34, 350, 412, 58),
    "route": pygame.Rect(34, 420, 412, 58),
    "weather": pygame.Rect(34, 490, 412, 58),
}
PAUSE_HITBOXES = {
    "resume": pygame.Rect(70, 390, 340, 54),
    "restart": pygame.Rect(70, 460, 340, 54),
    "menu": pygame.Rect(70, 530, 340, 54),
}

def make_city_sky():
    surf = pygame.Surface((W, H))
    for yy in range(H):
        t = yy / max(1, H - 1)
        col = mix((30, 38, 54), (115, 123, 137), min(1.0, t * 1.6)) if yy < HORIZON else mix((75, 80, 91), (24, 27, 34), min(1.0, (yy-HORIZON)/430))
        pygame.draw.line(surf, col, (0, yy), (W, yy))
    rng = random.Random(41)
    x = -5
    while x < W + 10:
        bw, bh = rng.randint(22, 55), rng.randint(42, 125)
        base = HORIZON + 10
        pygame.draw.rect(surf, (25, 31, 43), (x, base-bh, bw, bh))
        pygame.draw.line(surf, (83, 94, 111), (x, base-bh), (x+bw, base-bh), 2)
        for wx in range(x+5, x+bw-3, 9):
            for wy in range(base-bh+9, base-5, 13):
                if rng.random() < .48:
                    pygame.draw.rect(surf, (192, 177, 139), (wx, wy, 3, 5))
        x += bw + rng.randint(3, 8)
    return surf

CITY_BG = make_city_sky()
# Reusable atmospheric layers for the gradual day/night cycle.
NIGHT_TINT = pygame.Surface((W, H), pygame.SRCALPHA)
NIGHT_STARS = []
MOON_SURFACE = pygame.Surface((34, 34), pygame.SRCALPHA)
pygame.draw.circle(MOON_SURFACE, (220, 229, 241, 255), (17, 17), 11)
pygame.draw.circle(MOON_SURFACE, (18, 27, 48, 255), (22, 13), 10)
_star_rng = random.Random(90210)
for _ in range(34):
    NIGHT_STARS.append((_star_rng.randrange(8, W-8), _star_rng.randrange(12, max(13, HORIZON-18)),
                        _star_rng.choice((1, 1, 2))))
CLOUD_LAYER = pygame.Surface((W, HORIZON+35), pygame.SRCALPHA)for _cx, _cy, _rx, _ry in [(45,48,62,19),(155,78,85,25),(290,42,75,22),(420,83,88,26)]:
    pygame.draw.ellipse(CLOUD_LAYER, (180,190,204,48), (_cx-_rx,_cy-_ry,_rx*2,_ry*2))
    pygame.draw.ellipse(CLOUD_LAYER, (205,211,220,25), (_cx-_rx//2,_cy-_ry-7,_rx,_ry*2))
RAIN_LAYER = pygame.Surface((W,H), pygame.SRCALPHA)

# --------------------------------------------------------------------- game
class Game:
    def __init__ (self, state="menu"):
        self.state = state
        self.lat = 0.0
        self.vx  = 0.0
        self.lean = 0.0
        self.suspension = 0.0
        self.speed = 11.0 if state == "menu" else 16.5
        self.travel = 0.0
        self.dist   = 0.0
        self.bonus  = 0
        self.coins  = 0
        self.combo  = 0
        self.combo_timer = 0
        self.lives  = 3 + shop_level("armor")
        self.curve  = 0.0
        self.ents   = []
        self.parts  = []
        self.t_row  = 55
        self.row_index = 0
        self.prev_free = {0, 1, 2}
        # Adaptive AI remembers recent lane occupancy (0=left, 1=center, 2=right).
        # A short EMA makes it respond to habits without permanently punishing a lane.
        self.lane_memory = [0.0, 0.0, 0.0]
        self.player_lane = 1
        self.last_player_lane = 1
        self.lane_switches = 0
        # Timed route events: meteor shower, nebula fog, and energy field.
        self.event_kind = None
        self.event_t = 0
        self.event_total = 0
        self.event_count = 0
        self.next_event_dist = 2350.0
        self.event_flash = 0
        self.acc_c, self.next_c = 0.0, 90
        self.acc_s, self.next_s = 0.0, 2400
        self.acc_g, self.next_g = 0.0, 6000
        self.gantry_index = 1
        self.acc_p, self.next_p = 0.0, 1800   # power-up spawn
        self.acc_capsule, self.next_capsule = 0.0, 5200
        self.side = -1
        self.shake = self.flash = self.over_t = 0
        self.shield_t = 0
        self.magnet_t = 0
        self.boost_t  = 0
        self.special_t = 0
        self.special_color_index = 0
        self.capsules = 0
        self.invuln   = 0          # short invulnerability after hit
        self.jump_z = 0.0
        self.jump_v = 0.0
        self.jump_cooldown = 0
        self.near_t = 0
        self.near_label = ""
        self.near_chain = 0
        self.near_chain_timer = 0
        self.jump_chain = 0
        self.jump_chain_timer = 0
        self.paused   = False
        self.profile_saved = False
        self.last_stage = 0
        if state == "play":
            PROFILE["runs"] += 1
            newly = evaluate_achievements()
            save_profile()
        self.bike_mode = SETTINGS["bike"]
        self.route_mode = SETTINGS["route"]
        self.weather_mode = SETTINGS["weather"]
        self.braking = False
        self.touch_brake = False
        self.touch_jump_pressed = False
        self.brake_glow = 0

        if self.route_mode == 0:
            for _ in range(28):
                self.spawn_cactus(random.uniform(40, FAR))
        self.ents.append(ent("sign", -1.25, 700, brand="agent"))
        self.ents.append(ent("sign", 1.25, 1120, brand="saray"))
        self.ents.append(ent("sign", -1.25, 1580, brand="afsa"))
        self.ents.append(ent("gantry", 0.0, 1900, brand=OVERHEAD_SEQUENCE[0]))

    @property
    def score(self):
        return int(self.dist / 85) + self.bonus

    @property
    def difficulty(self):
        """0 ÃƒÂ¢Ã¢â‚¬Â Ã¢â‚¬â„¢ 1 scaling factor based on score"""
        return min(1.65, self.score / 4200)

    @property
    def stage(self):
        return min(6, self.score // 950 + 1)

    def stage_name(self):
        return ("ROOKIE", "RACER", "VETERAN", "ELITE", "ACE", "LEGEND")[self.stage - 1]

    # ---------- spawning (harder patterns)
    def spawn_cactus(self, dz=FAR):
        side = random.choice((-1, 1))
        self.ents.append(ent("cactus", side * random.uniform(1.35, 3.1), dz,
                             var=random.randint(0, 1), sc=random.uniform(0.75, 1.35)))

    def spawn_row(self):
        diff = self.difficulty
        self.row_index += 1
        # Six sectors progressively unlock richer obstacle choreography.
        # Every fifth advanced row remains a deliberate recovery window.
        stage = self.stage
        breather = diff >= 0.32 and self.row_index % 5 == 0
        max_block = 1 if breather else (2 if stage < 3 else 3)
        # Four recurring pattern signatures prevent long runs from feeling alike:
        # traffic rush, cone slalom, barrier gate, and mixed double-beat.
        pattern_mode = (self.row_index + stage) % 4
        free = blocked = None
        for _ in range(16):
            k = 1 if breather else random.randint(1, max_block)
            # Adaptive targeting: lanes the rider has recently favored become
            # slightly more likely to receive pressure. Weighted sampling is
            # without replacement, so the pattern remains varied.
            weights = [1.0 + self.lane_memory[lane] * (1.25 + diff * 0.70)
                       + (0.18 if lane == self.player_lane else 0.0)
                       for lane in range(3)]
            ranked = sorted(range(3), key=lambda lane: random.expovariate(weights[lane]))
            blocked = set(ranked[:k])
            free = set(range(3)) - blocked
            reachable = free and any(abs(f - p) <= 1 for f in free for p in self.prev_free)
            # From Veteran onward, avoid repeating the exact same single safe lane.
            # The next opening must remain adjacent, so the route stays difficult but fair.
            lane_pressure = (diff >= 0.48 and len(free) == 1 and
                             len(self.prev_free) == 1 and free == self.prev_free)
            if reachable and not lane_pressure:
                break
        else:
            if diff >= 0.48 and len(self.prev_free) == 1:
                previous = next(iter(self.prev_free))
                alternatives = [lane for lane in range(3) if abs(lane-previous) == 1]
                keep = random.choice(alternatives) if alternatives else previous
            else:
                keep = min(self.prev_free) if self.prev_free else 1
            free = {keep}
            blocked = set(range(3)) - free

        self.prev_free = free

        # Stage-aware hazard profiles: each sector emphasizes a different
        # obstacle rhythm while retaining a mixture of cars, cones, barriers and rocks.
        for ln in blocked:
            roll = random.random()
            cone_bias = 0.22 if pattern_mode == 1 else 0.0
            barrier_bias = 0.22 if pattern_mode == 2 else 0.0
            cone_threshold = min(0.58, 0.10 + diff * 0.15 + cone_bias)
            barrier_threshold = min(0.82, 0.38 + diff * 0.22 + barrier_bias)
            if diff >= 0.18 and roll < cone_threshold:
                self.ents.append(ent("cone", LANE_LAT[ln], FAR * random.uniform(0.78, 0.90),
                                     var=random.randint(0, 2)))
            elif diff >= 0.28 and roll < barrier_threshold:
                self.ents.append(ent("barrier", LANE_LAT[ln], FAR * random.uniform(0.72, 0.86)))
            elif random.random() < min(0.99, 0.80 + diff * 0.14 + (0.08 if pattern_mode == 0 else 0.0)):
                oncoming = random.random() < min(0.78, 0.38 + diff * 0.25)
                # Traffic rush rows add a few more fast approaches in later sectors.
                k_speed = (random.uniform(1.24 + diff * 0.08, 1.52 + diff * 0.14)
                           if oncoming else random.uniform(0.68, 0.98 + diff * 0.08))
                self.ents.append(ent("car", LANE_LAT[ln], FAR * (0.65 if oncoming else 0.78),
                                     k=k_speed, var=random.randint(0, len(CARS)-1),
                                     oncoming=oncoming))
            else:
                self.ents.append(ent("rock", LANE_LAT[ln], FAR))

        # Advanced sectors add an offset hazard in a lane already marked blocked.
        # The chosen free lane stays clear through the whole sequence.
        # Late sectors occasionally add a staggered second hazard to a blocked lane.
        # Its offset is kept behind the lead obstacle, never in the selected safe lane.
        camping_pressure = max(self.lane_memory)
        combo_chance = min(0.66, max(0.0, (diff - 0.48) * 0.46))
        combo_chance *= 0.82 + min(0.42, camping_pressure * 0.42)
        if stage >= 4 and pattern_mode == 3:
            combo_chance = min(0.70, combo_chance * 1.18)
        if diff >= 0.68 and blocked and random.random() < combo_chance:
            # Staggered follow-up hazards create a second beat in the blocked lanes.
            # The selected safe lane remains clear, preserving a readable escape route.
            combo_lanes = sorted(blocked)
            if len(combo_lanes) > 1 and stage >= 5 and random.random() < (0.48 if stage == 5 else 0.58):
                combo_lanes = random.sample(combo_lanes, 2)
            else:
                combo_lanes = [random.choice(combo_lanes)]
            for combo_index, ln2 in enumerate(combo_lanes):
                combo_kind = random.choice(("cone", "barrier"))
                offset = random.uniform(72, 116) + combo_index * random.uniform(20, 34)
                if combo_kind == "cone":
                    self.ents.append(ent("cone", LANE_LAT[ln2], FAR - offset,
                                         var=random.randint(0, 2)))
                else:
                    self.ents.append(ent("barrier", LANE_LAT[ln2], FAR - offset))

        # tighter gap at higher difficulty
        base_gap = 36 - int(min(1.65, diff) * 15)
        if breather:
            base_gap += 7
        gap = random.randint(base_gap - 7, base_gap + 8)
        self.t_row = max(15, int(gap))

        # coins in free lane(s)
        ln = random.choice(sorted(free))
        mid = FAR - self.speed * self.t_row * 0.45
        for i in (-1, 0, 1):
            self.ents.append(ent("coin", LANE_LAT[ln], mid + i * 58, ph=random.random() * 6.28))
            # occasional second coin line in another free lane
        if len(free) > 1 and random.random() < 0.35:
            ln2 = random.choice([x for x in free if x != ln])
            for i in (-1, 0, 1):
                self.ents.append(ent("coin", LANE_LAT[ln2], mid + 90 + i * 55, ph=random.random() * 6.28))

    def spawn_power(self):
        kind = random.choice(["shield", "magnet", "boost"])
        lat = random.choice(LANE_LAT)
        self.ents.append(ent("power", lat, FAR * 0.9, ptype=kind))

    # ---------- effects
    def burst(self, x, y, n, colors, power=5.0):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            v = random.uniform(1, power)
            life = random.randint(18, 42)
            self.parts.append([x, y, math.cos(a) * v, math.sin(a) * v - 1.6,
                               life, life, random.choice(colors), random.randint(2, 5)])

    def hit(self):
        """Called when player collides with obstacle"""
        if self.shield_t > 0 or self.invuln > 0:
            return False
        self.lives -= 1
        sfx("hit", .85)
        self.invuln = 70
        self.shake = 18
        self.flash = 12
        self.suspension = max(self.suspension, 13.0)
        self.lean += -7.0 if self.lat >= 0 else 7.0
        px = W / 2 + self.lat * ROAD_HALF
        self.burst(px, PLAYER_Y - 40, 28, [(255, 150, 40), (255, 220, 80), (200, 200, 205)], 6)
        if self.lives <= 0:
            self.crash()
        return True

    def jump(self):
        # One responsive, readable jump; no accidental repeated mid-air jumps.
        if self.state == "play" and self.jump_z <= 0 and self.jump_cooldown <= 0:
            self.jump_v = 15.2
            sfx("jump", .8)
            self.jump_cooldown = 12
            px = W / 2 + self.lat * ROAD_HALF
            self.burst(px, PLAYER_Y - 5, 7, [SILVER, (255,255,255)], 2.5)
            return True
        return False

    def crash(self):
        global best
        self.state = "over"
        sfx("crash", .9)
        self.shake, self.flash, self.over_t = 26, 16, 0
        best = max(best, self.score)
        try:
            with open(BEST_FILE, "w") as f:
                f.write(str(best))
        except Exception:
            pass
        if not self.profile_saved:
            PROFILE["total_coins"] += self.coins
            PROFILE["total_capsules"] += self.capsules
            PROFILE["best_score"] = max(PROFILE["best_score"], self.score)
            entry = {"score": int(self.score), "coins": int(self.coins),
                     "date": time.strftime("%Y-%m-%d"), "medal": medal_for_score(self.score)}
            PROFILE.setdefault("top_scores", []).append(entry)
            PROFILE["top_scores"] = sorted(PROFILE["top_scores"],
                key=lambda item: int(item.get("score", 0)), reverse=True)[:10]
            newly = evaluate_achievements()
            daily_reward, season_reward = record_challenge_run(self.score, self.coins, self.capsules)
            self.profile_saved = True
            save_profile()
            if daily_reward or season_reward:
                self.near_t = 180
                self.near_label = ("DAILY + SEASON REWARD!" if daily_reward and season_reward
                                   else "DAILY MISSION COMPLETE!" if daily_reward
                                   else "SEASON REWARD UNLOCKED!")
                sfx("capsule", .85)
            if newly:
                self.near_t = 150
                self.near_label = "ACHIEVEMENT UNLOCKED!"
                sfx("capsule", .7)
        px = W / 2 + self.lat * ROAD_HALF
        self.burst(px, PLAYER_Y - 40, 55, [(255, 150, 40), (255, 220, 80), (200, 200, 205), (230, 60, 50)], 8)

    # ---------- update
    def update(self, keys, mdir):
        if self.paused:
            return

        st = self.state
        if st == "menu":
            self.speed = 11.0
        elif st == "play":
            base = 17.0 + self.score * 0.039
            if self.boost_t > 0:
                base *= (1.22 + shop_level("engine") * 0.035)
            if self.special_t > 0:
                base *= 1.30
            if self.event_kind == "nebula":
                base *= 0.94
            elif self.event_kind == "energy":
                base *= 1.07
            target_speed = min(base, 49.0)
            self.speed += (target_speed - self.speed) * (0.19 if self.braking else 0.10)
            if self.braking:
                self.speed = max(5.5, self.speed - 0.34)
                self.brake_glow = min(12, self.brake_glow + 2)
            else:
                self.brake_glow = max(0, self.brake_glow - 1)
        else:
            self.speed *= 0.93
            if self.speed < 0.04:
                self.speed = 0
            self.over_t += 1

        self.travel += self.speed
        if st == "play":
            self.dist += self.speed
            current_stage = self.stage
            if current_stage > self.last_stage:
                self.last_stage = current_stage
                if current_stage > 1:
                    stage_reward = 45 * current_stage
                    self.bonus += stage_reward
                    self.near_t = 125
                    self.near_label = f"SECTOR CLEAR  +{stage_reward}"
                    sfx("coin", .75)

            # Route events arrive at distance intervals, never back-to-back.
            if self.event_t > 0:
                self.event_t -= 1
                if self.event_t == 0:
                    event_reward = 260 + min(self.event_count, 4) * 35
                    self.bonus += event_reward
                    self.event_kind = None
                    self.event_flash = 100
                    self.near_t = 120
                    self.near_label = f"EVENT CLEARED  +{event_reward}"
                    sfx("power", .85)
            elif self.dist >= self.next_event_dist:
                self.event_kind = random.choice(("meteor", "nebula", "energy"))
                self.event_total = 540
                self.event_t = self.event_total
                self.event_count += 1
                self.next_event_dist = self.dist + random.uniform(3900.0, 5100.0)
                self.near_t = 145
                event_names = {"meteor": "METEOR SHOWER", "nebula": "NEBULA FOG", "energy": "ENERGY FIELD"}
                self.near_label = f"ROUTE EVENT  //  {event_names[self.event_kind]}"
                sfx("capsule", .55)
            if self.event_flash > 0:
                self.event_flash -= 1

        # more aggressive curves at higher difficulty
        amp = 0.75 + self.difficulty * 0.35
        self.curve = amp * 0.65 * math.sin(self.travel * 0.00048) + \
                     amp * 0.35 * math.sin(self.travel * 0.0014 + 1.3)

        if st == "play":
            if self.jump_cooldown > 0:
                self.jump_cooldown -= 1
            if self.jump_z > 0 or self.jump_v > 0:
                self.jump_z += self.jump_v
                self.jump_v -= 0.72
                if self.jump_z <= 0:
                    self.jump_z = 0
                    sfx("land", .65)
                    self.jump_v = 0
                    px = W / 2 + self.lat * ROAD_HALF
                    self.burst(px, PLAYER_Y - 4, 10, [SILVER, (115,125,142)], 2.8)
                    self.shake = max(self.shake, 2)
                    self.suspension = max(self.suspension, 8.0)
            if self.near_t > 0:
                self.near_t -= 1
            move = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - \
                   (keys[pygame.K_LEFT]  or keys[pygame.K_a]) + mdir
            move = clamp(move, -1, 1)

            self.braking = bool(self.touch_brake or keys[pygame.K_DOWN] or keys[pygame.K_s] or keys[pygame.K_LCTRL] or keys[pygame.K_RCTRL])
            # slightly heavier steering feel
            self.vx += move * (0.0072 + shop_level("control") * 0.0012)
            self.vx *= 0.82
            self.vx -= self.curve * self.speed * 0.00005
            self.lat += self.vx

            if abs(self.lat) > 0.86:
                self.lat = clamp(self.lat, -0.86, 0.86)
                self.vx *= 0.3

            # Learn the rider's recent lane preference. Fast decay lets the AI
            # adapt when the player changes strategy instead of locking onto old habits.
            self.player_lane = min(range(3), key=lambda lane: abs(self.lat - LANE_LAT[lane]))
            self.lane_memory = [value * 0.992 for value in self.lane_memory]
            self.lane_memory[self.player_lane] = min(1.0, self.lane_memory[self.player_lane] + 0.008)
            if self.player_lane != self.last_player_lane:
                self.lane_switches += 1
                self.last_player_lane = self.player_lane
            # Inertial rider lean and compact suspension response.
            lean_target = clamp(-self.vx * 760 - self.curve * 2.0, -18, 18)
            self.lean += (lean_target - self.lean) * 0.20
            self.suspension *= 0.78
            if self.suspension < 0.15:
                self.suspension = 0.0

            self.t_row -= 1
            if self.t_row <= 0:
                self.spawn_row()

            # Adaptive exhaust: warm idle, cyan nitro, and color-shifted capsule trail.
            if random.random() < (0.92 if self.boost_t > 0 or self.special_t > 0 else 0.68):
                px = W / 2 + self.lat * ROAD_HALF
                if self.special_t > 0:
                    exhaust_col = ((70,225,255),(255,75,105),(170,105,255),(255,205,65))[self.special_color_index]
                elif self.boost_t > 0:
                    exhaust_col = (75, 220, 255)
                elif self.braking:
                    exhaust_col = (255, 90, 55)
                else:
                    exhaust_col = (232, 196, 140)
                self.parts.append([px + random.uniform(-12, 12), PLAYER_Y - 3,
                                   random.uniform(-1.1, 1.1) - self.vx * 22,
                                   random.uniform(0.4, 2.0),
                                   20 if self.boost_t > 0 else 16, 16, exhaust_col,
                                   random.randint(3, 5) if self.boost_t > 0 else random.randint(2, 4)])

            # timers
            if self.shield_t > 0: self.shield_t -= 1
            if self.magnet_t > 0: self.magnet_t -= 1
            if self.boost_t  > 0: self.boost_t  -= 1
            if self.special_t > 0: self.special_t -= 1
            if self.invuln   > 0: self.invuln   -= 1
            if self.combo_timer > 0:
                self.combo_timer -= 1
            else:
                self.combo = 0
            if self.near_chain_timer > 0:
                self.near_chain_timer -= 1
            else:
                self.near_chain = 0
            if self.jump_chain_timer > 0:
                self.jump_chain_timer -= 1
            else:
                self.jump_chain = 0
                # scenery
        self.acc_c += self.speed
        if self.acc_c >= self.next_c:
            self.acc_c = 0
            self.next_c = random.randint(42, 105)
            if self.route_mode == 0:
                self.spawn_cactus()
                if random.random() < min(0.82, 0.66 + self.difficulty * 0.10):
                    self.spawn_cactus(FAR - random.uniform(0, 50))

        self.acc_s += self.speed
        if self.acc_s >= self.next_s:
            self.acc_s = 0
            self.next_s = random.randint(2000, 3000)
            self.side = -self.side
            self.ents.append(ent("sign", self.side * 1.25, FAR, brand=("saray", "afsa", "agent")[int(self.travel // 1800) % 3]))

        self.acc_g += self.speed
        if self.acc_g >= self.next_g:
            self.acc_g = 0
            self.next_g = random.randint(5500, 8000)
            brand = OVERHEAD_SEQUENCE[self.gantry_index % len(OVERHEAD_SEQUENCE)]
            self.ents.append(ent("gantry", 0.0, FAR, brand=brand))
            self.gantry_index += 1

        self.acc_p += self.speed
        if self.acc_p >= self.next_p and st == "play":
            self.acc_p = 0
            self.next_p = random.randint(1400, 2600)
            if random.random() < 0.7:
                self.spawn_power()
        self.acc_capsule += self.speed
        if self.acc_capsule >= self.next_capsule and st == "play":
            self.acc_capsule = 0
            self.next_capsule = random.randint(4300, 6800)
            lane = random.choice(LANE_LAT)
            self.ents.append(ent("capsule", lane, FAR * 0.92, ph=random.random() * math.tau))

        # move + collide
        keep = []
        for e in self.ents:
            e["old"] = e["dz"]
            e["dz"] -= self.speed * e["k"]

            # magnet pulls coins
            if st == "play" and self.magnet_t > 0 and e["kind"] == "coin" and e["dz"] < 280:
                e["lat"] += (self.lat - e["lat"]) * 0.12

            if st == "play" and e["kind"] in HIT and e["old"] >= -16 and e["dz"] <= 12:
                airborne_clear = e["kind"] in ("rock", "car", "cone") and self.jump_z > 43
                if e["kind"] == "barrier" and self.jump_z > 68:
                    airborne_clear = True
                if (airborne_clear and e["kind"] in ("rock", "car", "cone", "barrier")
                        and abs(e["lat"] - self.lat) < HIT[e["kind"]] + 0.18
                        and not e.get("jump_scored")):
                    self.jump_chain += 1
                    self.jump_chain_timer = 180
                    jump_points = 35 + min(self.jump_chain - 1, 5) * 15
                    self.bonus += jump_points
                    self.near_t = 62
                    self.near_label = f"PERFECT JUMP  x{self.jump_chain}  +{jump_points}"
                    sfx("near", min(1.0, 0.58 + self.jump_chain * 0.06))
                    px = W / 2 + self.lat * ROAD_HALF
                    self.burst(px, PLAYER_Y - 75, 12, [CYAN, (225, 250, 255), GOLD], 4.2)
                    e["jump_scored"] = True
                if not airborne_clear and abs(e["lat"] - self.lat) < HIT[e["kind"]] + 0.10:
                    if e["kind"] == "coin":
                        self.coins += 1
                        sfx("coin", .65)
                        self.combo += 1
                        self.combo_timer = 90
                        pts = 12 + min(self.combo, 12) * 3
                        self.bonus += pts
                        px = W / 2 + self.lat * ROAD_HALF
                        self.burst(px, PLAYER_Y - 55, 8, [GOLD, (255, 240, 150)], 3.5)
                        continue
                    elif e["kind"] == "capsule":
                        self.capsules += 1
                        self.special_color_index = (self.special_color_index + 1) % len(BIKE_TINTS)
                        self.special_t = 600
                        self.boost_t = max(self.boost_t, 420 + shop_level("engine") * 90)
                        self.shield_t = max(self.shield_t, 180)
                        sfx("capsule", .95)
                        px = W / 2 + self.lat * ROAD_HALF
                        self.burst(px, PLAYER_Y - 65, 34,
                                   [(70,225,255),(255,75,105),(170,105,255),(255,220,90)], 7)
                        self.near_t = 90
                        self.near_label = "NITRO CORE  //  OVERDRIVE!"
                        continue
                    elif e["kind"] == "power":
                        ptype = e.get("ptype", "shield")
                        sfx("power", .8)
                        if ptype == "shield":
                            self.shield_t = 360
                        elif ptype == "magnet":
                            self.magnet_t = 420
                        else:
                            self.boost_t = 280 + shop_level("engine") * 55
                        px = W / 2 + self.lat * ROAD_HALF
                        self.burst(px, PLAYER_Y - 50, 14, [CYAN, PURPLE, (100, 255, 140)], 4)
                        continue
                    else:
                        # obstacle
                        if self.hit():
                            # destroy the obstacle on hit so it doesn't multi-hit
                            continue
            if st == "play" and e["kind"] in ("rock", "car", "cone", "barrier") and e["old"] > -10 and e["dz"] <= -10:
                lateral_gap = abs(e["lat"] - self.lat)
                hazard_size = HIT[e["kind"]]
                if hazard_size + 0.10 < lateral_gap < hazard_size + 0.38 and not e.get("near_scored"):
                    self.near_chain += 1
                    self.near_chain_timer = 150
                    near_points = 20 + min(self.near_chain - 1, 5) * 10
                    self.bonus += near_points
                    self.near_t = 54
                    self.near_label = f"NEAR MISS  x{self.near_chain}  +{near_points}"
                    sfx("near", min(1.0, .55 + self.near_chain * .07))
                    e["near_scored"] = True
            if e["dz"] > -55:
                keep.append(e)
        self.ents = keep

        # particles
        for p in self.parts:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += 0.16
            p[4] -= 1
        self.parts = [p for p in self.parts if p[4] > 0]

        if self.shake > 0: self.shake -= 1
        if self.flash > 0: self.flash -= 1

    # ---------- drawing
    def draw_route_event(self):
        if not self.event_kind or self.event_t <= 0:
            return
        pulse = 0.72 + 0.28 * math.sin(self.travel * 0.045)
        if self.event_kind == "meteor":
            # Decorative meteor streaks stay in the sky/outer shoulders; they
            # never become collision hazards or obscure the tactical radar.
            for i in range(9):
                phase = (self.travel * (1.8 + (i % 3) * 0.42) + i * 137) % 560
                x = 24 + ((i * 67 + int(self.travel * 0.07)) % (W - 48))
                y = int(45 + phase * 0.46)
                length = 18 + (i % 4) * 7
                col = (int(95 + 120 * pulse), int(145 + 85 * pulse), 255)
                pygame.draw.line(canvas, col, (x, y), (x - length, y + length // 2), 2 if i % 3 == 0 else 1)
                pygame.draw.circle(canvas, (220, 245, 255), (x, y), 2)
        elif self.event_kind == "nebula":
            EVENT_OVERLAY.fill((85, 125, 175, 34))
            canvas.blit(EVENT_OVERLAY, (0, 0))
            for i in range(5):
                yy = 275 + i * 76 + int(math.sin(self.travel * 0.012 + i) * 12)
                alpha = int(12 + 12 * pulse)
                NEBULA_BAND.fill((125, 165, 210, alpha))
                canvas.blit(NEBULA_BAND, (0, yy))
        elif self.event_kind == "energy":
            col = (70, 225, 255)
            for side in (-1, 1):
                for j in range(5):
                    yy = 285 + ((j * 93 + int(self.travel * 2.1)) % 390)
                    xx = int(W / 2 + side * (112 + 12 * math.sin(self.travel * 0.025 + j)))
                    pygame.draw.line(canvas, (35, 135, 205), (xx, yy), (xx + side * 18, yy - 25), 2)
                    pygame.draw.circle(canvas, col, (xx, yy), 3 if j % 2 == 0 else 2)
            pygame.draw.rect(canvas, (35, 155, 205), (8, HORIZON + 8, W - 16, H - HORIZON - 16), 1, border_radius=14)

    def draw_sector_atmosphere(self):
        # A restrained horizon haze shifts with each career sector; road and HUD stay crisp.
        if self.state not in ("play", "over"):
            return
        accent = SECTOR_ACCENTS[self.stage - 1]
        pulse = 0.88 + 0.12 * math.sin(self.travel * 0.018)
        SECTOR_HAZE.fill((0, 0, 0, 0))
        for band in range(6):
            alpha = int((3 + band * 2) * pulse)
            pygame.draw.rect(SECTOR_HAZE, (*accent, alpha), (0, band * 20, W, 20))
        canvas.blit(SECTOR_HAZE, (0, HORIZON - 120))
        # Fine horizon rails reinforce the current sector color without obscuring scenery.
        pygame.draw.line(canvas, tuple(int(c * 0.55) for c in accent),
                         (18, HORIZON - 2), (W - 18, HORIZON - 2), 1)

    def draw_road(self):
        t = self.travel
        sector_accent = SECTOR_ACCENTS[self.stage - 1]
        fill = canvas.fill
        for i, (zm1, u2, hw, rw, lw, uns, sand0, sand1, road0, road1, red, white, line) in enumerate(ROW):
            y = HORIZON + i
            cx = W / 2 + (road_offset(t + zm1) - road_offset(t)) * u2
            if uns:
                fill(sand0, (0, y, W, 1))
                fill(red, (int(cx - hw - rw), y, int(2 * (hw + rw)) + 2, 1))
                fill(road0, (int(cx - hw), y, int(2 * hw) + 1, 1))
                continue
            seg = int((t + zm1) // 55)
            odd = seg & 1
            fill(sand1 if (seg // 4) & 1 else sand0, (0, y, W, 1))
            if i % 5 == 0 and u2 > 0.20:
                grit = (112, 105, 99) if odd else (126, 119, 108)
                gx = int(cx - hw - rw * 0.65)
                gx2 = int(cx + hw + rw * 0.65)
                pygame.draw.line(canvas, grit, (gx, y), (gx + max(1,int(2*u2)), y), 1)
                pygame.draw.line(canvas, grit, (gx2, y), (gx2 + max(1,int(2*u2)), y), 1)
            fill(red if odd else white, (int(cx - hw - rw), y, int(2 * (hw + rw)) + 2, 1))
            fill(road1 if odd else road0, (int(cx - hw), y, int(2 * hw) + 1, 1))
            if not odd:
                lwi = max(1, int(2 * lw) + 1)
                for k in (-1, 1):
                    lane_x = int(cx + k * hw / 3 - lw)
                    fill(line, (lane_x, y, lwi, 1))
                    # Short silver glints make lane paint catch headlights at intervals.
                    if i % 12 in (0, 1) and u2 > 0.24:
                        glint_w = max(1, int(lwi * 0.72))
                        fill((184, 198, 218), (lane_x, y, glint_w, 1))
            # Fine asphalt aggregate: deterministic micro-specks, no per-frame RNG.
            if i % 7 == 0 and hw > 24:
                seed = (i * 92821 + seg * 68917) & 0x7fffffff
                for n in range(3):
                    seed = (seed * 1103515245 + 12345) & 0x7fffffff
                    px = int(cx - hw * 0.88 + (seed % 10000) * (hw * 1.76 / 10000))
                    shade = 48 + ((seed >> 9) % 23)
                    pygame.draw.rect(canvas, (shade, shade + 1, shade + 4),
                                     (px, y, max(1, int(u2 * 1.4)), 1))
            # Subtle longitudinal tire-wear tracks add asphalt depth without visual noise.
            if i % 3 == 0 and hw > 70:
                wear_w = max(1, int(u2 * 2.2))
                wear_col = (48, 51, 58) if self.weather_mode != 2 else (54, 65, 77)
                for track in (-1, 1):
                    tx = int(cx + track * hw * 0.29)
                    fill(wear_col, (tx, y, wear_w, 1))
            # Small deterministic shoulder stones create a gravel transition at the road edge.
            if i % 9 == 0 and hw > 30:
                seed_g = (i * 6151 + seg * 17431) & 0x7fffffff
                for side in (-1, 1):
                    seed_g = (seed_g * 1664525 + 1013904223) & 0x7fffffff
                    stone_x = int(cx + side * (hw + rw * (0.18 + (seed_g % 100) / 180)))
                    stone_w = max(1, int(u2 * (1 + (seed_g % 3))))
                    stone_c = (112, 104, 91) if seed_g & 1 else (137, 128, 111)
                    fill(stone_c, (stone_x, y, stone_w, 1))
            if self.difficulty > 0.22 and i % 4 == 0 and hw > 38:
                pulse = 0.72 + 0.28 * math.sin(self.travel * 0.035 + i * 0.11)
                heat = clamp((self.difficulty - 0.22) / 1.28, 0, 1)
                edge_strength = (0.58 + 0.42 * heat) * pulse
                edge_col = tuple(int(c * edge_strength) for c in sector_accent)
                pygame.draw.line(canvas, edge_col, (int(cx-hw), y), (int(cx-hw), y), max(1, int(1+u2*2)))
                pygame.draw.line(canvas, edge_col, (int(cx+hw), y), (int(cx+hw), y), max(1, int(1+u2*2)))

            # Thin reflective edge studs improve lane definition at speed.
            if i % 3 == 0 and hw > 35:
                stud = max(1, int(u2 * 2.0))
                for edge_sign in (-1, 1):
                    ex = int(cx + edge_sign * (hw - max(1, 2 * u2)))
                    fill((154, 160, 171) if odd else (112, 119, 132),
                         (ex, y, stud, 1))
            # Wet asphalt catches restrained silver-blue reflections in rainy mode.
            if self.weather_mode == 2 and i % 11 == 0 and hw > 42:
                streak_w = max(2, int(hw * 0.13))
                streak_x = int(cx - streak_w / 2 + math.sin(i * 0.17 + t * 0.01) * hw * 0.24)
                fill((58, 72, 88), (streak_x, y, streak_w, 1))
                # Broken silver-blue highlights mimic wet asphalt without obscuring lane cues.
                glint_w = max(2, int(hw * (0.07 + 0.025 * (1 + math.sin(i * 0.31 + t * 0.018)))))
                glint_x = int(cx + math.sin(i * 0.23 - t * 0.014) * hw * 0.34)
                fill((83, 101, 119), (glint_x, y, glint_w, 1))

    def draw_gantry_pass_lighting(self):
        # A restrained warm sweep appears on the asphalt as an overhead gantry passes.
        if self.state != "play":
            return
        nearest = None
        for e in self.ents:
            if e.get("kind") == "gantry" and -12 <= e["dz"] <= 300:
                if nearest is None or abs(e["dz"] - 42) < abs(nearest["dz"] - 42):
                    nearest = e
        if nearest is None:
            return
        dz = nearest["dz"]
        envelope = max(0.0, 1.0 - abs(dz - 42) / 270.0)
        pulse = 0.82 + 0.18 * math.sin(self.travel * 0.045)
        strength = envelope * pulse
        if strength <= 0.02:
            return
        cx, py, depth = project(0.0, dz, self.curve, self.travel)
        half = ROAD_HALF * depth * 0.91
        y = int(py + max(2, 9 * depth))
        x1, x2 = int(cx - half), int(cx + half)
        warm = (int(74 + 112 * strength), int(65 + 91 * strength), int(48 + 52 * strength))
        pygame.draw.line(canvas, warm, (x1, y), (x2, y), max(1, int(2 + 4 * depth)))
        # Broken highlights echo the gantry's four downlights without washing out the road.
        for frac in (0.18, 0.38, 0.62, 0.82):
            lx = int(x1 + (x2 - x1) * frac)
            radius = max(1, int(2 + 3 * depth * strength))
            pygame.draw.circle(canvas, (int(105 + 120*strength), int(92 + 105*strength),
                                         int(66 + 82*strength)), (lx, y), radius)

    def draw_guardrails(self):
        # Perspective rails follow the road spline; posts are sparse to keep FPS stable.
        sector_accent = SECTOR_ACCENTS[self.stage - 1]
        phase = self.travel % 190
        for side in (-1, 1):
            pts = []
            for i in range(10):
                dz = 45 + i * 185 - phase
                x, y, depth = project(side * 1.10, dz, self.curve, self.travel)
                if depth < 0.035 or depth > 1.18:
                    continue
                scale = max(0.035, depth)
                pts.append((dz, x, y, scale))
            pts.sort(reverse=True)
            for j in range(len(pts) - 1):
                _, x1, y1, d1 = pts[j]
                _, x2, y2, d2 = pts[j + 1]
                top1, top2 = y1 - 25*d1, y2 - 25*d2
                # dark rail body with a narrow metallic highlight
                pygame.draw.line(canvas, (35, 40, 50),
                                 (int(x1), int(top1)), (int(x2), int(top2)), max(2, int(7*min(d1,d2))))
                pygame.draw.line(canvas, (170, 181, 197),
                                 (int(x1), int(top1-1)), (int(x2), int(top2-1)), max(1, int(2*min(d1,d2))))
            for _, x, y, depth in pts:
                post_h = max(2, int(25 * depth))
                post_w = max(1, int(3 * depth))
                pygame.draw.line(canvas, (72, 81, 96), (int(x), int(y)),
                                 (int(x), int(y-post_h)), post_w+1)
                pygame.draw.line(canvas, (190, 199, 211), (int(x), int(y)),
                                 (int(x), int(y-post_h)), post_w)
                # Alternating reflective guardrail studs remain visible in rain and at night.
                stud_y = int(y - post_h * 0.72)
                stud_w = max(2, int(7 * depth))
                stud_h = max(2, int(4 * depth))
                stud_col = sector_accent if int((self.travel + y) // 150) % 2 else (224, 229, 235)
                pygame.draw.rect(canvas, stud_col, (int(x - stud_w/2), stud_y, stud_w, stud_h),
                                 border_radius=max(1, int(depth)))

            # Chevron warning boards sit outside the rail and follow the road's bend.
            for j in range(2):
                dz = 310 + j * 560 - (self.travel % 1120)
                sx, sy, sd = project(side * 1.32, dz, self.curve, self.travel)
                if sd < 0.14 or sd > 0.95 or sx < -45 or sx > W + 45:
                    continue
                bw, bh = max(5, int(34 * sd)), max(5, int(24 * sd))
                board = pygame.Rect(int(sx - bw/2), int(sy - 48*sd - bh), bw, bh)
                pygame.draw.rect(canvas, (30, 35, 44), board, border_radius=max(1, int(3*sd)))
                pygame.draw.rect(canvas, sector_accent, board, max(1, int(2*sd)),
                                 border_radius=max(1, int(3*sd)))
                # Arrow direction anticipates the curve instead of remaining decorative.
                direction = -1 if self.curve > 0 else 1
                cy = board.centery
                points = [(board.centerx - direction*bw*.22, cy - bh*.30),
                          (board.centerx + direction*bw*.12, cy),
                          (board.centerx - direction*bw*.22, cy + bh*.30)]
                pygame.draw.lines(canvas, (255, 238, 190), False,
                                  [(int(px), int(py)) for px, py in points], max(1, int(2*sd)))

    def draw_roadside_lights(self):        # Repeating silver pylons create depth cues and a signature night-race look.
        phase = self.travel % 170
        for side in (-1, 1):
            for i in range(7):
                dz = 28 + i * 170 - phase
                x, y, depth = project(side * 1.18, dz, self.curve, self.travel)
                if depth < 0.08 or depth > 1.15 or x < -25 or x > W + 25:
                    continue
                h = max(3, int(58 * depth))
                thick = max(1, int(4 * depth))
                top = int(y - h)
                pygame.draw.line(canvas, (72,80,96), (int(x),int(y)), (int(x),top), thick + 2)
                pygame.draw.line(canvas, (190,199,213), (int(x),int(y)), (int(x),top), thick)
                cap = max(2, int(5 * depth))
                # Alternate red, amber and cyan lamps; cache each tiny glow surface.
                glow_r = max(3, cap * 3)
                lamp_style = (int((self.travel + i * 170) // 510) + (1 if side > 0 else 0)) % 3
                lamp_col = SECTOR_ACCENTS[self.stage - 1]
                glow_outer = tuple(int(c * 0.52) for c in lamp_col)
                glow_inner = tuple(int(c * 0.78) for c in lamp_col)
                lamp_core = tuple(min(255, int(c * 1.18 + 28)) for c in lamp_col)
                cache_key = (glow_r, self.stage)
                lamp_glow = LAMP_GLOW_CACHE.get(cache_key)
                if lamp_glow is None:
                    lamp_glow = pygame.Surface((glow_r * 2 + 2, glow_r * 2 + 2), pygame.SRCALPHA)
                    pygame.draw.circle(lamp_glow, (*glow_outer, 24), (glow_r + 1, glow_r + 1), glow_r)
                    pygame.draw.circle(lamp_glow, (*glow_inner, 48), (glow_r + 1, glow_r + 1), max(2, cap * 2))
                    LAMP_GLOW_CACHE[cache_key] = lamp_glow
                canvas.blit(lamp_glow, (int(x) - glow_r - 1, top - glow_r - 1))
                pygame.draw.circle(canvas, lamp_col, (int(x), top), cap)
                pygame.draw.circle(canvas, lamp_core, (int(x), top), max(1, cap // 2))
                if depth > 0.35:
                    pygame.draw.line(canvas, (125,135,154), (int(x),top+int(h*.35)), (int(x),top+int(h*.62)), max(1,thick//2))

    def draw_city_skyline(self):
        # Two pre-rendered parallax layers create a denser city without per-frame allocation.
        if self.route_mode != 1:
            return
        far_offset = int(self.travel * 0.012) % CITY_SKYLINE_FAR.get_width()
        far_y = HORIZON - 165
        canvas.blit(CITY_SKYLINE_FAR, (-far_offset, far_y))
        canvas.blit(CITY_SKYLINE_FAR, (CITY_SKYLINE_FAR.get_width()-far_offset, far_y))
        near_offset = int(self.travel * 0.026) % CITY_SKYLINE_NEAR.get_width()
        near_y = HORIZON - 132
        canvas.blit(CITY_SKYLINE_NEAR, (-near_offset, near_y))
        canvas.blit(CITY_SKYLINE_NEAR, (CITY_SKYLINE_NEAR.get_width()-near_offset, near_y))

    def draw_city_scenery(self):
        # Lightweight parallax street furniture: lamp posts and traffic signals.
        phase = self.travel % 250
        for side in (-1, 1):
            for i in range(6):
                dz = 35 + i * 245 - phase
                x, y, depth = project(side * 1.34, dz, self.curve, self.travel)
                if depth < 0.075 or depth > 1.2 or x < -55 or x > W + 55:
                    continue
                h = max(5, int(112 * depth))
                pole_w = max(1, int(4 * depth))
                top = int(y - h)
                pygame.draw.line(canvas, (38, 46, 59), (int(x), int(y)), (int(x), top), pole_w + 2)
                pygame.draw.line(canvas, (139, 151, 169), (int(x), int(y)), (int(x), top), pole_w)
                # Warm sodium lamp with subtle deterministic flicker (no random calls).
                lamp_r = max(2, int(5 * depth))
                pulse = 0.88 + 0.12 * math.sin(self.travel * 0.035 + i * 1.7 + side)
                warm = (255, int(158 + 20 * pulse), int(72 + 19 * pulse))
                core = (255, int(215 + 20 * pulse), int(165 + 25 * pulse))
                pygame.draw.circle(canvas, warm, (int(x), top), lamp_r + max(1, lamp_r))
                pygame.draw.circle(canvas, core, (int(x), top), lamp_r)
                pygame.draw.line(canvas, (92, 104, 123),
                                 (int(x), top + int(h * .34)), (int(x), top + int(h * .55)),
                                 max(1, int(2 * depth)))
            # One compact traffic signal per side, cycling through a fixed city rhythm.
            dz = 520 + (side * 75) - (self.travel % 1180)
            x, y, depth = project(side * 1.48, dz, self.curve, self.travel)
            if 0.16 < depth < 1.1 and -35 < x < W + 35:
                unit_w = max(4, int(17 * depth))
                unit_h = max(10, int(48 * depth))
                top = int(y - 132 * depth)
                housing = pygame.Rect(int(x - unit_w / 2), top, unit_w, unit_h)
                pygame.draw.rect(canvas, (22, 27, 36), housing, border_radius=max(2, int(3 * depth)))
                pygame.draw.rect(canvas, (115, 127, 145), housing, max(1, int(depth)), border_radius=max(2, int(3 * depth)))
                rr = max(1, int(4 * depth))
                for j, col in enumerate(((235, 48, 55), (245, 184, 60), (65, 205, 115))):
                    cy = top + int((j + .5) * unit_h / 3)
                    pygame.draw.circle(canvas, col, (int(x), cy), rr)
                pygame.draw.line(canvas, (80, 91, 108), (int(x), top + unit_h),
                                 (int(x), int(y)), max(1, int(3 * depth)))

    def draw_city_kiosks(self):
        # Small Persian roadside kiosks with illuminated awnings and readable silhouettes.
        if self.route_mode != 1:
            return
        phase = self.travel % 1450
        cycle = (self.travel % 9000.0) / 9000.0
        night_factor = 0.5 - 0.5 * math.cos(cycle * math.tau)
        for side in (-1, 1):
            for i in range(3):
                dz = 380 + i * 720 - phase
                x, y, depth = project(side * 1.58, dz, self.curve, self.travel)
                if depth < 0.13 or depth > 0.82 or x < -100 or x > W + 100:
                    continue
                w, h = max(12, int(108*depth)), max(10, int(76*depth))
                body = pygame.Rect(int(x-w/2), int(y-h), w, h)
                pygame.draw.rect(canvas, (24,29,38), body, border_radius=max(2,int(4*depth)))
                pygame.draw.rect(canvas, (155,164,177), body, max(1,int(2*depth)), border_radius=max(2,int(4*depth)))
                # High-contrast fascia makes each roadside kiosk readable at distance.
                fascia = pygame.Rect(body.x+max(1,int(4*depth)), body.y+max(2,int(3*depth)),
                                     max(6,w-max(8,int(8*depth))), max(4,int(14*depth)))
                pygame.draw.rect(canvas, (246,239,220), fascia, border_radius=max(1,int(2*depth)))
                pygame.draw.rect(canvas, (190,25,48), fascia, max(1,int(depth*1.5)), border_radius=max(1,int(2*depth)))
                if depth > 0.34:
                    text("KIOSK", F_XS, (145,20,38), (fascia.centerx, fascia.centery), "center", shade=False)
                awn = pygame.Rect(body.x-2, body.y, w+4, max(3,int(15*depth)))
                pygame.draw.rect(canvas, (185,25,48), awn, border_radius=max(1,int(2*depth)))
                for stripe in range(1,5):
                    sx = body.x + stripe*w//5
                    pygame.draw.line(canvas, (245,225,205), (sx,awn.y), (sx,awn.bottom), max(1,int(depth*2)))
                win = pygame.Rect(body.x+max(2,int(7*depth)), body.y+max(4,int(20*depth)), max(3,int(w*.55)), max(3,int(h*.40)))
                pygame.draw.rect(canvas, (245,192,112), win)
                pygame.draw.rect(canvas, (255,229,177), win, 1)
                if depth > 0.22:
                    # Window mullion and diagonal glass highlight.
                    pygame.draw.line(canvas, (110,88,69), (win.centerx,win.y), (win.centerx,win.bottom), max(1,int(depth*1.5)))
                    pygame.draw.line(canvas, (255,244,210), (win.x+1,win.y+1),
                                     (win.right-1,win.y+max(1,int(win.h*.28))), max(1,int(depth)))
                    # Warm reflection pools onto the roadside surface.
                    rw = max(3,int(w*.72))
                    pygame.draw.ellipse(canvas, (76,57,39), (int(x-rw/2),int(y+1),rw,max(2,int(7*depth))))
                    pygame.draw.ellipse(canvas, (116,82,48), (int(x-rw*.28),int(y+2),max(2,int(rw*.56)),max(1,int(3*depth))))
                door = pygame.Rect(body.right-max(5,int(20*depth)), body.y+max(5,int(25*depth)), max(3,int(15*depth)), max(4,int(45*depth)))
                pygame.draw.rect(canvas, (64,76,91), door)
                pygame.draw.circle(canvas, (255,216,150), (win.centerx,win.centery), max(1,int(3*depth)))
                # warm spill below the kiosk counter
                pygame.draw.line(canvas, (255,185,105), (body.x,body.bottom), (body.right,body.bottom), max(1,int(3*depth)))
                # A restrained red neon underglow pulses with the city night cycle.
                if depth > 0.30 and night_factor > 0.22:
                    pulse = 0.72 + 0.28 * math.sin(self.travel * 0.026 + side + i)
                    strength = min(1.0, (night_factor - 0.22) / 0.50)
                    neon = (int((115 + 100*pulse)*strength), int((12 + 13*pulse)*strength),
                            int((24 + 28*pulse)*strength))
                    pygame.draw.line(canvas, neon, (body.x+2, awn.bottom),
                                     (body.right-2, awn.bottom), max(1, int(2*depth)))

    def draw_city_fog(self):
        # Layered distance haze, subtle and performance-friendly.
        if self.route_mode != 1:
            return
        haze = pygame.Surface((W, H), pygame.SRCALPHA)
        for j, (yy, alpha, col) in enumerate(((HORIZON-8, 30, (150,175,198)), (HORIZON+22, 22, (125,150,176)), (HORIZON+65, 13, (105,125,150)))):
            pygame.draw.rect(haze, (*col, alpha), (0, yy, W, 105-j*12))
        # Slight headlamp bloom in the forward road perspective.
        cx = int(W/2 + self.lat * ROAD_HALF * .45)
        pygame.draw.ellipse(haze, (185,210,238,13), (cx-150, HORIZON+90, 300, 230))
        canvas.blit(haze, (0,0))

    def draw_ambient_traffic(self):
        # Distant parallel-city traffic: deterministic parallax, never collides
        # with gameplay entities and allocates no per-frame surfaces.
        phase = self.travel * 0.72
        traffic = (
            (-1.52, 280, 0), (1.58, 610, 1),
            (-1.66, 980, 2), (1.48, 1320, 0),
            (-1.48, 1680, 1), (1.62, 2050, 2),
        )
        for lat, base, variant in traffic:
            dz = base - (phase % 2380)
            if dz < 80:
                dz += 2380
            x, y, depth = project(lat, dz, self.curve, self.travel)
            if depth < 0.035 or depth > 0.72 or x < -45 or x > W + 45:
                continue
            scale = max(0.035, depth)
            cw = max(4, int((25 + variant * 3) * scale))
            ch = max(3, int(13 * scale))
            body_y = int(y - ch * 0.45)
            body = pygame.Rect(int(x - cw / 2), body_y, cw, ch)
            shade = ((43, 53, 69), (74, 80, 91), (89, 39, 48))[variant]
            pygame.draw.rect(canvas, shade, body, border_radius=max(1, int(3 * scale)))
            pygame.draw.rect(canvas, (135, 148, 166),
                             (body.x + max(1, cw // 5), body.y + 1,
                              max(2, cw * 3 // 5), max(1, ch // 3)),
                             border_radius=max(1, int(2 * scale)))
            lamp = max(1, int(2.2 * scale))
            # Headlights face the camera; tail lamps on the opposite flow.
            if lat < 0:
                # Layered warm headlamp bloom; radii scale with perspective.
                for dx in (-cw * .31, cw * .31):
                    lx, ly = int(x + dx), int(body_y + ch * .58)
                    pygame.draw.circle(canvas, (105, 91, 66), (lx, ly), max(2, lamp * 4))
                    pygame.draw.circle(canvas, (220, 183, 123), (lx, ly), max(2, lamp * 2))
                    pygame.draw.circle(canvas, (255, 220, 160), (lx, ly), lamp + 2)
                    pygame.draw.circle(canvas, (255, 250, 225), (lx, ly), lamp)
                # Short paired beam glints, restrained at long distance.
                if scale > 0.16:
                    beam_len = max(2, int(18 * scale))
                    pygame.draw.line(canvas, (108, 100, 80),
                                     (int(x-cw*.31), body_y+ch), (int(x-cw*.42), body_y+ch+beam_len), 1)
                    pygame.draw.line(canvas, (108, 100, 80),
                                     (int(x+cw*.31), body_y+ch), (int(x+cw*.42), body_y+ch+beam_len), 1)
            else:
                # Red tail lamps with a subtle halo for stronger night readability.
                for dx in (-cw * .31, cw * .31):
                    tx, ty = int(x + dx), int(body_y + ch * .58)
                    pygame.draw.circle(canvas, (92, 30, 39), (tx, ty), max(2, lamp * 3))
                    pygame.draw.circle(canvas, (235, 42, 55), (tx, ty), lamp)
                    pygame.draw.circle(canvas, (255, 116, 112), (tx, ty), max(1, lamp // 2))
            if self.weather_mode == 2:
                # Thin, broken silver-blue road glints beneath each distant vehicle.
                rw = max(3, int(cw * 1.8))
                ry = int(y + 2 * scale)
                pygame.draw.line(canvas, (78, 111, 139),
                                 (int(x - rw / 2), ry), (int(x + rw / 2), ry),
                                 max(1, int(2 * scale)))
                pygame.draw.line(canvas, (137, 157, 174),
                                 (int(x - rw * .22), ry + max(1, int(2 * scale))),
                                 (int(x + rw * .22), ry + max(1, int(2 * scale))), 1)

    def draw_ent(self, e):
        k = e["kind"]
        x, gy, s = project(e["lat"], e["dz"], self.curve, self.travel)
        if s <= 0.02 or s > 2.5:
            return

        if k == "cactus":
            w, h = 64 * s * e["sc"] * 0.95, 150 * s * e["sc"] * 0.95
            shadow(x, gy, w * 0.9, (176, 124, 76))
            blit_bottom(CACT[e["var"]], x, gy, w, h)

        elif k == "rock":
            w = 0.30 * ROAD_HALF * s
            shadow(x, gy, w * 1.1, (36, 36, 44))
            blit_bottom(ROCK, x, gy, w, w * 66 / 84)

        elif k == "cone":
            cw = max(4, int(0.22 * ROAD_HALF * s))
            ch = max(6, int(0.36 * ROAD_HALF * s))
            shadow(x, gy, cw * 1.55, (48, 39, 35))
            base = pygame.Rect(int(x - cw * 0.78), int(gy - max(2, 3*s)),
                               max(4, int(cw * 1.56)), max(2, int(5*s)))
            pygame.draw.rect(canvas, (42, 47, 57), base, border_radius=max(1, int(2*s)))
            tip = (int(x), int(gy - ch))
            left = (int(x - cw * 0.52), int(gy - ch * 0.12))
            right = (int(x + cw * 0.52), int(gy - ch * 0.12))
            pygame.draw.polygon(canvas, (235, 82, 42), (tip, left, right))
            band_y = int(gy - ch * 0.42)
            band_half = max(1, int(cw * 0.29))
            pygame.draw.polygon(canvas, (245, 239, 220),
                                ((int(x-band_half), band_y), (int(x+band_half), band_y),
                                 (int(x+cw*0.38), band_y+max(1,int(4*s))),
                                 (int(x-cw*0.38), band_y+max(1,int(4*s)))))
            pygame.draw.line(canvas, (255, 174, 92), tip, left, max(1, int(s)))

        elif k == "barrier":
            bw, bh = 0.48 * ROAD_HALF * s, 0.30 * ROAD_HALF * s
            shadow(x, gy, bw * 1.12, (32, 30, 34))
            bx, by = int(x - bw / 2), int(gy - bh)
            rect = pygame.Rect(bx, by, max(5, int(bw)), max(5, int(bh)))
            pygame.draw.rect(canvas, (34, 39, 49), rect, border_radius=max(2, int(4*s)))
            pygame.draw.rect(canvas, (238, 174, 52), rect, max(1, int(2*s)), border_radius=max(2, int(4*s)))
            stripe_w = max(2, int(bw / 7))
            for j in range(6):
                sx = bx + j * stripe_w
                pygame.draw.line(canvas, (238, 55, 55) if j % 2 == 0 else (246, 239, 218),
                                 (sx, by + int(bh*.18)), (sx + stripe_w//2, by + int(bh*.82)),
                                 max(1, int(4*s)))
            for frac in (0.18, 0.82):
                lx = int(bx + bw * frac)
                pygame.draw.circle(canvas, (255, 205, 85), (lx, by + max(2, int(bh*.18))),
                                   max(2, int(4*s)))
            pygame.draw.line(canvas, (95, 104, 118), (int(bx+bw*.2), int(gy-bh*.05)),
                             (int(bx+bw*.12), int(gy+4*s)), max(1, int(3*s)))
            pygame.draw.line(canvas, (95, 104, 118), (int(bx+bw*.8), int(gy-bh*.05)),
                             (int(bx+bw*.88), int(gy+4*s)), max(1, int(3*s)))

        elif k == "car":
            w = 0.50 * ROAD_HALF * s
            shadow(x, gy, w * 1.05, (36, 36, 44))
            blit_bottom(CARS[e["var"]], x, gy, w, w * 96 / 120)
            # small indicator for oncoming
            if e.get("oncoming"):
                pygame.draw.circle(canvas, (255, 60, 40), (int(x), int(gy - w * 0.9)), max(2, int(4 * s)))

        elif k == "coin":
            r = 0.10 * ROAD_HALF * s
            ang = self.travel * 0.018 + e["ph"]
            wx = max(2.0, r * abs(math.cos(ang)))
            cy = gy - r * 1.6 - 8 * s
            shadow(x, gy, r * 1.6, (36, 36, 44))
            pygame.draw.ellipse(canvas, (200, 130, 10), (int(x - wx - 1), int(cy - r - 1), int(2 * wx) + 2, int(2 * r) + 2))
            pygame.draw.ellipse(canvas, GOLD, (int(x - wx), int(cy - r), max(2, int(2 * wx)), max(2, int(2 * r))))
            pygame.draw.ellipse(canvas, (255, 242, 160), (int(x - wx * 0.5), int(cy - r * 0.6), max(1, int(wx)), max(1, int(r * 1.2))))

        elif k == "capsule":
            r = 0.18 * ROAD_HALF * s
            cy = gy - r * 1.7
            pulse = 0.88 + 0.12 * math.sin(self.travel * 0.09 + e.get("ph", 0))
            col = (75, 225, 255)
            shadow(x, gy, r * 1.7, (30, 34, 48))
            pygame.draw.circle(canvas, (45, 170, 225), (int(x), int(cy)), max(3, int(r * 1.45 * pulse)), 2)
            body = pygame.Rect(int(x-r*.55), int(cy-r*1.25), max(5,int(r*1.1)), max(8,int(r*2.5)))
            pygame.draw.rect(canvas, (28, 42, 68), body, border_radius=max(2,int(r*.35)))
            pygame.draw.rect(canvas, col, body, max(1,int(3*s)), border_radius=max(2,int(r*.35)))
            pygame.draw.rect(canvas, (220, 250, 255), (body.x+body.w//3,body.y+body.h//5,max(2,body.w//3),max(2,body.h*3//5)), border_radius=3)
            pygame.draw.line(canvas, (255,255,255), (body.x,body.centery), (body.right,body.centery), max(1,int(2*s)))

        elif k == "power":
            r = 0.14 * ROAD_HALF * s
            cy = gy - r * 1.4
            shadow(x, gy, r * 1.5, (36, 36, 44))
            ptype = e.get("ptype", "shield")
            spr = PWR_SHIELD if ptype == "shield" else (PWR_MAGNET if ptype == "magnet" else PWR_BOOST)
            blit_bottom(spr, x, gy, r * 2.1, r * 2.1)
            # soft pulse
            pulse = 0.85 + 0.15 * math.sin(self.travel * 0.08)
            pygame.draw.circle(canvas, (*CYAN, 40), (int(x), int(cy)), int(r * 1.6 * pulse), 1)

        elif k == "sign":
            # Larger roadside boards stay inside the camera view for longer.
            bw = 2.55 * ROAD_HALF * s
            bh = bw * 205 / 520
            bb = 85 * s
            if x + bw / 2 < -20 or x - bw / 2 > W + 20:
                return
            pw = max(2, int(9 * s))
            for dx in (-0.33, 0.33):
                canvas.fill((72, 52, 42), (int(x + dx * bw - pw / 2), int(gy - bb - bh * 0.3), pw, int(bb + bh * 0.3)))
            if bw >= 2 and bh >= 2:
                brand = e.get("brand", "agent")
                board = AD_BOARD if brand == "saray" else AFSA_BOARD if brand == "afsa" else BOARD_SIGN
                img = cached_scale(board, bw, bh)
                canvas.blit(img, (int(x - bw / 2), int(gy - bb - bh)))
                # Brand-tinted twin spotlights and a subtle lower light rail enrich the sign.
                if bw > 55:
                    lamp_col = (255, 185, 105) if brand == "saray" else ((80, 190, 255) if brand == "afsa" else (255, 75, 95))
                    lamp_y = int(gy - bb - bh - max(2, 5*s))
                    for frac in (-0.34, 0.34):
                        lx = int(x + bw*frac)
                        pygame.draw.circle(canvas, (48, 55, 70), (lx, lamp_y), max(2, int(5*s)))
                        pygame.draw.circle(canvas, lamp_col, (lx, lamp_y), max(1, int(3*s)))
                    rail_y = int(gy - bb - max(1, 2*s))
                    pygame.draw.line(canvas, (95, 35, 48), (int(x-bw*.46), rail_y),
                                     (int(x+bw*.46), rail_y), max(1, int(2*s)))
                if bw > 35:
                    pygame.draw.line(canvas,(205,212,224),(int(x-bw/2),int(gy-bb-bh)),(int(x+bw/2),int(gy-bb-bh)),max(1,int(2*s)))

        elif k == "gantry":
            xl, _, _ = project(-1.3, e["dz"], self.curve, self.travel)
            xr, _, _ = project(1.3, e["dz"], self.curve, self.travel)
            ytop, ybot = gy - 575 * s, gy - 455 * s
            bw, bh = xr - xl, ybot - ytop
            if bw < 4 or bh < 2:
                return
            pw = max(3, int(16 * s))
            for px in (xl, xr):
                canvas.fill((46, 46, 62), (int(px - pw / 2), int(ytop), pw, int(gy - ytop)))
                canvas.fill(ACCENT, (int(px - pw / 2), int(ytop), max(1, pw // 5), int(gy - ytop)))
            if bw < 3000:
                board = OVERHEAD_BOARDS.get(e.get("brand"), OVERHEAD_BOARDS["agent_a"])
                img = cached_scale(board, bw, bh)
                canvas.blit(img, (int(xl), int(ytop)))
                # Reflective gantry trim and warm downlights, scaled with perspective.
                if bw > 90:
                    trim_y = int(ytop + bh + max(1, 3 * s))
                    pygame.draw.line(canvas, (150, 166, 185), (int(xl), trim_y), (int(xr), trim_y), max(1, int(3 * s)))
                    lamp_r = max(1, int(5 * s))
                    for frac in (0.18, 0.38, 0.62, 0.82):
                        lx = int(xl + bw * frac)
                        ly = int(ytop + bh + 5 * s)
                        pygame.draw.circle(canvas, (255, 190, 95), (lx, ly), lamp_r + max(1, int(2*s)))
                        pygame.draw.circle(canvas, (255, 244, 205), (lx, ly), lamp_r)
                    # Red aviation-style marker lights on the outer corners.
                    marker_r = max(1, int(4 * s))
                    for mx in (int(xl), int(xr)):
                        pygame.draw.circle(canvas, (235, 35, 48), (mx, int(ytop + bh * 0.5)), marker_r + 1)
                        pygame.draw.circle(canvas, (255, 125, 110), (mx, int(ytop + bh * 0.5)), marker_r)
                    # Small diagonal braces visually connect the crossbar to its columns.
                    brace = max(1, int(4 * s))
                    pygame.draw.line(canvas, (91, 103, 122), (int(xl), int(ytop + bh)), (int(xl + bw * .08), int(gy - 455*s)), brace)
                    pygame.draw.line(canvas, (91, 103, 122), (int(xr), int(ytop + bh)), (int(xr - bw * .08), int(gy - 455*s)), brace)

    def draw_player(self):
        px = W / 2 + self.lat * ROAD_HALF
        py = PLAYER_Y - int(self.jump_z) - int(self.suspension)
        # The road shadow remains grounded while suspension compresses.
        # Ground shadow stays on the road while the bike rises.
        shadow(px, PLAYER_Y + 2, max(18, 62 - int(self.jump_z * 0.35)), (18,20,28))
        if self.state != "over":
            # shield aura
            if self.shield_t > 0:
                aura = 18 + 6 * math.sin(self.travel * 0.12)
                pygame.draw.circle(canvas, (*CYAN, 70), (int(px), PLAYER_Y - 35), int(aura), 2)
                pygame.draw.circle(canvas, (*CYAN, 40), (int(px), py - 35), int(aura * 1.3), 1)
                # invuln blink
            if self.invuln > 0 and (self.invuln // 4) % 2 == 0:
                return

            canvas.blit(GLOW, (int(px - GLOW.get_width() / 2), py - 10))
            # Cached translucent headlamp cone and soft asphalt reflection.
            if not hasattr(self, "headlamp_beam"):
                self.headlamp_beam = pygame.Surface((240, 360), pygame.SRCALPHA)                pygame.draw.polygon(self.headlamp_beam, (255, 239, 194, 25), [(0, 0), (240, 0), (128, 360), (112, 360)])
                pygame.draw.polygon(self.headlamp_beam, (255, 247, 218, 18), [(55, 0), (185, 0), (124, 360), (116, 360)])
                self.headlamp_reflection = pygame.Surface((150, 48), pygame.SRCALPHA)
                pygame.draw.ellipse(self.headlamp_reflection, (255, 229, 170, 22), (0, 8, 150, 32))
            canvas.blit(self.headlamp_beam, (int(px - 120), int(py - 390)))
            canvas.blit(self.headlamp_reflection, (int(px - 75), int(py - 405)))
            ang = clamp(self.lean, -18, 18)
            base_bike = BIKE_STREET if self.bike_mode == 1 else BIKE_S
            active_bike = BIKE_TINTS[self.special_color_index] if self.special_t > 0 else base_bike
            rot = pygame.transform.rotate(active_bike, ang)
            canvas.blit(rot, rot.get_rect(midbottom=(int(px), py + 6)))
            # Motorcycle lighting: twin LED headlamps, red tail/brake lamps and road beam.
            bike_w = max(8, int(68 * (1.0 if self.bike_mode == 0 else 0.92)))
            lamp_y = int(py - 34)
            for lx in (int(px - bike_w * .28), int(px + bike_w * .28)):
                pygame.draw.circle(canvas, (255, 226, 175), (lx, lamp_y), 7)
                pygame.draw.circle(canvas, (255, 250, 225), (lx, lamp_y), 3)
                pygame.draw.circle(canvas, (170, 210, 255), (lx, lamp_y), 12, 1)
            tail_y = int(py + 1)
            tail_col = (255, 20, 28) if self.braking else (185, 25, 35)
            for lx in (int(px - bike_w * .22), int(px + bike_w * .22)):
                pygame.draw.circle(canvas, tail_col, (lx, tail_y), 5)
            if self.brake_glow > 0:
                BRAKE_GLOW.fill((0, 0, 0, 0))
                pygame.draw.ellipse(BRAKE_GLOW, (255, 45, 30, min(45, self.brake_glow * 4)), (int(px-65), int(PLAYER_Y-4), 130, 24))
                canvas.blit(BRAKE_GLOW, (0, 0))
            if self.special_t > 0:
                aura_col = ((70,225,255),(255,75,105),(170,105,255),(255,205,65))[self.special_color_index]
                pygame.draw.circle(canvas, aura_col, (int(px), int(py-42)), 70, 2)
            if self.state == "play" and self.speed > 25:
                streak_alpha = min(125, int((self.speed - 25) * 12))
                for side in (-1, 1):
                    streak = pygame.Surface((5, 70), pygame.SRCALPHA)
                    pygame.draw.line(streak, (190, 205, 225, streak_alpha), (2, 0), (2, 68), 2)
                    canvas.blit(streak, (int(px + side * 45 - 2), py - 105))
        elif self.over_t < 55:
            t = self.over_t
            lift = 95 * math.sin(min(t / 55, 1) * math.pi)
            rot = pygame.transform.rotate(BIKE_S, t * 26)
            canvas.blit(rot, rot.get_rect(center=(int(px), int(PLAYER_Y - 55 - lift))))

    def draw_parts(self):
        for x, y, vx, vy, life, maxl, col, size in self.parts:
            r = max(1, int(size * life / maxl))
            pygame.draw.circle(canvas, col, (int(x), int(y)), r)

    def draw_hud(self):
        canvas.blit(HUD_BANNER, (W // 2 - 85, 8))
        text(str(self.score), F_M, (255, 255, 255), (16, 8))
        text(f"BEST {best}", F_S, (255, 220, 150), (W - 16, 12), "topright")

        # coins + combo
        pygame.draw.circle(canvas, GOLD, (24, 56), 8)
        pygame.draw.circle(canvas, (255, 242, 160), (22, 54), 3)
        text(f"x {self.coins}", F_S, (255, 255, 255), (38, 47))
        if self.combo >= 3:
            text(f"COMBO x{self.combo}", F_XS, GOLD, (38, 70))
        if self.near_chain >= 2:
            text(f"RISK STREAK x{self.near_chain}", F_XS, CYAN, (W - 16, 76), "topright")
        if self.jump_chain >= 1:
            text(f"AIR STREAK x{self.jump_chain}", F_XS, (105, 235, 255), (W - 16, 96), "topright")

        sector_col = (CYAN, (100, 235, 170), GOLD, (255, 155, 80), (255, 95, 115), PURPLE)[self.stage - 1]
        text(f"SECTOR {self.stage}  //  {self.stage_name()}", F_XS, sector_col,
             (W // 2, 55), "center")

        # Six-segment career tracker: completed sectors stay lit, the current
        # sector fills progressively, and future sectors remain clearly inactive.
        sector_start = (self.stage - 1) * 950
        sector_progress = (1.0 if self.stage >= 6 else
                           clamp((self.score - sector_start) / 950.0, 0.0, 1.0))
        bar_x, bar_y = 170, 75
        segment_w, segment_h, segment_gap = 20, 6, 4
        for segment in range(6):
            sx = bar_x + segment * (segment_w + segment_gap)
            pygame.draw.rect(canvas, (24, 29, 40),
                             (sx, bar_y, segment_w, segment_h), border_radius=3)
            if segment < self.stage - 1:
                fill_w = segment_w
            elif segment == self.stage - 1:
                fill_w = int(segment_w * sector_progress)
            else:
                fill_w = 0
            if fill_w > 0:
                pygame.draw.rect(canvas, sector_col,
                                 (sx, bar_y, max(2, fill_w), segment_h), border_radius=3)
            pygame.draw.rect(canvas, (105, 119, 140),
                             (sx, bar_y, segment_w, segment_h), 1, border_radius=3)

        # lives
        for i in range(3):
            col = (255, 70, 70) if i < self.lives else (60, 40, 40)
            pygame.draw.circle(canvas, col, (W - 28 - i * 26, 56), 9)
            pygame.draw.circle(canvas, (255, 255, 255), (W - 28 - i * 26, 56), 9, 1)

        # active power-ups
        y = 90
        if self.shield_t > 0:
            text("SHIELD", F_XS, CYAN, (16, y))
            y += 18
        if self.magnet_t > 0:
            text("MAGNET", F_XS, PURPLE, (16, y))
            y += 18
        if self.boost_t > 0:
            text("BOOST", F_XS, (80, 255, 120), (16, y))
            y += 18
        if self.special_t > 0:
            text("NITRO CORE", F_XS, (70, 225, 255), (16, y))

        if self.near_t > 0:
            # Context-aware notification colors make each event readable at a glance.
            label = self.near_label
            if label.startswith("SECTOR CLEAR"):
                notice_col = sector_col
            elif label.startswith("ROUTE EVENT"):
                notice_col = {
                    "meteor": (255, 178, 105),
                    "nebula": (170, 195, 255),
                    "energy": (85, 230, 255),
                }.get(self.event_kind, CYAN)
            elif label.startswith("EVENT CLEARED"):
                notice_col = (105, 240, 175)
            elif label.startswith("PERFECT JUMP"):
                notice_col = (105, 225, 255)
            elif label.startswith("NEAR MISS"):
                notice_col = (255, 190, 90)
            elif label.startswith("NITRO CORE"):
                notice_col = (90, 225, 255)
            elif label.startswith("ACHIEVEMENT"):
                notice_col = PURPLE
            elif "MISSION" in label or "REWARD" in label:
                notice_col = GOLD
            else:
                notice_col = GOLD
            text(label, F_S, notice_col, (W // 2, 125), "center")

        # Proximity radar: warn only when a real obstacle is approaching
        # the rider's current lane. No extra surfaces or per-frame allocations.
        danger_dist = min((e["dz"] for e in self.ents
                           if e["kind"] in ("rock", "car", "cone", "barrier")
                           and 0 < e["dz"] < 340
                           and abs(e["lat"] - self.lat) < HIT[e["kind"]] + 0.34),
                          default=0)
        if danger_dist > 0:
            pulse = 0.68 + 0.32 * math.sin(self.travel * 0.11)
            alert_col = (255, int(65 + 65 * pulse), 65)
            pygame.draw.rect(canvas, (42, 13, 20), (W//2-76, 146, 152, 25), border_radius=6)
            pygame.draw.rect(canvas, alert_col, (W//2-76, 146, 152, 25), 2, border_radius=6)
            text("!  DANGER  !", F_XS, alert_col, (W//2, 151), "center")

        if self.event_kind and self.event_t > 0:
            event_label = {"meteor": "METEOR SHOWER", "nebula": "NEBULA FOG", "energy": "ENERGY FIELD"}[self.event_kind]
            event_col = {"meteor": (145, 205, 255), "nebula": (170, 195, 245), "energy": CYAN}[self.event_kind]
            panel = pygame.Rect(W // 2 - 91, 214, 182, 25)
            pygame.draw.rect(canvas, (13, 23, 39), panel, border_radius=7)
            pygame.draw.rect(canvas, event_col, panel, 1, border_radius=7)
            text(f"{event_label}  {self.event_t // 60 + 1}s", F_XS, event_col, panel.center, "center")
        elif self.event_flash > 0:
            text("ROUTE EVENT COMPLETED", F_XS, GOLD, (W // 2, 218), "center")

        # Three-lane tactical radar: shows the nearest approaching hazard
        # in each lane, while highlighting the rider's current lane.
        lane_radar = []
        for lane_lat in LANE_LAT:
            lane_dz = min((e["dz"] for e in self.ents
                           if e["kind"] in ("rock", "car", "cone", "barrier")
                           and 0 < e["dz"] < 460
                           and abs(e["lat"] - lane_lat) < 0.34),
                          default=0)
            lane_radar.append(lane_dz)
        radar_y = 184
        radar_labels = ("L", "C", "R")
        radar_xs = (W // 2 - 58, W // 2, W // 2 + 58)
        rider_lane = min(range(3), key=lambda idx: abs(self.lat - LANE_LAT[idx]))
        for idx, lane_dz in enumerate(lane_radar):
            if lane_dz <= 0:
                radar_col = (75, 190, 135)
                fill_ratio = 0.0
            elif lane_dz < 145:
                radar_col = (255, 72, 75)
                fill_ratio = 1.0 - lane_dz / 145.0
            elif lane_dz < 285:
                radar_col = (255, 190, 75)
                fill_ratio = 1.0 - (lane_dz - 145.0) / 140.0
            else:
                radar_col = (90, 205, 225)
                fill_ratio = 1.0 - (lane_dz - 285.0) / 175.0
            rx = radar_xs[idx]
            panel = pygame.Rect(rx - 22, radar_y, 44, 25)
            pygame.draw.rect(canvas, (12, 18, 29), panel, border_radius=6)
            pygame.draw.rect(canvas, radar_col, panel, 2 if idx == rider_lane else 1,
                             border_radius=6)
            text(radar_labels[idx], F_XS, radar_col, (rx, radar_y + 4), "center")
            if lane_dz > 0:
                bar_w = max(2, int(30 * clamp(fill_ratio, 0.06, 1.0)))
                pygame.draw.rect(canvas, radar_col,
                                 (rx - 15, radar_y + 18, bar_w, 3), border_radius=2)
            if idx == rider_lane:
                pygame.draw.circle(canvas, (255, 255, 255), (rx, radar_y - 4), 2)

        # Speed readout responds to the current performance envelope.
        kmh = int(self.speed * 8.2)
        speed_col = (255, 85, 75) if self.speed >= 39 else (255, 205, 90) if self.speed >= 30 else (255, 255, 255)
        text(f"{kmh} KM/H", F_S, speed_col, (16, H - 42))
        if self.braking:
            text("BRAKING", F_XS, (255, 75, 65), (16, H - 62))
        pygame.draw.rect(canvas, (20, 20, 30), (16, H - 18, 150, 8), border_radius=3)
        ratio = clamp((self.speed - 11) / 27, 0, 1)
        if ratio > 0:
            col = mix((80, 220, 120), (255, 70, 60), ratio)
            pygame.draw.rect(canvas, col, (16, H - 18, int(150 * ratio), 8), border_radius=3)
            if ratio > 0.72:
                glow_col = (255, 105, 75) if ratio > 0.88 else (255, 205, 90)
                pygame.draw.rect(canvas, glow_col, (14, H - 20, int(154 * ratio), 12), 1, border_radius=4)

        # Premium tactile controls: layered metal rims, soft neon halos and pressed states.
        ticks = pygame.time.get_ticks()
        tx, ty = W - 165, H - 100
        brake_down = self.braking
        brake_col = (255, 92, 72)
        brake_pulse = 4 if self.touch_brake else 2 if brake_down else int(1.5 + 1.5 * math.sin(ticks * 0.004))
        pygame.draw.circle(canvas, (255, 75, 55, 22), (tx, ty), 47 + brake_pulse)
        pygame.draw.circle(canvas, (8, 12, 21), (tx, ty+3), 43)
        pygame.draw.circle(canvas, (77, 87, 105), (tx, ty), 41, 3)
        pygame.draw.circle(canvas, (205, 218, 232), (tx, ty-1), 38, 1)
        pygame.draw.circle(canvas, (74, 24, 31) if brake_down else (43, 24, 31), (tx, ty), 34)
        pygame.draw.circle(canvas, (155, 43, 45) if brake_down else (103, 39, 48), (tx, ty-2), 29)
        pygame.draw.arc(canvas, (255, 175, 150), (tx-27, ty-29, 54, 54), 3.35, 5.95, 2)
        # Brake pedal glyph
        pygame.draw.rect(canvas, (255, 244, 239), (tx-15,ty-12,30,18), border_radius=5)
        pygame.draw.line(canvas, (255, 195, 183), (tx-10,ty-7), (tx+10,ty-7), 2)
        text("BRAKE", F_XS, (255,235,230), (tx,ty+22), "center")

        bx, by = W - 70, H - 100
        jump_ready = self.jump_z <= 0 and self.jump_cooldown <= 0
        jump_down = self.touch_jump_pressed or self.jump_z > 0 or self.jump_v > 0
        jump_pulse = 5 if self.touch_jump_pressed else 3 if jump_down else int(1.5 + 1.5 * math.sin(ticks * 0.004 + 1.2))
        pygame.draw.circle(canvas, (45, 205, 255, 25 if jump_ready else 8), (bx, by), 49 + jump_pulse)
        pygame.draw.circle(canvas, (8, 12, 21), (bx, by+3), 46)
        pygame.draw.circle(canvas, (78, 103, 121) if jump_ready else (52, 60, 72), (bx, by), 43, 3)
        pygame.draw.circle(canvas, (205, 230, 240) if jump_ready else (92, 101, 115), (bx, by-1), 40, 1)
        pygame.draw.circle(canvas, (10, 74, 100) if self.touch_jump_pressed else (12, 48, 70) if jump_ready else (24, 31, 42), (bx, by), 36)
        pygame.draw.circle(canvas, (12, 143, 177) if jump_down and jump_ready else (12, 100, 132) if jump_ready else (48, 57, 68), (bx, by-2), 30)
        pygame.draw.arc(canvas, (170, 247, 255) if jump_ready else (100, 111, 124), (bx-28, by-30, 56, 56), 3.35, 5.95, 2)
        pygame.draw.polygon(canvas, (245, 255, 255) if jump_ready else (125, 135, 148), [(bx,by-19),(bx-14,by-2),(bx-7,by-2),(bx-7,by+14),(bx+7,by+14),(bx+7,by-2),(bx+14,by-2)])
        text("JUMP", F_XS, (235,252,255) if jump_ready else (135, 145, 158), (bx,by+23), "center")

    def draw_weather(self):
        if self.weather_mode == 1:
            canvas.blit(CLOUD_LAYER, (0, 0))
        elif self.weather_mode == 2:
            canvas.blit(CLOUD_LAYER, (0, 0))
            # Deterministic animated rain streaks; no per-frame particle allocation.
            phase = int(self.travel * 3.2) % 97
            for i in range(72):
                x = (i * 67 + phase * 3) % W
                y = (i * 113 + phase * 7) % H
                pygame.draw.line(canvas, (155, 184, 210), (x, y), (x-5, y+15), 1)
            pygame.draw.rect(canvas, (105, 128, 151, 22), (0, HORIZON, W, H-HORIZON))
            # Rare distant lightning: a short sky flash and a fine branching bolt.
            flash_phase = self.travel % 2400.0
            if flash_phase < 34.0:
                alpha = int(34 * (1.0 - flash_phase / 34.0))
                flash_layer = pygame.Surface((W, HORIZON), pygame.SRCALPHA)
                flash_layer.fill((185, 210, 238, alpha))
                canvas.blit(flash_layer, (0, 0))
                bx = 70 + int((self.travel // 2400) * 137) % (W - 140)
                bolt = [(bx, 24), (bx-10, 66), (bx+5, 62), (bx-18, 112), (bx+2, 91)]
                pygame.draw.lines(canvas, (205, 225, 255), False, bolt, 2)
                pygame.draw.line(canvas, (175, 205, 245), (bx-10, 66), (bx-31, 86), 1)

    def draw(self):
        if self.route_mode == 1:
            canvas.blit(CITY_BG, (0, 0))
        else:
            canvas.blit(BG, (0, 0))
            canvas.blit(MOUNT, (int(-80 - self.curve * 42), HORIZON - MH + 2))

        # Smooth, long-form day/night cycle. The tint affects only the scenery,
        # keeping the road, bike, HUD and collision cues crisp and readable.
        cycle = (self.travel % 9000.0) / 9000.0
        night = 0.5 - 0.5 * math.cos(cycle * math.tau)
        night_alpha = int(82 * night)
        if night_alpha > 0:
            NIGHT_TINT.fill((8, 15, 34, night_alpha))
            canvas.blit(NIGHT_TINT, (0, 0))
            if night > 0.38:
                star_strength = min(1.0, (night - 0.38) / 0.42)
                star_col = (int(70 + 85*star_strength), int(88 + 95*star_strength),
                            int(115 + 110*star_strength))
                for sx, sy, sr in NIGHT_STARS:
                    pygame.draw.circle(canvas, star_col, (sx, sy), sr)
            # A small, restrained moon appears only in the upper sky.
            if night > 0.58:
                moon_alpha = int(190 * min(1.0, (night - 0.58) / 0.30))
                MOON_SURFACE.set_alpha(moon_alpha)
                canvas.blit(MOON_SURFACE, (W - 76, 52))

        if self.weather_mode in (1, 2):
            self.draw_weather()
        self.draw_sector_atmosphere()
        if self.route_mode == 1:
            self.draw_city_skyline()
            self.draw_city_scenery()
            # Compact neon storefronts brighten gradually after dusk.
            if night > 0.16:
                neon_level = min(1.0, (night - 0.16) / 0.48)
                pulse = 0.78 + 0.22 * math.sin(self.travel * 0.022)
                neon_specs = (
                    (28, 206, 66, 23, (40, 205, 235), "CAFE"),
                    (358, 176, 78, 24, (245, 55, 105), "MOTEL"),
                    (220, 238, 54, 20, (255, 178, 55), "24H"),
                    (112, 145, 132, 27, (245, 185, 55), "SARA"),
                    (238, 160, 112, 27, (255, 62, 78), "AFSARIYEH"),
                )
                for nx, ny, nw, nh, nc, label in neon_specs:
                    glow = tuple(int(c * (0.28 + 0.34 * neon_level) * pulse) for c in nc)
                    pygame.draw.rect(canvas, (13, 19, 30), (nx-3, ny-3, nw+6, nh+6), border_radius=5)
                    pygame.draw.rect(canvas, glow, (nx-3, ny-3, nw+6, nh+6), 2, border_radius=5)
                    pygame.draw.rect(canvas, (13, 19, 30), (nx, ny, nw, nh), border_radius=3)
                    edge = tuple(int(c * (0.55 + 0.45 * neon_level) * pulse) for c in nc)
                    pygame.draw.rect(canvas, edge, (nx, ny, nw, nh), max(1, int(1+neon_level)), border_radius=3)
                    if label in NEON_PERSIAN_LABELS:
                        label_img = NEON_PERSIAN_LABELS[label]
                        max_w = max(10, nw - 10)
                        if label_img.get_width() > max_w:
                            scale = max_w / label_img.get_width()
                            label_img = pygame.transform.smoothscale(label_img, (max_w, max(8, int(label_img.get_height()*scale))))
                        canvas.blit(label_img, label_img.get_rect(center=(nx+nw//2, ny+nh//2)))
                    else:
                        text(label, F_XS, edge, (nx+nw//2, ny+nh//2), "center", shade=False)
        self.draw_city_kiosks()
        self.draw_road()
        self.draw_gantry_pass_lighting()
        self.draw_guardrails()
        self.draw_roadside_lights()
        self.draw_city_fog()
        self.draw_route_event()
        if self.route_mode == 1:
            self.draw_ambient_traffic()

        ents = sorted(self.ents, key=lambda e: -e["dz"])
        for e in ents:
            if e["dz"] > 0:
                self.draw_ent(e)
        self.draw_parts()
        self.draw_player()
        # Short expanding impact ring after a collision; drawn without allocating surfaces.
        if self.flash > 0 and self.state in ("play", "over"):
            impact_age = 12 - min(12, self.flash)
            impact_radius = 18 + impact_age * 13
            impact_alpha = max(35, 210 - impact_age * 14)
            impact_col = (255, 225, 185) if impact_age < 3 else (255, 105, 70)
            pygame.draw.circle(canvas, impact_col, (int(W/2 + self.lat*ROAD_HALF), int(PLAYER_Y-40)), impact_radius, 2)
        for e in ents:
            if e["dz"] <= 0:
                self.draw_ent(e)

        self.draw_hud()

        # High-speed streaks: restrained metallic particles, not visual noise.
        if self.state == "play" and self.speed > 22:
            strength = clamp((self.speed-22)/22,0,1)
            streak_count = min(48, 18 + int((self.speed - 22) * 1.15) + int(self.difficulty * 8))
            for j in range(streak_count):
                side = -1 if j % 2 == 0 else 1
                lane = (j // 2) / 7.0
                yy = int((j*61+self.travel*(2.2+strength*2.2))%H)
                xx = int((W*0.5) + side*(W*(0.34+lane*0.15)))
                length = int(10 + 42*strength + (j%3)*5)
                shade = int(105 + 75*strength)
                pygame.draw.line(canvas,(shade,shade+8,min(255,shade+28)),(xx,yy),(xx-side*int(2+5*strength),yy+length),1)
        canvas.blit(EDGE_OVERLAY, (0, 0))

        # overlays
        if self.state == "shop":
            canvas.blit(DIM, (0, 0))
            text("PILOT UPGRADE STORE", F_L, WHITE, (W // 2, 92), "center")
            text("PERMANENT UPGRADES  //  SPEND EARNED CREDITS", F_XS, CYAN, (W // 2, 132), "center")
            text(f"WALLET  {int(PROFILE.get('credits',0))} CREDITS", F_M, GOLD, (W // 2, 178), "center")
            shop_rows = (("engine", 235), ("control", 365), ("armor", 495))
            for idx, (key, yy) in enumerate(shop_rows, 1):
                item = SHOP_ITEMS[key]
                level = shop_level(key)
                rect = pygame.Rect(28, yy, W - 56, 108)
                pygame.draw.rect(canvas, (19, 29, 45), rect, border_radius=13)
                pygame.draw.rect(canvas, CYAN if level else ACCENT, rect, 2, border_radius=13)
                text(f"{idx}. {item['name']}  //  LEVEL {level}/2", F_M, GOLD, (W // 2, yy + 27), "center")
                text(item["desc"], F_XS, WHITE, (W // 2, yy + 55), "center")
                if level >= 2:
                    action = "MAX LEVEL  //  OWNED"
                else:
                    price = item["prices"][level]
                    action = f"TAP / PRESS {idx}  //  UPGRADE FOR {price} CREDITS"
                text(action, F_XS, CYAN if level >= 2 else WHITE, (W // 2, yy + 83), "center")
            text("UPGRADES APPLY TO GAMEPLAY AND ARE SAVED", F_XS, (175, 190, 210), (W // 2, 650), "center")
            text("1 / 2 / 3 TO BUY  //  ESC TO RETURN", F_XS, WHITE, (W // 2, H - 24), "center")

        if self.state == "missions":
            canvas.blit(DIM, (0, 0))
            mission, daily, season = prepare_challenges()
            text("MISSION CONTROL", F_L, WHITE, (W // 2, 115), "center")
            text("DAILY CONTRACT  //  RESETS EVERY 24 HOURS", F_XS, CYAN, (W // 2, 160), "center")
            panel = pygame.Rect(28, 190, W - 56, 185)
            pygame.draw.rect(canvas, (18, 27, 43), panel, border_radius=15)
            pygame.draw.rect(canvas, (225, 28, 55), panel, 2, border_radius=15)
            text(mission["title"], F_M, GOLD, (W // 2, 225), "center")
            text(mission["desc"], F_XS, WHITE, (W // 2, 260), "center")
            progress = min(mission["target"], int(daily.get("progress", 0)))            text(f"PROGRESS  {progress} / {mission['target']}", F_S, WHITE, (W // 2, 305), "center")
            pygame.draw.rect(canvas, (55, 66, 83), (65, 330, W - 130, 12), border_radius=6)
            fill = int((W - 130) * progress / max(1, mission["target"]))
            if fill: pygame.draw.rect(canvas, CYAN, (65, 330, fill, 12), border_radius=6)
            status = "REWARD CLAIMED" if daily.get("claimed") else f"REWARD  +{mission['reward']} CREDITS"
            text(status, F_XS, GOLD if daily.get("claimed") else WHITE, (W // 2, 355), "center")
            text("WEEKLY SEASON  //  FIVE FINISHED RUNS", F_XS, CYAN, (W // 2, 440), "center")
            text(f"FLIGHTS COMPLETED  {min(5, int(season.get('runs',0)))}/5", F_M, WHITE, (W // 2, 495), "center")
            pygame.draw.rect(canvas, (55, 66, 83), (65, 525, W - 130, 14), border_radius=7)
            sf = int((W - 130) * min(5, int(season.get("runs",0))) / 5)
            if sf: pygame.draw.rect(canvas, GOLD, (65, 525, sf, 14), border_radius=7)
            text("SEASON REWARD  +500 CREDITS" if not season.get("claimed") else "SEASON REWARD CLAIMED",
                 F_S, GOLD, (W // 2, 565), "center")
            text(f"PILOT WALLET  //  {int(PROFILE.get('credits',0))} CREDITS",
                 F_M, WHITE, (W // 2, 635), "center")
            text("CREDITS ARE STORED IN YOUR CAREER PROFILE", F_XS, (170, 185, 205), (W // 2, 675), "center")
            text("ESC / BACKSPACE  //  RETURN TO MAIN MENU", F_XS, WHITE, (W // 2, H - 22), "center")

        elif self.state == "career":
            canvas.blit(DIM, (0, 0))
            text("GALACTIC CAREER", F_L, (255, 255, 255), (W // 2, 105), "center")
            text("PILOT RECORD  //  PERSISTENT PROFILE", F_XS, CYAN, (W // 2, 145), "center")
            text(f"RUNS  {PROFILE['runs']}     BEST  {PROFILE['best_score']}     COINS  {PROFILE['total_coins']}",
                 F_S, WHITE, (W // 2, 195), "center")
            text(f"MEDAL STATUS  //  {medal_for_score(PROFILE['best_score'])}",
                 F_S, GOLD if PROFILE['best_score'] >= 5000 else SILVER, (W // 2, 230), "center")
            text("TOP 10 FLIGHT RECORDS", F_M, (255, 205, 90), (W // 2, 290), "center")
            scores = PROFILE.get("top_scores", [])
            if not scores:
                text("NO FLIGHT RECORDS YET  //  START YOUR FIRST RUN", F_XS,
                     (185, 198, 215), (W // 2, 340), "center")
            for i, item in enumerate(scores[:10]):
                yy = 330 + i * 27
                medal = item.get("medal", "UNRANKED")
                color = GOLD if medal == "GOLD" else SILVER if medal == "SILVER" else (205, 135, 90) if medal == "BRONZE" else WHITE
                text(f"{i+1:02d}   {int(item.get('score',0)):>6}   {medal:<8}   {item.get('date','')}",
                     F_XS, color, (W // 2, yy), "center")
            text("ACHIEVEMENTS", F_M, CYAN, (W // 2, 605), "center")
            unlocked = set(PROFILE.get("unlocked", []))
            names = list(ACHIEVEMENTS.items())
            for i, (key, (name, desc)) in enumerate(names):
                col = i % 2
                row = i // 2
                xx = W // 4 if col == 0 else 3 * W // 4
                yy = 632 + row * 22
                status = "UNLOCKED" if key in unlocked else "LOCKED"
                text(f"{name}  //  {status}", F_XS, GOLD if key in unlocked else (125, 137, 155), (xx, yy), "center")
            text("ESC / BACKSPACE  //  RETURN TO MAIN MENU", F_XS, WHITE, (W // 2, H - 18), "center")

        elif self.state == "menu":
            canvas.blit(DIM, (0, 0))
            canvas.blit(MENU_BANNER, MENU_BANNER.get_rect(center=(W // 2, 240)))
            text("GAME SETUP  //  SELECT YOUR RIDE", F_S, (255, 255, 255), (W // 2, 320), "center")
            rows = [
                ("MOTORCYCLE", ("SPORT", "STREET")[SETTINGS["bike"]]),
                ("ROUTE", ("DESERT", "CITY")[SETTINGS["route"]]),
                ("WEATHER", ("CLEAR", "CLOUDY", "RAINY")[SETTINGS["weather"]]),
            ]
            for key, rect, row in zip(("bike","route","weather"), MENU_HITBOXES.values(), rows):
                pygame.draw.rect(canvas, (24, 29, 41), rect, border_radius=10)
                pygame.draw.rect(canvas, (220, 28, 55), rect, 2, border_radius=10)
                text(row[0], F_XS, (190, 199, 213), (rect.x+15, rect.centery), "midleft")
                text("<", F_M, WHITE, (rect.right-105, rect.centery), "center")
                text(row[1], F_S, (255, 255, 255), (rect.right-68, rect.centery), "center")
                text(">", F_M, WHITE, (rect.right-24, rect.centery), "center")
            unlocked_count = len(PROFILE["unlocked"])
            text(f"CAREER  //  RUNS {PROFILE['runs']}   COINS {PROFILE['total_coins']}   CORES {PROFILE['total_capsules']}",
                 F_XS, (180, 205, 225), (W // 2, 552), "center")
            text(f"ACHIEVEMENTS  {unlocked_count}/{len(ACHIEVEMENTS)} UNLOCKED",
                 F_XS, GOLD if unlocked_count else (160, 175, 195), (W // 2, 574), "center")
            text("A / TAP ACHIEVEMENTS  //  OPEN CAREER HUB", F_XS, CYAN, (W // 2, 598), "center")
            text("B / T / Y: CHANGE RIDE, ROUTE & WEATHER", F_XS, (210, 218, 230), (W // 2, 640), "center")
            if (pygame.time.get_ticks() // 480) % 2 == 0:
                text("PRESS SPACE  /  TAP TO START", F_S, (255, 255, 255), (W // 2, 620), "center")
            text("C / TAP: DAILY + SEASON MISSIONS", F_XS, GOLD, (W // 2, 690), "center")
            text("A / D: steer   SPACE: jump   S / DOWN / CTRL: brake", F_XS, (230, 230, 240), (W // 2, 720), "center")
            text("S / TAP BELOW: OPEN PILOT UPGRADE STORE", F_XS, GOLD, (W // 2, 754), "center")

        elif self.state == "over" and self.over_t > 28:
            canvas.blit(DIM, (0, 0))
            text("CRASHED!", F_L, (255, 255, 255), (W // 2, 230), "center")
            text(f"Score  {self.score}", F_M, (255, 190, 90), (W // 2, 295), "center")
            text(f"Best   {best}", F_S, (255, 255, 255), (W // 2, 335), "center")
            text(f"Coins  {self.coins}", F_S, GOLD, (W // 2, 365), "center")
            canvas.blit(SMALL_BANNER, SMALL_BANNER.get_rect(center=(W // 2, 430)))
            if self.over_t > 42 and (pygame.time.get_ticks() // 480) % 2 == 0:
                text("SPACE / TAP to retry", F_S, (255, 255, 255), (W // 2, 510), "center")

        if self.paused:
            canvas.blit(DIM, (0, 0))
            panel = pygame.Rect(42, 278, W - 84, 360)
            pygame.draw.rect(canvas, (15, 21, 34), panel, border_radius=18)
            pygame.draw.rect(canvas, (225, 28, 55), panel, 2, border_radius=18)
            text("PAUSED", F_L, (255, 255, 255), (W // 2, 326), "center")
            text("GAME SESSION", F_XS, (160, 180, 205), (W // 2, 356), "center")
            labels = (("resume", "RESUME  //  CONTINUE"),
                      ("restart", "RESTART  //  NEW RUN"),
                      ("menu", "MAIN MENU  //  SETTINGS"))
            for key, label in labels:
                rect = PAUSE_HITBOXES[key]
                pygame.draw.rect(canvas, (29, 38, 55), rect, border_radius=10)
                pygame.draw.rect(canvas, (225, 28, 55) if key == "restart" else (105, 125, 153),
                                 rect, 2, border_radius=10)
                text(label, F_S, WHITE, rect.center, "center")
            text("SPACE / P: RESUME     R: RESTART     M: MENU",
                 F_XS, (190, 202, 220), (W // 2, 610), "center")

        if self.flash > 0:
            FLASH_OVERLAY.fill((255, 50, 40, min(220, self.flash * 10)))
            canvas.blit(FLASH_OVERLAY, (0, 0))


# ---------------------------------------------------------------- main loop
game = Game("menu")
running = True

while running:
    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            running = False
            break

        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE or (game.state in ("career", "missions") and ev.key == pygame.K_BACKSPACE):
                if game.state in ("career", "missions", "shop"):
                    game = Game("menu")
                elif game.state == "play" and not game.paused:
                    game.paused = True
                elif game.paused:
                    game.paused = False
                else:
                    running = False
                    break
            if ev.key == pygame.K_p and game.state == "play":
                game.paused = not game.paused

            if game.state == "shop" and ev.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                item_key = {pygame.K_1: "engine", pygame.K_2: "control", pygame.K_3: "armor"}[ev.key]
                ok, msg = buy_shop_item(item_key)
                print(msg)
            if game.state == "menu":
                if ev.key == pygame.K_a:
                    game = Game("career")
                elif ev.key == pygame.K_c:
                    game = Game("missions")
                elif ev.key == pygame.K_s:
                    game = Game("shop")
                elif ev.key == pygame.K_b:
                    SETTINGS["bike"] = (SETTINGS["bike"] + 1) % 2
                elif ev.key == pygame.K_t:
                    SETTINGS["route"] = (SETTINGS["route"] + 1) % 2
                elif ev.key == pygame.K_y:
                    SETTINGS["weather"] = (SETTINGS["weather"] + 1) % 3
            if game.paused and ev.key == pygame.K_r:
                game = Game("play")
                continue
            if game.paused and ev.key == pygame.K_m:
                game = Game("menu")
                continue
            go = ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_r, pygame.K_UP, pygame.K_w)
            if go:
                if game.paused:
                    game.paused = False
                elif game.state == "menu" or (game.state == "over" and game.over_t > 22):
                    game = Game("play")
                elif game.state == "play" and ev.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                    game.jump()

        elif ev.type == pygame.MOUSEBUTTONDOWN:
            mx, my = ev.pos
            if game.state == "play" and (mx-(W-165))**2 + (my-(H-100))**2 <= 43**2:
                game.touch_brake = True
            elif game.state == "play" and (mx-(W-70))**2 + (my-(H-100))**2 <= 43**2:
                game.touch_jump_pressed = True
                game.jump()
            elif game.paused:
                action = next((key for key, rect in PAUSE_HITBOXES.items() if rect.collidepoint(mx, my)), None)
                if action == "resume":
                    game.paused = False
                elif action == "restart":
                    game = Game("play")
                elif action == "menu":
                    game = Game("menu")
            elif game.state == "menu":
                hit = next((key for key, rect in MENU_HITBOXES.items() if rect.collidepoint(mx, my)), None)
                if hit == "bike": SETTINGS["bike"] = (SETTINGS["bike"] + 1) % 2
                elif hit == "route": SETTINGS["route"] = (SETTINGS["route"] + 1) % 2
                elif hit == "weather": SETTINGS["weather"] = (SETTINGS["weather"] + 1) % 3
                elif 550 <= my <= 590: game = Game("career")
                elif 680 <= my <= 735: game = Game("missions")
                elif my >= 738: game = Game("shop")
                else: game = Game("play")
            elif game.state == "shop":
                row = next((k for k, yy in (("engine",235),("control",365),("armor",495)) if yy <= my <= yy+108), None)
                if row: buy_shop_item(row)
                else: game = Game("menu")
            elif game.state in ("career", "missions"):
                game = Game("menu")
            elif game.state == "over" and game.over_t > 22:
                game = Game("play")
        elif ev.type == pygame.MOUSEBUTTONUP:
            game.touch_brake = False
            game.touch_jump_pressed = False
        elif ev.type == pygame.FINGERDOWN:
            mx, my = int(ev.x * W), int(ev.y * H)
            if game.state == "play" and (mx-(W-165))**2 + (my-(H-100))**2 <= 43**2:
                game.touch_brake = True
            elif game.state == "play" and (mx-(W-70))**2 + (my-(H-100))**2 <= 43**2:
                game.touch_jump_pressed = True
                game.jump()
            elif game.paused:
                action = next((key for key, rect in PAUSE_HITBOXES.items() if rect.collidepoint(mx, my)), None)
                if action == "resume":
                    game.paused = False
                elif action == "restart":
                    game = Game("play")
                elif action == "menu":
                    game = Game("menu")
            elif game.state == "menu":
                hit = next((key for key, rect in MENU_HITBOXES.items() if rect.collidepoint(mx, my)), None)
                if hit == "bike": SETTINGS["bike"] = (SETTINGS["bike"] + 1) % 2
                elif hit == "route": SETTINGS["route"] = (SETTINGS["route"] + 1) % 2
                elif hit == "weather": SETTINGS["weather"] = (SETTINGS["weather"] + 1) % 3
                elif 550 <= my <= 590: game = Game("career")
                elif 680 <= my <= 735: game = Game("missions")
                elif my >= 738: game = Game("shop")
                else: game = Game("play")
            elif game.state == "shop":
                row = next((k for k, yy in (("engine",235),("control",365),("armor",495)) if yy <= my <= yy+108), None)
                if row: buy_shop_item(row)
                else: game = Game("menu")
            elif game.state in ("career", "missions"):
                game = Game("menu")
            elif game.state == "over" and game.over_t > 22:
                game = Game("play")
        elif ev.type == pygame.FINGERUP:
            game.touch_brake = False
            game.touch_jump_pressed = False

    if not running:
        break

    mdir = 0
    if game.state == "play" and not game.paused and pygame.mouse.get_pressed()[0]:
        mx, my = pygame.mouse.get_pos()
        on_brake = (mx-(W-165))**2 + (my-(H-100))**2 <= 43**2
        on_jump = (mx-(W-70))**2 + (my-(H-100))**2 <= 43**2
        if not (on_brake or on_jump):
            mdir = -1 if mx < W / 2 else 1

    game.update(pygame.key.get_pressed(), mdir)
    _boost_audio_now = (game.state == "play" and not game.paused and
                        (game.boost_t > 0 or game.special_t > 0))
    if _boost_audio_now and not _last_boost_audio:
        sfx("rev", 0.78)
    _last_boost_audio = _boost_audio_now
    if ENGINE_LOOPS:
        try:
            if game.paused or game.state == "over":
                _engine_level = 0.0
            elif game.state == "menu":
                _engine_level = 0.035
            else:
                _engine_level = min(0.22, 0.035 + game.speed * 0.0032)
                if game.boost_t > 0 or game.special_t > 0:
                    _engine_level = min(0.25, _engine_level * 1.18)
                if game.braking:
                    _engine_level *= 0.62
            _rev = clamp((game.speed - 8.0) / 38.0, 0.0, 1.0)
            _weights = (max(0.0, 1.0 - _rev * 2.0),
                        max(0.0, 1.0 - abs(_rev - 0.5) * 2.0),
                        max(0.0, (_rev - 0.35) / 0.65))
            _weight_sum = max(0.001, sum(_weights))
            for _snd, _weight in zip(ENGINE_LOOPS, _weights):
                _snd.set_volume(_engine_level * _weight / _weight_sum)
        except Exception:
            pass
    game.draw()

    # Subtle camera follow: steering lean and road rhythm influence the frame.
    speed_factor = clamp((game.speed - 18.0) / 20.0, 0.0, 1.0) if game.state == "play" else 0.0
    cam_sway = int(clamp(-game.lean * 0.22, -4, 4))
    cam_bob = int(math.sin(game.travel * 0.075) * (1.0 + speed_factor * 1.8)) if game.state == "play" else 0
    ox, oy = cam_sway, cam_bob
    if game.shake > 0:
        shake_power = max(1, int(8 * min(1.0, game.shake / 18.0)))
        ox += random.randint(-shake_power, shake_power)
        oy += random.randint(-shake_power, shake_power)
    screen.fill((0, 0, 0))
    screen.blit(canvas, (ox, oy))
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()





