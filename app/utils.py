import random
from dataclasses import dataclass

@dataclass
class RemixSettings:
    duration_limit: float | None = None  # seconds, None means use full duration
    chaos: float = 0.6                   # 0..1, higher = wilder
    seed: int | None = None
    target_fps: int = 30
    scale: float = 1.0                   # 1.0 = original size
    enable_crt: bool = True
    enable_vhs: bool = True
    enable_rgb_split: bool = True
    enable_text_overlay: bool = True
    title_text: str = "Nostalgia Remix"
    add_timestamp: bool = True

def rng(seed: int | None) -> random.Random:
    r = random.Random()
    if seed is not None:
        r.seed(seed)
    return r
