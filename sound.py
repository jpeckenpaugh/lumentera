from array import array

import pygame

from settings import *


class SoundBank:
    MASTER_VOLUME = 0.7
    ATTACK_SECONDS = 0.006
    RELEASE_FRACTION = 0.55
    RELEASE_DEPTH = 0.85
    NOTE_GAP_SECONDS = 0.018

    def __init__(self):
        mixer_init = pygame.mixer.get_init()
        self.enabled = mixer_init is not None
        self.muted = False
        self.channels = 1
        self.sample_rate = SAMPLE_RATE
        self.sounds = {}
        self._voice_by_name = {}
        if not self.enabled:
            return

        # The web (Pygbag/SDL) mixer ignores pre_init and runs at 48 kHz. Generate
        # samples at whatever rate the mixer actually opened with, or the buffers
        # play fast and cut short.
        self.sample_rate, _format, self.channels = mixer_init

        self.sounds = {
            "jump": self.make_sequence([(520, 0.055), (760, 0.065)], 0.28),
            "spore": self.make_sequence([(1040, 0.045), (1560, 0.08)], 0.34),
            "enemy": self.make_sequence([(260, 0.07), (180, 0.08), (120, 0.07)], 0.36),
            "death": self.make_sequence([(420, 0.08), (300, 0.09), (190, 0.14)], 0.38),
            "complete": self.make_sequence([(620, 0.08), (780, 0.08), (930, 0.1), (1240, 0.16)], 0.34),
        }
        self.setup_voices()

    def setup_voices(self):
        # One dedicated channel per effect means a quick retrigger restarts that
        # sound instead of stealing the channel of a longer effect.
        voice_count = max(16, len(self.sounds))
        pygame.mixer.set_num_channels(voice_count)
        for index, name in enumerate(self.sounds):
            channel = pygame.mixer.Channel(index)
            channel.set_volume(self.MASTER_VOLUME)
            self._voice_by_name[name] = channel

    def play(self, name):
        if self.muted:
            return
        sound = self.sounds.get(name)
        channel = self._voice_by_name.get(name)
        if sound and channel:
            channel.play(sound)

    def toggle_muted(self):
        self.muted = not self.muted
        if self.muted:
            pygame.mixer.stop()

    def debug_info(self):
        if not self.enabled:
            return "audio: disabled"
        state = "muted" if self.muted else "on"
        return f"audio: {self.sample_rate} Hz  {self.channels} ch  {state}"

    def make_sequence(self, notes, volume):
        samples = array("h")
        for frequency, duration in notes:
            samples.extend(self.make_square_note(frequency, duration, volume))
            samples.extend([0] * int(self.sample_rate * self.NOTE_GAP_SECONDS))
        if self.channels > 1:
            stereo = array("h")
            for sample in samples:
                stereo.extend([sample] * self.channels)
            samples = stereo
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def make_square_note(self, frequency, duration, volume):
        sample_count = int(self.sample_rate * duration)
        amplitude = round(32767 * volume)
        half_period = max(1, round(self.sample_rate / frequency / 2))
        attack_samples = max(1, round(self.sample_rate * self.ATTACK_SECONDS))
        release_start = sample_count * self.RELEASE_FRACTION
        release_span = max(1, sample_count - release_start)
        samples = array("h")
        for i in range(sample_count):
            if i < attack_samples:
                envelope = i / attack_samples
            elif i < release_start:
                envelope = 1.0
            else:
                release = (i - release_start) / release_span
                envelope = 1.0 - release * self.RELEASE_DEPTH
            value = amplitude if (i // half_period) % 2 == 0 else -amplitude
            samples.append(round(value * envelope))
        return samples
