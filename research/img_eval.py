import gc
import json
import os
import time

import clip
import cv2
import numpy as np
import torch
from diffusers import DDIMScheduler, StableDiffusionPipeline, StableDiffusionXLPipeline
from huggingface_hub import hf_hub_download
from insightface.app import FaceAnalysis
from ip_adapter.ip_adapter_faceid import IPAdapterFaceID, IPAdapterFaceIDXL
from PIL import Image

# Configuration
DEVICE = "cuda"
PHOTO_PATH = "test_image.jpg"
OUTPUT_DIR = "results/image_eval"
METRICS_PATH = "results/image_metrics.json"
SEED = 42  # fixed seed for reproducibility

IP_CKPT_SD15 = hf_hub_download(
    repo_id="h94/IP-Adapter-FaceID", filename="ip-adapter-faceid_sd15.bin"
)
IP_CKPT_SDXL = hf_hub_download(
    repo_id="h94/IP-Adapter-FaceID", filename="ip-adapter-faceid_sdxl.bin"
)

os.makedirs(OUTPUT_DIR, exist_ok=True)

# Prompts
TEST_PROMPTS = [
    "a young child looking excitedly at a map of the aquarium, "
    "holding a stuffed animal, children's book illustration, soft watercolor, warm colors",
    "a young child jumping up and down in excitement, carrying a small toy fish, "
    "children's book illustration, soft watercolor, warm colors",
]

NEGATIVE_PROMPT = (
    "ugly, deformed, bad anatomy, blurry, low quality, extra limbs, "
    "text, watermark, photorealistic, dark colors"
)


# Helpers
def flush():
    gc.collect()
    torch.cuda.empty_cache()


# Extract reference face embedding
print("\n[1/4] Extracting face embeddings from reference photo ...")
face_app = FaceAnalysis(
    name="buffalo_l",
    providers=["CUDAExecutionProvider", "CPUExecutionProvider"],
)
face_app.prepare(ctx_id=0, det_size=(640, 640))

ref_image = cv2.imread(PHOTO_PATH)
if ref_image is None:
    raise FileNotFoundError(f"Reference photo not found: {PHOTO_PATH}")

ref_faces = face_app.get(ref_image)
if not ref_faces:
    raise ValueError("No face detected in the reference image -- check PHOTO_PATH.")

ref_embedding = ref_faces[0].normed_embedding  # numpy [512], L2-normalised
faceid_embeds = torch.from_numpy(ref_embedding).unsqueeze(0)  # [1, 512]
print(f"   Reference face embedding extracted (shape: {faceid_embeds.shape})")


# Load CLIP once (shared across all evaluations)
print("[2/4] Loading CLIP model ...")
clip_model, clip_preprocess = clip.load("ViT-B/32", device=DEVICE)
clip_model.eval()
print("   CLIP ready.")


# Metric helpers
def compute_face_similarity(pil_image: Image.Image) -> tuple:
    """
    Re-run InsightFace on the generated image and return
    (cosine_similarity_vs_reference, face_detected).
    """
    img_bgr = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
    faces = face_app.get(img_bgr)
    if not faces:
        return None, False
    gen_emb = faces[0].normed_embedding
    similarity = float(np.dot(ref_embedding, gen_emb))  # both unit vectors
    return round(max(0.0, similarity), 4), True


def compute_clip_score(pil_image: Image.Image, prompt: str):
    """CLIP text-image cosine similarity scaled to [0, 100]."""
    with torch.no_grad():
        img_t = clip_preprocess(pil_image).unsqueeze(0).to(DEVICE)
        txt_t = clip.tokenize([prompt], truncate=True).to(DEVICE)
        i_feat = clip_model.encode_image(img_t)
        t_feat = clip_model.encode_text(txt_t)
        i_feat = i_feat / i_feat.norm(dim=-1, keepdim=True)
        t_feat = t_feat / t_feat.norm(dim=-1, keepdim=True)
        score = (i_feat * t_feat).sum().item()
    return round(float(score) * 100, 2)


