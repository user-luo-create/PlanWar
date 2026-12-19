import math
import random
import struct
import wave
from pathlib import Path


SAMPLE_RATE = 22050
ASSETS_DIR = Path(__file__).resolve().parent / "assets"


def write_wave(filename, samples):
    output_path = ASSETS_DIR / filename
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output_path), "wb") as sound_file:
        sound_file.setnchannels(1)
        sound_file.setsampwidth(2)
        sound_file.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for sample in samples:
            value = max(-1.0, min(1.0, sample))
            frames.extend(struct.pack("<h", round(value * 32767)))
        sound_file.writeframes(frames)


def tone(duration, start_frequency, end_frequency, volume=0.25):
    sample_count = round(duration * SAMPLE_RATE)
    samples = []
    phase = 0.0
    for index in range(sample_count):
        progress = index / max(sample_count - 1, 1)
        frequency = start_frequency + (end_frequency - start_frequency) * progress
        envelope = min(1.0, progress * 18) * (1.0 - progress) ** 0.7
        samples.append(math.sin(phase) * volume * envelope)
        phase += 2 * math.pi * frequency / SAMPLE_RATE
    return samples


def explosion(duration=0.25):
    sample_count = round(duration * SAMPLE_RATE)
    noise = random.Random(42)
    return [
        noise.uniform(-1.0, 1.0) * 0.34 * math.exp(-6 * index / sample_count)
        for index in range(sample_count)
    ]


def main():
    write_wave("shoot.wav", tone(0.08, 1250, 420, 0.24))
    write_wave("explosion.wav", explosion())
    write_wave("gameover.wav", tone(0.5, 720, 190, 0.28))
    write_wave("restart.wav", tone(0.15, 440, 980, 0.24))


if __name__ == "__main__":
    main()
