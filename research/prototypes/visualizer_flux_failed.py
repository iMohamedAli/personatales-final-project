import torch
from diffusers import BitsAndBytesConfig, FluxPipeline, FluxTransformer2DModel
from transformers import T5EncoderModel


class BookVisualizer:
    def __init__(self, model_id="black-forest-labs/FLUX.1-schnell"):
        self.device = "cuda"

        # Setup Quantization
        quant_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_quant_type="nf4",
        )

        print("Loading 4-bit Flux Transformer...")
        transformer = FluxTransformer2DModel.from_pretrained(
            model_id,
            subfolder="transformer",
            quantization_config=quant_config,
            torch_dtype=torch.float16,
        )

        print("Loading 4-bit Text Encoder (T5)...")
        text_encoder_2 = T5EncoderModel.from_pretrained(
            model_id,
            subfolder="text_encoder_2",
            quantization_config=quant_config,
            torch_dtype=torch.float16,
        )

        # Assemble Pipeline
        print("Assembling Pipeline...")
        self.pipe = FluxPipeline.from_pretrained(
            model_id,
            transformer=transformer,
            text_encoder_2=text_encoder_2,
            torch_dtype=torch.float16,
        )

        # Finalizing Memory Optimizations
        print("Finalizing Memory Optimizations...")
        self.pipe.enable_model_cpu_offload()

    def generate_page(self, prompt):
        print(f"Generating image for: {prompt[:50]}...")

        image = self.pipe(
            prompt=prompt,
            guidance_scale=0.0,
            num_inference_steps=4,
            max_sequence_length=256,
            height=512,
            width=512,
        ).images[0]

        return image


if __name__ == "__main__":
    visualizer = BookVisualizer()

    prompt = "A cozy bedroom with a white crib and a red toy car sitting on a nightstand. Soft, warm lighting with a gentle glow. The red toy car sits proudly on the mat, surrounded by stuffed animals. Camera angle: overhead view showing the car and the stuffed animals around it."

    try:
        page_image = visualizer.generate_page(prompt)
        page_image.save("flux_1_result.png")
        print("Success! Image saved")
    except Exception as e:
        print(f"An error occurred during generation: {e}")
