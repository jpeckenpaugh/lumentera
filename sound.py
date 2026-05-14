from array import array

import pygame

from settings import *

class SoundBank:
    def __init__(self):
        self.enabled = pygame.mixer.get_init() is not None
        self.sounds = {}
        if not self.enabled:
            return

        self.sounds = {
            "jump": self.make_sequence([(520, 0.055), (760, 0.065)], 0.28),
            "spore": self.make_sequence([(1040, 0.045), (1560, 0.08)], 0.34),
            "enemy": self.make_sequence([(260, 0.07), (180, 0.08), (120, 0.07)], 0.36),
            "death": self.make_sequence([(420, 0.08), (300, 0.09), (190, 0.14)], 0.38),
            "complete": self.make_sequence([(620, 0.08), (780, 0.08), (930, 0.1), (1240, 0.16)], 0.34),
        }

    def play(self, name):
        sound = self.sounds.get(name)
        if sound:
            sound.play()

    def make_sequence(self, notes, volume):
        samples = array("h")
        for frequency, duration in notes:
            samples.extend(self.make_square_note(frequency, duration, volume))
            samples.extend([0] * int(SAMPLE_RATE * 0.018))
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def make_square_note(self, frequency, duration, volume):
        sample_count = int(SAMPLE_RATE * duration)
        amplitude = round(32767 * volume)
        half_period = max(1, round(SAMPLE_RATE / frequency / 2))
        samples = array("h")
        for i in range(sample_count):
            envelope = 1 - i / sample_count
            value = amplitude if (i // half_period) % 2 == 0 else -amplitude
            samples.append(round(value * envelope))
        return samples