# Evaluation function
def evaluate_model(model_name: str, model_type: str) -> dict:
    """
    Load one model + IP-Adapter, generate all prompts, compute metrics,
    then unload from GPU.

    model_type: "sd15" | "sdxl_turbo" | "sdxl"
    """
    print(f"\n{'='*60}")
    print(f"  Evaluating : {model_name}")
    print(f"  Type       : {model_type}")
    print(f"{'='*60}")
    flush()

    noise_scheduler = DDIMScheduler(
        num_train_timesteps=1000,
        beta_start=0.00085,
        beta_end=0.012,
        beta_schedule="scaled_linear",
        steps_offset=1,
        clip_sample=False,
    )

    if model_type == "sd15":
        pipe = StableDiffusionPipeline.from_pretrained(
            model_name,
            torch_dtype=torch.float16,
            scheduler=noise_scheduler,
            variant="fp16",
        ).to(DEVICE)
        ip_model = IPAdapterFaceID(pipe, IP_CKPT_SD15, DEVICE)
        num_steps = 25
        guidance = 7.5
        resolution = 512

    elif model_type == "sdxl_turbo":
        pipe = StableDiffusionXLPipeline.from_pretrained(
            model_name, torch_dtype=torch.float16, variant="fp16"
        ).to(DEVICE)
        ip_model = IPAdapterFaceIDXL(pipe, IP_CKPT_SDXL, DEVICE)
        num_steps = 4
        guidance = 0.0  # CFG must be 0 for Turbo
        resolution = 512

    else:  # sdxl_base
        pipe = StableDiffusionXLPipeline.from_pretrained(
            model_name,
            torch_dtype=torch.float16,
            scheduler=noise_scheduler,
            variant="fp16",
        ).to(DEVICE)
        ip_model = IPAdapterFaceIDXL(pipe, IP_CKPT_SDXL, DEVICE)
        num_steps = 30
        guidance = 7.5
        resolution = 1024

    model_metrics = {"model": model_name, "model_type": model_type, "results": []}

    for i, prompt in enumerate(TEST_PROMPTS):
        print(f"\n  [{i+1}/{len(TEST_PROMPTS)}] Generating ...")
        print(f"  Prompt: {prompt[:80]}...")

        start_time = time.time()

        images = ip_model.generate(
            prompt=prompt,
            negative_prompt=NEGATIVE_PROMPT,
            faceid_embeds=faceid_embeds,
            num_samples=1,
            num_inference_steps=num_steps,
            guidance_scale=guidance,
            scale=0.8,
            width=resolution,
            height=resolution,
            seed=SEED,
        )

        latency = round(time.time() - start_time, 2)
        image = images[0]

        save_path = f"{OUTPUT_DIR}/{model_type}_prompt{i+1}.png"
        image.save(save_path)
        print(f"  Saved: {save_path}  ({latency}s)")

        face_sim, face_found = compute_face_similarity(image)
        clip_score = compute_clip_score(image, prompt)

        print(
            f"  Metrics: latency={latency}s | "
            f"face_similarity={face_sim} | "
            f"face_detected={face_found} | "
            f"clip_score={clip_score}"
        )

        model_metrics["results"].append(
            {
                "prompt_index": i + 1,
                "prompt": prompt,
                "file_path": save_path,
                "latency_seconds": latency,
                "face_detected": face_found,
                "face_similarity": face_sim,
                "clip_score": clip_score,
                "num_steps": num_steps,
                "guidance_scale": guidance,
                "resolution": resolution,
                "seed": SEED,
                "ip_adapter_scale": 0.8,
            }
        )

    # Aggregate summary
    results = model_metrics["results"]
    valid_sim = [
        r["face_similarity"] for r in results if r["face_similarity"] is not None
    ]
    valid_clip = [r["clip_score"] for r in results if r["clip_score"] is not None]
    total_latency = sum(r["latency_seconds"] for r in results)

    model_metrics["summary"] = {
        "total_latency_seconds": round(total_latency, 2),
        "avg_latency_seconds": round(total_latency / len(results), 2),
        "avg_face_similarity": (
            round(sum(valid_sim) / len(valid_sim), 4) if valid_sim else None
        ),
        "avg_clip_score": (
            round(sum(valid_clip) / len(valid_clip), 2) if valid_clip else None
        ),
        "face_detection_rate": sum(r["face_detected"] for r in results) / len(results),
        "images_generated": len(results),
    }

    print(f"\n  Summary for {model_name}:")
    for k, v in model_metrics["summary"].items():
        print(f"    {k}: {v}")

    del ip_model
    del pipe
    flush()

    return model_metrics


# Run all models
print("\n[3/4] Running evaluation pipeline ...\n")
final_report = []

try:
    final_report.append(
        evaluate_model("stable-diffusion-v1-5/stable-diffusion-v1-5", "sd15")
    )
except Exception as e:
    print(f"[ERROR] SD1.5 failed: {e}")

try:
    final_report.append(evaluate_model("stabilityai/sdxl-turbo", "sdxl_turbo"))
except Exception as e:
    print(f"[ERROR] SDXL-Turbo failed: {e}")

try:
    final_report.append(
        evaluate_model("stabilityai/stable-diffusion-xl-base-1.0", "sdxl")
    )
except Exception as e:
    print(f"[ERROR] SDXL-Base failed: {e}")


# Save JSON report
print("\n[4/4] Saving metrics ...")
os.makedirs(os.path.dirname(METRICS_PATH), exist_ok=True)

report_with_meta = {
    "evaluation_date": time.strftime("%Y-%m-%d %H:%M:%S"),
    "reference_photo": PHOTO_PATH,
    "seed": SEED,
    "models": final_report,
}

with open(METRICS_PATH, "w") as f:
    json.dump(report_with_meta, f, indent=4)

print(f"\nDone! Metrics saved to: {METRICS_PATH}")
print(f"Images saved to:        {OUTPUT_DIR}/")

# Comparison table
print("\n" + "=" * 70)
print(f"{'MODEL':<35} {'LATENCY':>9} {'FACE SIM':>10} {'CLIP':>8} {'DET%':>7}")
print("-" * 70)
for m in final_report:
    s = m.get("summary", {})
    name = m["model_type"].upper()
    lat = f"{s.get('avg_latency_seconds', 'N/A')}s"
    fsim = f"{s.get('avg_face_similarity', 'N/A')}"
    clp = f"{s.get('avg_clip_score', 'N/A')}"
    det = f"{int(s.get('face_detection_rate', 0) * 100)}%"
    print(f"{name:<35} {lat:>9} {fsim:>10} {clp:>8} {det:>7}")
print("=" * 70)
