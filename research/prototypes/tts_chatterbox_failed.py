import torchaudio as ta
from chatterbox.tts import ChatterboxTTS

OUTPUT_FILE = "output_story_chatter.wav"

# Emotion intensity: 0.0 (flat) and 1.0 (very dramatic)
EXAGGERATION = 0.6

# Pacing / style: lower = slower, more relaxed narration
CFG_WEIGHT = 0.3

# Optional: path to a ~10 sec WAV of any voice for voice cloning
# Set to None to use the default built-in voice
REFERENCE_AUDIO = None  # e.g. "my_voice.wav"

STORY = """\
Once upon a time, in a tiny mushroom house at the edge of a very, very large forest, \
there lived a little fox named Finn. \
Finn had a problem. \
Every single morning he woke up, stretched his bushy tail, and tried to roar like a lion... \
but all that came out was a tiny, squeaky eep.

One bright morning, Finn decided to visit the old owl who lived in the tallest oak tree. \
Excuse me, wise owl, said Finn very politely, why can't I roar like a lion?

The owl opened one sleepy eye and said slowly... \
Young fox, a fox does NOT roar. \
A fox is CLEVER. A fox is QUICK. A fox is... simply a fox.

Finn thought about this for a very, very long time. \
But what if I want to be something MORE? he asked.

The owl smiled the kind of smile that only very old owls can smile. \
Then be the BEST something-more you can possibly imagine.

And from that day on, Finn practised every morning and every evening... \
until one day, he let out the most magnificent, ear-splitting HOWL \
that rang through the ENTIRE forest. \
The birds stopped singing. The rabbits froze. \
And then... slowly... everyone began to smile. \
Because it was the most beautiful sound any of them had ever heard.

And Finn the fox was never, ever sad about not roaring again. The end.\
"""


def main():
    print("\n  Loading Chatterbox TTS model...")

    model = ChatterboxTTS.from_pretrained(device="cuda")

    print(f"  Model loaded. Sample rate: {model.sr} Hz")
    print(f"  Exaggeration : {EXAGGERATION}")
    print(f"  CFG weight   : {CFG_WEIGHT}")
    print(f"  Reference    : {REFERENCE_AUDIO or 'default voice'}\n")

    kwargs = dict(
        text=STORY,
        exaggeration=EXAGGERATION,
        cfg_weight=CFG_WEIGHT,
    )

    if REFERENCE_AUDIO:
        kwargs["audio_prompt_path"] = REFERENCE_AUDIO

    wav = model.generate(**kwargs)

    ta.save(OUTPUT_FILE, wav, model.sr)

    duration = wav.shape[-1] / model.sr
    mins, secs = divmod(int(duration), 60)
    print(f"  Done! Saved to: {OUTPUT_FILE}  ({mins}m {secs}s)")


if __name__ == "__main__":
    main()
