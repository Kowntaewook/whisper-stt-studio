"""Generate Korean reply audio using the local Supertonic model on CPU."""
import io
import wave

import numpy as np
from supertonic import TTS

from models import model_dir


class KoreanSpeech:
    def __init__(self):
        self.engine = TTS(
            model="supertonic-2", model_dir=model_dir("tts"), auto_download=False,
            intra_op_num_threads=4, inter_op_num_threads=1,
        )
        self.voice = self.engine.get_voice_style("F1")

    def wav(self, text):
        samples, _ = self.engine.synthesize(
            text, voice_style=self.voice, lang="ko", total_steps=5,
        )
        pcm = (np.clip(samples.ravel(), -1, 1) * 32767).astype("<i2")
        output = io.BytesIO()
        with wave.open(output, "wb") as wav:
            wav.setparams((1, 2, self.engine.sample_rate, 0, "NONE", "not compressed"))
            wav.writeframes(pcm.tobytes())
        return output.getvalue()
