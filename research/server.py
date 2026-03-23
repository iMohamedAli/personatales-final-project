import gc
import json
import os
import re
import tempfile
import uuid

import cv2
import generate_storybook_pdf as pdf_gen
import numpy as np
import soundfile as sf
import torch
import uvicorn
from diffusers import AutoencoderKL, DDIMScheduler, StableDiffusionXLPipeline
from fastapi import BackgroundTasks, FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from huggingface_hub import hf_hub_download
from insightface.app import FaceAnalysis
from ip_adapter.ip_adapter_faceid import IPAdapterFaceIDXL
from pydantic import BaseModel
from qwen_tts import Qwen3TTSModel
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig


def load_qwen_if_needed():
    global qwen_model, qwen_tokenizer
    if qwen_model is None or qwen_tokenizer is None:
        print("Reloading Qwen model (was unloaded by a previous job)...")
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.float16,
        )
        qwen_tokenizer = AutoTokenizer.from_pretrained(qwen_model_id)
        if qwen_tokenizer.pad_token is None:
            qwen_tokenizer.pad_token = qwen_tokenizer.eos_token
        qwen_model = AutoModelForCausalLM.from_pretrained(
            qwen_model_id,
            quantization_config=bnb_config,
            device_map="auto",
            attn_implementation="sdpa",
            dtype=torch.float16,
        )
        qwen_model.eval()
        print("Qwen reloaded successfully.")


class PdfPage(BaseModel):
    text: str
    image: str | None = None


class PdfRequest(BaseModel):
    child_name: str
    book_title: str = ""
    pages: list[PdfPage]


def sanitize_filename(text):
    # Remove special characters and replace spaces with underscores
    return re.sub(r"(?u)[^-\w.]", "", text.replace(" ", "_"))


def get_url(job_id, folder_name, filename):
    # Matches the FastAPI mount path
    return f"http://localhost:8000/outputs/{job_id}/{folder_name}/{filename}"


qwen_tokenizer: AutoTokenizer = None
qwen_model: AutoModelForCausalLM = None

FACE_SCALE = 0.8
GUIDANCE_SCALE = 7.5
NUM_STEPS = 30
IMAGE_SIZE = (1024, 1024)

CHILD_STORY_SYSTEM_PROMPT = """Instruction:
You are an expert children's book author.

Write a story for a child who is {target_age} years old.

Language rules:
- Use words and sentence length appropriate for a {target_age}-year-old.
- Keep sentences short and clear.
- Repeat important ideas.

Story rules:
- The story must be happy and comforting.
- No scary characters, threats, or punishments.
- The story must have a beginning, middle, and a happy ending.
"""

NEGATIVE_PROMPT = (
    "ugly, distorted, bad anatomy, scary, dark, violent, adult content, realistic photo, "
    "blurry, low quality, deformed face, extra limbs, extra fingers, mutated hands, "
    "poorly drawn hands, poorly drawn face, multiple people, crowd, text, watermark, "
    "duplicate, clone, copy, twins"
)

FACEID_FILENAME = "ip-adapter-faceid_sdxl.bin"
IP_CKPT_PATH = hf_hub_download(
    repo_id="h94/IP-Adapter-FaceID", filename=FACEID_FILENAME
)


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files to serve generated images/audio to the frontend
os.makedirs("data/outputs", exist_ok=True)
app.mount("/outputs", StaticFiles(directory="data/outputs"), name="outputs")

jobs = {}

# Load Qwen ONCE when the script starts
print("Initializing Qwen")
bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_use_double_quant=True,
    bnb_4bit_compute_dtype=torch.float16,
)

qwen_model_id = "Qwen/Qwen2.5-7B-Instruct"
qwen_device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
qwen_tokenizer = AutoTokenizer.from_pretrained(qwen_model_id)
if qwen_tokenizer.pad_token is None:
    qwen_tokenizer.pad_token = qwen_tokenizer.eos_token

qwen_model = AutoModelForCausalLM.from_pretrained(
    qwen_model_id,
    quantization_config=bnb_config,
    device_map="auto",
    attn_implementation="sdpa",
    dtype=torch.float16,
)
qwen_model.eval()


