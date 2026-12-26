#!/usr/bin/env python3
"""
Generate the sound effects in src/slingshot/data. Requires numpy and ffmpeg.

    tools/make_sounds.py [output directory]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

RATE = 44100
DATA = Path(__file__).resolve().parent.parent / "src" / "slingshot" / "data"


def times(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def sweep(t, start, end, speed):
    """Return the phase of a tone that glides between two frequencies."""
    frequency = end + (start - end) * np.exp(-speed * t)
    return 2 * np.pi * np.cumsum(frequency) / RATE


def noise(t, seed):
    return np.random.default_rng(seed).uniform(-1, 1, len(t))


def lowpass(signal, cutoff):
    """Filter with a cutoff frequency for each sample."""
    result = np.empty(len(signal))
    level = 0.0
    for i, k in enumerate(1 - np.exp(-2 * np.pi * cutoff / RATE)):
        level += k * (signal[i] - level)
        result[i] = level
    return result


def finish(signal, peak, attack=0.006, release=0.03):
    """Center, fade the ends and set the loudest point."""
    signal = signal - signal.mean()
    fade_in, fade_out = int(attack * RATE), int(release * RATE)
    signal[:fade_in] *= np.linspace(0, 1, fade_in)
    signal[-fade_out:] *= np.linspace(1, 0, fade_out)
    return signal * peak / np.abs(signal).max()


def fire():
    """A high falling zap with a puff of exhaust."""
    t = times(0.4)
    phase = sweep(t, 1650, 850, 8)
    zap = (np.sin(phase) + 0.05 * np.sin(2 * phase)) * np.exp(-10 * t)
    puff = lowpass(noise(t, 1), 900 * np.exp(-8 * t) + 200) * np.exp(-12 * t)
    return finish(zap + 0.35 * puff, 0.35)


def bounce():
    """A short springy ping."""
    t = times(0.2)
    phase = sweep(t, 420, 760, 25)
    return finish(np.sin(phase) * np.exp(-22 * t) + 0.12 * np.sin(2.76 * phase) * np.exp(-45 * t), 0.3)


def impact():
    """A dull thud with falling gravel."""
    t = times(0.55)
    thud = np.sin(sweep(t, 190, 48, 18)) * np.exp(-9 * t)
    gravel = lowpass(noise(t, 2), 1100 * np.exp(-9 * t) + 200) * np.exp(-8 * t)
    return finish(thud + 1.6 * gravel, 0.5)


def blackhole():
    """A tone that wobbles faster and faster as it is swallowed."""
    t = times(0.95)
    progress = t / t[-1]
    phase = 2 * np.pi * np.cumsum(560 * (1 - progress) ** 1.6 + 110) / RATE
    wobble = 0.65 + 0.35 * np.sin(2 * np.pi * (5 * t + 14 * t ** 2))
    swallow = np.minimum(1, t / 0.12) * (1 - progress ** 6)
    return finish((np.sin(phase) + 0.3 * np.sin(2.01 * phase)) * wobble * swallow, 0.4)


def explosion():
    """A blast that fades into a rumble."""
    t = times(1.6)
    cutoff = 1800 * np.exp(-3 * t) + 250
    blast = lowpass(lowpass(noise(t, 3), cutoff), cutoff) * np.exp(-3.2 * t)
    rumble = lowpass(noise(t, 4), np.full(len(t), 110.0)) * np.exp(-2 * t)
    boom = np.sin(sweep(t, 150, 32, 7)) * np.exp(-4 * t)
    # Soft clipping adds weight. The encoding raises the peak of noise.
    return finish(np.tanh(1.1 * (2.2 * blast + 1.5 * rumble + 0.7 * boom)), 0.5, attack=0.012, release=0.3)


def win():
    """A rising fanfare that ends on a held chord."""
    t = times(1.9)
    result = np.zeros(len(t))
    c, e, g, high_c = 523.25, 659.25, 783.99, 1046.5
    for start, frequency, decay in ((0, c, 7), (0.13, e, 7), (0.26, g, 7),
                                    (0.42, high_c, 2.8), (0.42, g, 2.8), (0.42, e, 2.8)):
        note = np.maximum(t - start, 0)
        phase = 2 * np.pi * frequency * note
        tone = np.sin(phase) + 0.12 * np.sin(3 * phase)
        result += tone * np.exp(-decay * note) * np.minimum(1, note / 0.015)
    return finish(result, 0.4, release=0.2)


SOUNDS = (fire, bounce, impact, blackhole, explosion, win)


def save(signal, path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", "-",
                    "-c:a", "libvorbis", "-q:a", "7", "-fflags", "+bitexact", "-flags:a", "+bitexact", str(path)],
                   input=(signal * 32767).astype("<i2").tobytes(), check=True)


def main():
    directory = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA
    for sound in SOUNDS:
        save(sound(), directory / (sound.__name__ + ".ogg"))


if __name__ == "__main__":
    main()
