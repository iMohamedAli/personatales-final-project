import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

# Load the model
model = Qwen3TTSModel.from_pretrained(
    "Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice", device_map="cuda:0", dtype=torch.float32
)

# Story Content
STORY = """
Once upon a time, there was a little boy named Noah who lived near a whispering forest. 
One sunny morning, Noah found a golden key hidden beneath a giant oak tree. 
'I wonder what this opens?' he whispered to himself, his eyes bright with wonder.
"""

# Define the Voice Personas
INSTRUCTION = "Warm and gentle storytelling voice, like reading a bedtime story to a young child. Slow, expressive, and soothing."
voices = [
    {
        "name": "Aiden",
        "instruction": INSTRUCTION,
        "filename": "story_aiden_bedtime.wav",
    },
    {
        "name": "Ryan",
        "instruction": INSTRUCTION,
        "filename": "story_ryan_adventure.wav",
    },
]

# Generate and Save
print("Starting generation...")

for voice in voices:
    print(f"Generating voice for: {voice['name']}...")

    wavs, sr = model.generate_custom_voice(
        text=STORY,
        language="English",
        speaker=voice["name"],
        instruct=voice["instruction"],
        attn_implementation="sdpa",
    )

    # Save the generated audio
    sf.write(voice["filename"], wavs[0], sr)
    print(f"Saved {voice['filename']} successfully!")

print("\nAll audio files generated!")