def run_ai_pipeline(job_id, name, age, prompt, photo_path):
    global qwen_model, qwen_tokenizer
    print(
        f"Starting AI pipeline for job {job_id} with name={name}, age={age}, prompt={prompt}, photo={photo_path}"
    )
    load_qwen_if_needed()
    try:
        # --- STAGE 1: STORY GENERATION (Qwen) ---

        # --- Validate the prompt ---
        validation_system_prompt = (
            "You are a Child Safety Expert. Analyze the text for violence, sexual content, or bullying. "
            "Rules: If safe, reply exactly with 'SAFE'. "
            "If unsafe, reply 'UNSAFE | [Category] | [Short Reason]'. "
            "CRITICAL: All output must be in English only. "
            "Be concise. Do not explain safe content."
        )
        print(f"Validating prompt {prompt} with Qwen...")

        qwen_messages = [
            {"role": "system", "content": validation_system_prompt},
            {"role": "user", "content": f"Input: {prompt}"},
        ]
        prompt_text = qwen_tokenizer.apply_chat_template(
            qwen_messages, tokenize=False, add_generation_prompt=True
        )
        prompt_input = qwen_tokenizer([prompt_text], return_tensors="pt").to(
            qwen_device
        )

        with torch.no_grad():
            generated_ids = qwen_model.generate(
                **prompt_input,
                max_new_tokens=50,
                do_sample=False,
                pad_token_id=qwen_tokenizer.pad_token_id,
                eos_token_id=qwen_tokenizer.eos_token_id,
            )

        prompt_validation = qwen_tokenizer.batch_decode(
            generated_ids[:, prompt_input.input_ids.shape[-1] :],
            skip_special_tokens=True,
        )[0]
        is_safe = prompt_validation.upper().startswith("SAFE")
        print(f"Validation result: {prompt_validation}")
        print(f"Validation safety: {is_safe}")
        if not prompt_validation.upper().startswith("SAFE"):
            jobs[job_id]["overallStatus"] = "failed"
            jobs[job_id]["error"] = f"Safety Warning: {prompt_validation}"
            return

        # ---- END OF VALIDATION ----

        # ---- Story generation ----
        user_content = f"Write a story based on this request: {prompt}"
        messages = [
            {
                "role": "system",
                "content": CHILD_STORY_SYSTEM_PROMPT.format(target_age=age),
            },
            {"role": "user", "content": user_content},
        ]
        story_text = qwen_tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        story_input = qwen_tokenizer([story_text], return_tensors="pt").to(qwen_device)
        with torch.no_grad():
            generated_ids = qwen_model.generate(
                **story_input,
                max_new_tokens=1536,
                do_sample=True,
                temperature=0.7,
                top_p=0.9,
                use_cache=True,
                pad_token_id=qwen_tokenizer.eos_token_id,
            )

        story_generated = qwen_tokenizer.batch_decode(
            generated_ids[:, story_input.input_ids.shape[1] :],
            skip_special_tokens=True,
        )[0]
        print(f"Generated story: {story_generated}...")
        print(f"Full story length: {len(story_generated)} characters")
        # ---- END OF STORY GENERATION ----

        # ---- Validate the generated story ----
        validation_system_prompt = (
            "You are a Child Safety Expert. Analyze the text for violence, sexual content, or bullying. "
            "Rules: If safe, reply exactly with 'SAFE'. "
            "If unsafe, reply 'UNSAFE | [Category] | [Short Reason]'. "
            "CRITICAL: All output must be in English only. "
            "Be concise. Do not explain safe content."
        )
        print(f"Validating prompt {prompt} with Qwen...")

        qwen_messages = [
            {"role": "system", "content": validation_system_prompt},
            {"role": "user", "content": f"Input: {story_generated}"},
        ]
        story_validation_text = qwen_tokenizer.apply_chat_template(
            qwen_messages, tokenize=False, add_generation_prompt=True
        )
        story_validation_input = qwen_tokenizer(
            [story_validation_text], return_tensors="pt"
        ).to(qwen_device)

        with torch.no_grad():
            generated_ids = qwen_model.generate(
                **story_validation_input,
                max_new_tokens=50,
                do_sample=False,
                pad_token_id=qwen_tokenizer.pad_token_id,
                eos_token_id=qwen_tokenizer.eos_token_id,
            )

        safety_check = qwen_tokenizer.batch_decode(
            generated_ids[:, story_validation_input.input_ids.shape[-1] :],
            skip_special_tokens=True,
        )[0]
        is_safe = safety_check.upper().startswith("SAFE")
        print(f"Validation result: {safety_check}")
        print(f"Validation safety: {is_safe}")

        if not is_safe:
            jobs[job_id]["overallStatus"] = "failed"
            # Give a slightly different error so you know it was the story, not the prompt
            jobs[job_id]["error"] = f"Generated Content Safety Warning: {safety_check}"
            return  # CRITICAL: Stop the pipeline

        # ---- END OF VALIDATION ----

        # ---- Storyboard Generation with dividing the pages and image prompts ----
        system_prompt = (
            "You are a professional Children's Book Director and Storyboard Artist.\n"
            "Your task is to convert a story into a COMPLETE, production-ready storyboard.\n\n"
            "====================\n"
            " CRITICAL RULES (STRICTLY ENFORCED)\n"
            "====================\n"
            "1. FULL TEXT COVERAGE (MANDATORY)\n"
            "- You MUST include the ENTIRE story.\n"
            "- EVERY word from the source story MUST appear in the output.\n"
            "- NO text may be removed, skipped, shortened, or rewritten.\n"
            "- If any word is missing → the output is INVALID.\n"
            "2. VERBATIM TEXT ONLY\n"
            "- Copy text EXACTLY as written.\n"
            "- DO NOT paraphrase.\n"
            "- DO NOT simplify.\n"
            "- DO NOT merge or invent sentences.\n"
            "3. SEQUENTIAL ORDER\n"
            "- Pages MUST follow the exact order of the story.\n"
            "- Text must be split into consecutive chunks.\n"
            "- DO NOT rearrange events.\n"
            "4. PAGE SPLITTING RULES\n"
            "- Split the story into natural chunks using sentence boundaries.\n"
            "- Each page should contain appropriate sentence for the target age.\n"
            "- DO NOT cut sentences in half.\n"
            "- Use MORE pages if needed to preserve full text.\n"
            "- FORBIDDEN: Do NOT create a page whose text is ONLY 'The end', 'End', 'Fin', or any closing phrase.\n"
            "- If the story ends with 'The end' → DISCARD it entirely. Do NOT include it in any page.\n"
            "- Typical range: 6–14 pages depending on story length and target age.\n"
            "5. NO DATA LOSS GUARANTEE\n"
            "- After splitting, mentally reconstruct the full story.\n"
            "- Ensure it matches the original EXACTLY.\n"
            "6. CHARACTER & OBJECT CONSISTENCY\n"
            "- Identify:\n"
            "  • the main child (always described as: 'a young child')\n"
            "  • ONE key companion (object/animal)\n"
            "- Create ONE short visual description for the companion.\n"
            "- Use this EXACT SAME phrase in EVERY image prompt.\n"
            "7. IMAGE PROMPT RULES (STRICT)\n"
            "- Max 18 words\n"
            "- Each page MUST have a COMPLETELY DIFFERENT scene and action\n"
            "- Describe WHAT IS HAPPENING in THIS specific page only\n"
            "- MUST start with: 'a young child'\n"
            "- MUST include the companion object\n"
            "- MUST NOT be the same as any other page's prompt\n"
            "- MUST NOT just list the child and companion — describe an ACTION\n"
            "- MUST end with: 'children's book illustration, soft watercolor, warm colors'\n"
            "8. VISUAL FOCUS\n"
            "- Focus ONLY on:\n"
            "  • the child\n"
            "  • the companion\n"
            "- Avoid background characters unless essential.\n"
            "9. TITLE\n"
            "- Generate a short, child-friendly aligned with the target age title based on the story.\n"
            "10. OUTPUT FORMAT (STRICT JSON)\n"
            "- ALL content MUST be inside the JSON\n"
            "- DO NOT write anything before or after the JSON\n"
            "- If text remains → include it in additional pages\n"
            "- The JSON must contain the FULL story\n"
            "- Output ONLY valid JSON\n"
            "- No explanations\n"
            "- No markdown\n"
            "- No extra text\n"
            "PAGE TEXT RULE:\n"
            "- Each page should contain a natural reading chunk based on the target age\n"
            "- Based on the target age\n"
            "- If a sentence is short → combine with next sentence\n"
            "- If a sentence is long → keep it alone\n"
            "- Prioritize rhythm and readability over sentence count\n"
        )

        user_content = f"""
        SOURCE STORY:
        {story_generated}

        TARGET AGE: {age}
        CHILD NAME: {name}

        ====================
        VALIDATION CHECK (MANDATORY BEFORE OUTPUT)
        ====================

        You MUST verify:

        1. FULL COVERAGE
        - Every sentence from the story is included
        - No missing parts

        2. EXACT MATCH
        - No rewritten or summarized text
        - Text is copied exactly

        3. ORDER
        - Pages follow original story order

        4. COMPLETENESS TEST
        - If all pages are joined together → they must recreate the EXACT original story

        If ANY rule fails → FIX before output.

        5. JSON COMPLETENESS
        - The JSON must contain the ENTIRE story
        - No story text should appear outside the JSON

        6. IMAGE PROMPT UNIQUENESS CHECK
        - Read ALL image prompts you wrote
        - If ANY two prompts are identical or nearly identical → REWRITE them
        - Every prompt MUST describe a DIFFERENT physical action and location

        7. THE END CHECK
        - Scan all pages for text that is ONLY 'The end', 'End.', 'The End.' or similar
        - If found → DELETE that page entirely
        - Do NOT give 'The end' an image prompt


        Make sure evey word in the story is included in the pages, and that the pages are in the correct order. Make sure the image prompts are unique and follow the rules.
        ====================
        OUTPUT FORMAT (STRICT JSON ONLY)
        ====================

        {{
          "book_title": "string",
          "total_pages": number,
          "pages": [
            {{
              "page_number": 1,
              "text": "EXACT verbatim text from story, exact text from the story chunk for this page, no more no less",
              "image_prompt": "a young child hugging a small red toy car in a sunny bedroom, children's book illustration, soft watercolor, warm colors"
            }},
          ]
        }}
        """

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ]

        text = qwen_tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        inputs = qwen_tokenizer([text], return_tensors="pt").to(qwen_device)

        with torch.no_grad():
            generated_ids = qwen_model.generate(
                **inputs,
                max_new_tokens=2048,
                do_sample=True,
                temperature=0.2,
                top_p=0.9,
                pad_token_id=qwen_tokenizer.pad_token_id,
            )

        response = qwen_tokenizer.batch_decode(
            generated_ids[:, inputs.input_ids.shape[-1] :], skip_special_tokens=True
        )[0]

        print(f"Raw storyboard response: {response}...")

        clean_json_str = re.sub(
            r"^```json\s*|```$", "", response, flags=re.MULTILINE
        ).strip()
        print(f"Clean Json Str: {clean_json_str}")
        storyboard = json.loads(clean_json_str)
        book_title = storyboard.get("book_title", "Untitled_Story")
        safe_title = sanitize_filename(book_title)
        folder_name = f"{safe_title}_{job_id[:8]}"

        job_dir = os.path.join(f"data/outputs/{job_id}", folder_name)
        os.makedirs(job_dir, exist_ok=True)
        storyboard_json_path = os.path.join(job_dir, "storyboard.json")

        with open(storyboard_json_path, "w") as f:
            json.dump(storyboard, f, indent=2)

        print(f"Generated storyboard JSON: {clean_json_str}...")
        print(
            f"The story {story_generated} was divided into {clean_json_str.count('page_number')} pages."
        )

        jobs[job_id]["steps"]["story"] = "completed"
        jobs[job_id]["steps"]["illustrations"] = "processing"

        # DELETE QWEN MODEL FROM GPU TO FREE UP VRAM FOR SDXL
        del qwen_model
        del qwen_tokenizer
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.synchronize()

        # --- STAGE 2: IMAGE GENERATION (SDXL + FaceID) ---
        storyboard = json.loads(clean_json_str)
        pages_content = storyboard.get("pages", [])
        book_title = storyboard.get("book_title", "Untitled_Story")
        safe_title = sanitize_filename(book_title)

        # Create a folder name with both Title and Job ID
        # Format: Noahs_Adventure_a1b2c3d4
        folder_name = f"{safe_title}_{job_id[:8]}"
        job_dir = os.path.join(f"data/outputs/{job_id}", folder_name)
        os.makedirs(job_dir, exist_ok=True)

        print(f"[1/4] Extracting face embeddings from photo {photo_path} ...")
        face_analyzer = FaceAnalysis(
            name="buffalo_l",
            providers=["CUDAExecutionProvider", "CPUExecutionProvider"],
        )
        face_analyzer.prepare(ctx_id=0, det_size=(640, 640))

        img = cv2.imread(photo_path)
        faces = face_analyzer.get(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        if not faces:
            raise ValueError(f"No face detected in: {photo_path}")
        faceid_embeds = torch.from_numpy(faces[0].normed_embedding).unsqueeze(0)
        print(f"      Face found in {photo_path}")

        print("[2/4] Loading SDXL pipeline ...")

        noise_scheduler = DDIMScheduler(
            num_train_timesteps=1000,
            beta_start=0.00085,
            beta_end=0.012,
            beta_schedule="scaled_linear",
            clip_sample=False,
            set_alpha_to_one=False,
            steps_offset=1,
        )

        pipe = StableDiffusionXLPipeline.from_pretrained(
            "stabilityai/stable-diffusion-xl-base-1.0",
            torch_dtype=torch.float16,
            scheduler=noise_scheduler,
            add_watermarker=False,
            local_files_only=True,
            variant="fp16",
        )

        print("      Attaching IP-Adapter-FaceID ...")
        ip_model = IPAdapterFaceIDXL(
            sd_pipe=pipe,
            ip_ckpt=IP_CKPT_PATH,
            device="cuda",
            torch_dtype=torch.float16,
        )

        generated_pages = []

        for i, page in enumerate(pages_content):
            print(f"Generating Page {page['page_number']}...")
            output = ip_model.generate(
                prompt=page["image_prompt"],
                negative_prompt=NEGATIVE_PROMPT,
                faceid_embeds=faceid_embeds,
                scale=FACE_SCALE,
                width=IMAGE_SIZE[0],
                height=IMAGE_SIZE[1],
                num_inference_steps=NUM_STEPS,
                guidance_scale=GUIDANCE_SCALE,
                num_samples=1,
            )

            image = output[0]
            img_filename = f"scene_{i}.png"

            # Define the full local path for saving
            full_img_path = os.path.join(job_dir, img_filename)
            image.save(full_img_path)
            generated_pages.append(
                {
                    "text": page["text"],
                    "image": get_url(job_id, folder_name, img_filename),
                }
            )
            print(
                f"  ✓ Generated image for Page {page['page_number']} saved to {full_img_path}\n"
            )

        jobs[job_id]["steps"]["illustrations"] = "completed"
        jobs[job_id]["steps"]["narration"] = "processing"

        # --- STAGE 3: AUDIO (TTS) ---
        print("[3/4] Loading Qwen3-TTS for narration...")
        del pipe
        if "ip_model" in locals():
            del ip_model
        gc.collect()
        torch.cuda.empty_cache()

        tts_model = Qwen3TTSModel.from_pretrained(
            "Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice",
            device_map="cuda:0",
            dtype=torch.float32,
        )

        all_wavs = []
        final_pages_data = []
        sampling_rate = None

        # Generate audio per page
        for i, page in enumerate(generated_pages):
            print(f"Narrating Page {i+1}...")

            # Using natural language instructions to guide the TTS voice style
            instruction = "Warm, gentle storytelling voice. Slow and soothing."

            wavs, sr = tts_model.generate_custom_voice(
                text=page["text"],
                language="English",
                speaker="Ryan",
                instruct=instruction,
                attn_implementation="sdpa",
            )

            sampling_rate = sr
            audio_filename = f"audio_{i}.wav"
            full_audio_path = os.path.join(job_dir, audio_filename)
            sf.write(full_audio_path, wavs[0], sr)

            # Update the page object with its specific audio
            page["audio"] = get_url(job_id, folder_name, audio_filename)
            final_pages_data.append(page)

            # Keep for merging
            all_wavs.append(wavs[0])
            # Add 0.8 seconds of silence between pages for the full story version
            all_wavs.append(np.zeros(int(sr * 0.8)))

        # 4. Create the "Full Story" merged audio
        full_wav = np.concatenate(all_wavs)
        full_audio_filename = "full_narration.wav"
        full_narration_path = os.path.join(job_dir, full_audio_filename)
        sf.write(full_narration_path, full_wav, sampling_rate)

        # 5. Cleanup TTS
        del tts_model
        gc.collect()
        torch.cuda.empty_cache()

        # --- FINAL RESULTS ---
        jobs[job_id]["steps"]["narration"] = "completed"
        jobs[job_id]["overallStatus"] = "completed"
        jobs[job_id]["finalResult"] = {
            "story": story_generated,
            "pages": final_pages_data,
            "full_audio_url": get_url(job_id, folder_name, full_audio_filename),
        }

    except Exception as e:
        print(f"Error in pipeline: {e}")
        jobs[job_id]["overallStatus"] = "failed"

    finally:
        # Remove the child photo after processing
        if os.path.exists(photo_path):
            try:
                os.remove(photo_path)
                # Also remove the specific job folder in uploads
                upload_folder = os.path.dirname(photo_path)
                if os.path.exists(upload_folder):
                    os.rmdir(upload_folder)
                print(
                    f"Successfully cleaned up source photo and directory: {photo_path}"
                )

            except Exception as cleanup_error:
                print(f"Cleanup failed: {cleanup_error}")


@app.post("/api/generate")
async def start_generation(
    background_tasks: BackgroundTasks,
    childName: str = Form(...),
    targetAge: str = Form(...),
    storyPrompt: str = Form(...),
    childPhoto: UploadFile = File(...),
):
    job_id = str(uuid.uuid4())

    # Save the uploaded photo temporarily for the FaceID model
    photo_dir = f"data/uploads/{job_id}"
    photo_path = os.path.join(photo_dir, childPhoto.filename)
    os.makedirs(photo_dir, exist_ok=True)
    with open(photo_path, "wb") as buffer:
        buffer.write(await childPhoto.read())

    jobs[job_id] = {
        "overallStatus": "processing",
        "steps": {
            "story": "processing",
            "illustrations": "pending",
            "narration": "pending",
        },
        "finalResult": None,
    }

    background_tasks.add_task(
        run_ai_pipeline, job_id, childName, targetAge, storyPrompt, photo_path
    )

    return {"jobId": job_id}


@app.get("/api/status/{job_id}")
async def get_status(job_id: str):
    return jobs.get(job_id, {"error": "Not found"})


@app.post("/api/pdf")
async def generate_pdf(req: PdfRequest):
    """
    Generates a publication-quality landscape storybook PDF and returns it
    as a binary stream the browser can download directly.
    """
    title = req.book_title or f"{req.child_name}'s Magical Story"

    pages_data = [{"text": p.text, "image": p.image} for p in req.pages]

    # Write to a named temp file so reportlab can flush properly
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp_path = tmp.name

    pdf_gen.generate(
        child_name=req.child_name,
        book_title=title,
        pages=pages_data,
        output_path=tmp_path,
    )

    safe_name = req.child_name.replace(" ", "_")
    return FileResponse(
        tmp_path,
        media_type="application/pdf",
        filename=f"{safe_name}_magical_story.pdf",
        headers={"Access-Control-Allow-Origin": "http://localhost:3000"},
    )


if __name__ == "__main__":

    uvicorn.run(app, host="0.0.0.0", port=8000)
