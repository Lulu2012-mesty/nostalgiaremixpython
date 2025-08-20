from __future__ import annotations
import os, math, random
from typing import List, Callable
import numpy as np
from moviepy.editor import (
    VideoFileClip, AudioFileClip, vfx, afx, concatenate_videoclips, CompositeVideoClip, TextClip
)
from .effects import add_scanlines, rgb_split, chroma_shift, vignette, vhs_noise, hue_shift, zoom_blur, overlay_text
from .utils import RemixSettings, rng

# --- helpers ---

def _rand_segment_times(r: random.Random, duration: float, chaos: float) -> List[tuple[float, float]]:
    """Generate a list of (start, end) tuples covering the video with random, jittery segments."""
    times: List[tuple[float, float]] = []
    t = 0.0
    base = 0.6 - 0.4*chaos  # avg segment length
    while t < duration:
        seg_len = max(0.15, r.uniform(base*0.5, base*1.8))
        start = min(t, duration)
        end = min(t + seg_len, duration)
        times.append((start, end))
        t += seg_len * r.uniform(0.9, 1.3)
    return times

def _effect_frame_func(r: random.Random, settings: RemixSettings) -> Callable:
    # Pick a random chain of effects per segment
    do_crt = settings.enable_crt and (r.random() < 0.9)
    do_vhs = settings.enable_vhs and (r.random() < 0.8)
    do_rgb = settings.enable_rgb_split and (r.random() < 0.8)
    hue = r.randint(-8, 8) if r.random() < 0.7 else 0
    zblur = r.randint(0, 2 + int(3*settings.chaos))

    def f(frame):
        if do_crt: frame = add_scanlines(frame, intensity=0.2 + 0.2*settings.chaos)
        if do_vhs: frame = vhs_noise(frame, amount=0.04 + 0.08*settings.chaos)
        if do_rgb: frame = rgb_split(frame, shift=(int(1+3*settings.chaos), -int(1+3*settings.chaos)))
        frame = chroma_shift(frame, amt=2.0 + 6.0*settings.chaos)
        frame = vignette(frame, strength=0.4 + 0.3*settings.chaos)
        if hue: frame = hue_shift(frame, delta=hue)
        if zblur: frame = zoom_blur(frame, strength=zblur)
        return frame
    return f

def _maybe_text_overlay(r: random.Random, settings: RemixSettings, clip, t0: float) :
    if not settings.enable_text_overlay:
        return clip
    # Occasionally overlay a title/timestamp
    if r.random() < 0.35:
        txt = settings.title_text
        sub = None
        if settings.add_timestamp:
            sub = f"t={t0:.2f}s  seed={settings.seed if settings.seed is not None else '-'}"
        # Use function-based overlay to avoid requiring ImageMagick
        return clip.fl_image(lambda fr: overlay_text(fr, txt, sub))
    return clip

def remix_video(input_path: str, output_path: str, settings: RemixSettings, audio_path: str | None = None) -> str:
    r = rng(settings.seed)
    base = VideoFileClip(input_path)
    base = base.fx(vfx.resize, settings.scale)
    if settings.duration_limit:
        base = base.subclip(0, min(settings.duration_limit, base.duration))
    duration = base.duration

    segments = _rand_segment_times(r, duration, settings.chaos)
    out_clips = []

    for (s, e) in segments:
        seg = base.subclip(s, e)

        # random speed ramp / reverse / freeze frame stutter
        choice = r.random()
        if choice < 0.25 + 0.35*settings.chaos:
            speed = r.uniform(0.5, 1.8 + 2.0*settings.chaos)
            seg = seg.fx(vfx.speedx, speed)
        elif choice < 0.45 + 0.45*settings.chaos:
            seg = seg.fx(vfx.time_mirror)
        else:
            # stutter: hold a frame for a few beats
            if seg.duration > 0.18:
                t_hold = min(0.12 + 0.18*settings.chaos, seg.duration - 0.02)
                seg = concatenate_videoclips([seg.subclip(0, t_hold)] * int(1 + r.randint(1, 3)))

        # occasional hard zoom or jitter
        if r.random() < 0.4 + 0.4*settings.chaos:
            z = 1.0 + r.uniform(0.05, 0.35 + 0.4*settings.chaos)
            seg = seg.fx(vfx.crop, x_center=seg.w/2, y_center=seg.h/2, width=seg.w/z, height=seg.h/z)

        # frame-level effects
        seg = seg.fl_image(_effect_frame_func(r, settings))

        # maybe title/timestamp overlay
        seg = _maybe_text_overlay(r, settings, seg, s)

        # audio stutter/glitch (lightweight)
        if seg.audio:
            if r.random() < 0.5:
                seg = seg.fx(afx.audio_fadein, 0.02).fx(afx.audio_fadeout, 0.02)
            if r.random() < 0.35 + 0.35*settings.chaos:
                seg = seg.fx(afx.volumex, r.uniform(0.7, 1.2))

        out_clips.append(seg)

    out = concatenate_videoclips(out_clips, method="compose")
    out = out.set_fps(settings.target_fps)

    # optional external audio
    if audio_path and os.path.exists(audio_path):
        music = AudioFileClip(audio_path)
        if settings.duration_limit:
            music = music.subclip(0, min(out.duration, settings.duration_limit))
        music = music.fx(afx.audio_fadein, 0.2).fx(afx.audio_fadeout, 0.3).volumex(0.8)
        # Quietly mix with original if exists
        if out.audio:
            out = out.set_audio(CompositeVideoClip([]).set_audio(out.audio.volumex(0.6).audio_fadein(0.05)))
        out = out.set_audio(music.set_duration(out.duration))

    # write result
    codec = "libx264"
    audio_codec = "aac"
    out.write_videofile(output_path, codec=codec, audio_codec=audio_codec, fps=settings.target_fps, threads=4, verbose=False, logger=None)
    base.close()
    out.close()
    return output_path
