import cv2
import numpy as np
from typing import Tuple

def _ensure_uint8(img: np.ndarray) -> np.ndarray:
    return np.clip(img, 0, 255).astype(np.uint8)

def add_scanlines(frame: np.ndarray, intensity: float = 0.25, line_height: int = 2) -> np.ndarray:
    h, w = frame.shape[:2]
    overlay = frame.copy().astype(np.float32)
    for y in range(0, h, line_height*2):
        overlay[y:y+line_height, :] *= (1.0 - intensity)
    return _ensure_uint8(overlay)

def rgb_split(frame: np.ndarray, shift: Tuple[int, int] = (2, -2)) -> np.ndarray:
    # Shift R and B channels in opposite directions for a chromatic aberration look
    dx, dy = shift
    h, w = frame.shape[:2]
    b, g, r = cv2.split(frame)
    M1 = np.float32([[1, 0, dx], [0, 1, dy]])
    M2 = np.float32([[1, 0, -dx], [0, 1, -dy]])
    r = cv2.warpAffine(r, M1, (w, h), borderMode=cv2.BORDER_REFLECT)
    b = cv2.warpAffine(b, M2, (w, h), borderMode=cv2.BORDER_REFLECT)
    return cv2.merge([b, g, r])

def chroma_shift(frame: np.ndarray, amt: float = 5.0) -> np.ndarray:
    # Subtle UV shift in YUV space
    yuv = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV).astype(np.float32)
    y, u, v = cv2.split(yuv)
    u = cv2.GaussianBlur(u, (0, 0), amt)
    v = cv2.GaussianBlur(v, (0, 0), amt)
    yuv = cv2.merge([y, u, v]).astype(np.uint8)
    return cv2.cvtColor(yuv, cv2.COLOR_YUV2BGR)

def vignette(frame: np.ndarray, strength: float = 0.6) -> np.ndarray:
    rows, cols = frame.shape[:2]
    # Create vignette mask using Gaussian kernels
    kernel_x = cv2.getGaussianKernel(cols, cols*0.5)
    kernel_y = cv2.getGaussianKernel(rows, rows*0.5)
    kernel = kernel_y @ kernel_x.T
    mask = kernel / kernel.max()
    mask = (1 - strength) + strength * mask
    out = frame.astype(np.float32)
    out *= mask[..., None]
    return _ensure_uint8(out)

def vhs_noise(frame: np.ndarray, amount: float = 0.06) -> np.ndarray:
    noise = np.random.randn(*frame.shape[:2]).astype(np.float32)
    noise = cv2.GaussianBlur(noise, (0, 0), 1.2)
    noise = (noise - noise.min()) / (noise.max() - noise.min() + 1e-6)
    noise = (noise*255).astype(np.uint8)
    noise_col = cv2.merge([noise, noise, noise])
    out = cv2.addWeighted(frame, 1.0, noise_col, amount, 0)
    return out

def hue_shift(frame: np.ndarray, delta: int = 10) -> np.ndarray:
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    h = (h.astype(np.int16) + delta) % 180
    hsv = cv2.merge([h.astype(np.uint8), s, v])
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)

def zoom_blur(frame: np.ndarray, strength: int = 3) -> np.ndarray:
    h, w = frame.shape[:2]
    center = (w//2, h//2)
    acc = np.zeros_like(frame, dtype=np.float32)
    for i in range(1, strength+1):
        scale = 1 + i*0.02
        M = cv2.getRotationMatrix2D(center, 0, scale)
        warped = cv2.warpAffine(frame, M, (w, h), borderMode=cv2.BORDER_REFLECT)
        acc += warped.astype(np.float32)
    acc = acc / (strength+1) + frame.astype(np.float32) * (1.0/(strength+1))
    return _ensure_uint8(acc)

def overlay_text(frame: np.ndarray, text: str, subtext: str | None = None) -> np.ndarray:
    img = frame.copy()
    h, w = img.shape[:2]
    # Title (Windows 7 era font approximation via Hershey)
    cv2.putText(img, text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (240, 240, 240), 2, cv2.LINE_AA)
    if subtext:
        cv2.putText(img, subtext, (22, 70), cv2.FONT_HERSHEY_PLAIN, 1.2, (200, 200, 200), 1, cv2.LINE_AA)
    return img
