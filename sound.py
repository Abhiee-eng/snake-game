"""Procedural sound effects and looping background music using pure Python.

All audio assets are synthesized in memory as 16-bit PCM WAV data so the game
runs with crisp sound effects and background music without external audio files.
"""

import io
import math
import struct
import wave
from typing import Optional

import pygame


SAMPLE_RATE = 44100


def _encode_wav(samples: list[float]) -> bytes:
    """Convert normalized float samples (-1.0..1.0) into an in-memory WAV buffer."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for sample in samples:
            clamped = max(-1.0, min(1.0, sample))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wav_file.writeframes(bytes(frames))
    return buffer.getvalue()


def _create_eat_sound() -> bytes:
    """Bright ascending two-note retro chime."""
    duration = 0.16
    total = int(SAMPLE_RATE * duration)
    samples: list[float] = []
    for i in range(total):
        t = i / SAMPLE_RATE
        # Smooth upward pitch jump halfway through the chime
        freq = 587.33 if t < 0.065 else 880.0  # D5 -> A5
        env = math.exp(-t * 18.0) * min(1.0, t * 220.0)
        tone = 0.72 * math.sin(2.0 * math.pi * freq * t)
        harmonic = 0.28 * math.sin(2.0 * math.pi * freq * 2.0 * t)
        samples.append(0.35 * env * (tone + harmonic))
    return _encode_wav(samples)


def _create_level_up_sound() -> bytes:
    """Crisp three-note ascending fanfare when speed level increases."""
    notes = [(523.25, 0.00), (659.25, 0.07), (1046.50, 0.14)]
    duration = 0.34
    total = int(SAMPLE_RATE * duration)
    samples = [0.0] * total
    for freq, start in notes:
        start_idx = int(start * SAMPLE_RATE)
        note_len = int(0.18 * SAMPLE_RATE)
        for j in range(note_len):
            idx = start_idx + j
            if idx >= total:
                break
            t = j / SAMPLE_RATE
            env = math.exp(-t * 14.0) * min(1.0, t * 260.0)
            wave_val = math.sin(2.0 * math.pi * freq * t)
            samples[idx] += 0.22 * env * wave_val
    return _encode_wav(samples)


def _create_game_over_sound() -> bytes:
    """Descending synth tone for collision / game over."""
    notes = [(330.0, 0.00, 0.16), (261.63, 0.13, 0.18), (196.0, 0.28, 0.36)]
    duration = 0.68
    total = int(SAMPLE_RATE * duration)
    samples = [0.0] * total
    for freq, start, length in notes:
        start_idx = int(start * SAMPLE_RATE)
        note_len = int(length * SAMPLE_RATE)
        for j in range(note_len):
            idx = start_idx + j
            if idx >= total:
                break
            t = j / SAMPLE_RATE
            env = math.exp(-t * 5.2) * min(1.0, t * 180.0)
            # Soft saw-like blend using first three harmonics
            sig = (
                0.65 * math.sin(2.0 * math.pi * freq * t)
                + 0.25 * math.sin(2.0 * math.pi * freq * 2.0 * t)
                + 0.10 * math.sin(2.0 * math.pi * freq * 3.0 * t)
            )
            samples[idx] += 0.32 * env * sig
    return _encode_wav(samples)


def _create_ui_click_sound() -> bytes:
    """Subtle soft click for UI actions and pause toggle."""
    duration = 0.06
    total = int(SAMPLE_RATE * duration)
    samples: list[float] = []
    for i in range(total):
        t = i / SAMPLE_RATE
        env = math.exp(-t * 55.0) * min(1.0, t * 500.0)
        samples.append(0.18 * env * math.sin(2.0 * math.pi * 660.0 * t))
    return _encode_wav(samples)


def _create_background_music() -> bytes:
    """Generate a mellow, seamless looping synthwave-inspired arpeggio loop."""
    bpm = 110.0
    step_duration = 60.0 / bpm / 2.0  # Eighth notes (~0.2727s)
    # 4-bar chord progression: Am - F - C - G (8 eighth notes per bar)
    chords = [
        (110.00, [220.00, 261.63, 329.63, 440.00]),  # A minor
        (87.31, [174.61, 220.00, 261.63, 349.23]),   # F major
        (130.81, [196.00, 261.63, 329.63, 392.00]),  # C major
        (98.00, [196.00, 246.94, 293.66, 392.00]),   # G major
    ]
    arp_pattern = [0, 1, 2, 3, 2, 1, 2, 3]
    total_steps = len(chords) * len(arp_pattern)
    duration = total_steps * step_duration
    total = int(SAMPLE_RATE * duration)
    samples = [0.0] * total

    for bar_idx, (bass_freq, arp_notes) in enumerate(chords):
        bar_start = bar_idx * len(arp_pattern) * step_duration
        bar_len = len(arp_pattern) * step_duration
        bar_start_idx = int(bar_start * SAMPLE_RATE)
        bar_samples = int(bar_len * SAMPLE_RATE)

        # Warm ambient bass pad across the bar
        for j in range(bar_samples):
            idx = bar_start_idx + j
            if idx >= total:
                break
            t = j / SAMPLE_RATE
            fade_in = min(1.0, t / 0.08)
            fade_out = min(1.0, (bar_len - t) / 0.10)
            env = fade_in * fade_out
            pad = (
                0.70 * math.sin(2.0 * math.pi * bass_freq * t)
                + 0.30 * math.sin(2.0 * math.pi * bass_freq * 2.0 * t)
            )
            samples[idx] += 0.08 * env * pad

        # Plucky melodic arpeggio
        for step_idx, note_slot in enumerate(arp_pattern):
            freq = arp_notes[note_slot]
            step_start = bar_start + step_idx * step_duration
            start_sample = int(step_start * SAMPLE_RATE)
            note_samples = int(step_duration * 0.92 * SAMPLE_RATE)
            for j in range(note_samples):
                idx = start_sample + j
                if idx >= total:
                    break
                t = j / SAMPLE_RATE
                env = math.exp(-t * 9.5) * min(1.0, t * 240.0)
                tone = (
                    0.82 * math.sin(2.0 * math.pi * freq * t)
                    + 0.18 * math.sin(2.0 * math.pi * freq * 2.0 * t)
                )
                samples[idx] += 0.095 * env * tone

    return _encode_wav(samples)


class SoundManager:
    """Manages synthesized SFX, looping background music, and mute state."""

    def __init__(self) -> None:
        self.available = False
        self.muted = False
        self.eat_sound: Optional[pygame.mixer.Sound] = None
        self.level_up_sound: Optional[pygame.mixer.Sound] = None
        self.game_over_sound: Optional[pygame.mixer.Sound] = None
        self.click_sound: Optional[pygame.mixer.Sound] = None
        self._music_loaded = False

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512)
            self.eat_sound = pygame.mixer.Sound(file=io.BytesIO(_create_eat_sound()))
            self.level_up_sound = pygame.mixer.Sound(file=io.BytesIO(_create_level_up_sound()))
            self.game_over_sound = pygame.mixer.Sound(file=io.BytesIO(_create_game_over_sound()))
            self.click_sound = pygame.mixer.Sound(file=io.BytesIO(_create_ui_click_sound()))
            music_buffer = io.BytesIO(_create_background_music())
            pygame.mixer.music.load(music_buffer)
            pygame.mixer.music.set_volume(0.32)
            self._music_loaded = True
            self.available = True
        except pygame.error:
            # Running headless or without an audio output device
            self.available = False

    def start_music(self) -> None:
        """Start looping background music if available and not muted."""
        if not self.available or not self._music_loaded:
            return
        if not pygame.mixer.music.get_busy():
            pygame.mixer.music.play(loops=-1)
        pygame.mixer.music.set_volume(0.0 if self.muted else 0.32)

    def pause_music(self) -> None:
        """Lower background music volume softly while paused."""
        if self.available and self._music_loaded:
            pygame.mixer.music.set_volume(0.0 if self.muted else 0.12)

    def resume_music(self) -> None:
        """Restore background music volume when active."""
        if self.available and self._music_loaded:
            pygame.mixer.music.set_volume(0.0 if self.muted else 0.32)

    def toggle_mute(self) -> bool:
        """Toggle mute for music and sound effects. Returns new muted state."""
        self.muted = not self.muted
        if self.available and self._music_loaded:
            pygame.mixer.music.set_volume(0.0 if self.muted else 0.32)
        return self.muted

    def play_eat(self) -> None:
        if self.available and not self.muted and self.eat_sound:
            self.eat_sound.play()

    def play_level_up(self) -> None:
        if self.available and not self.muted and self.level_up_sound:
            self.level_up_sound.play()

    def play_game_over(self) -> None:
        if self.available and not self.muted and self.game_over_sound:
            self.game_over_sound.play()

    def play_click(self) -> None:
        if self.available and not self.muted and self.click_sound:
            self.click_sound.play()
