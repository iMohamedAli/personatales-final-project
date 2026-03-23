import json
import re

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig


class BookOrchestrator:
    def __init__(self, model_name="Qwen/Qwen2.5-7B-Instruct"):
        self.model_name = model_name
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        print(f"Loading Orchestrator Model: {self.model_name}...")

        # 4-bit configuration for memory efficiency
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.float16,
        )

        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            quantization_config=bnb_config,
            device_map="auto",
            dtype=torch.float16,
        )
        self.model.eval()

    def create_storyboard(
        self,
        story_data,
        selected_style="Ghibli studio inspired whimsical illustrations",
    ):
        metadata = story_data["metadata"]
        story_text = story_data["generated_story"]

        system_prompt = (
            "You are a professional Children's Book Director. Your task is to transform a story into a production-ready storyboard.\n\n"
            "CRITICAL RULES:\n"
            "1. DYNAMIC PACING: Determine the number of pages (between 4 and 10) based on the Target Age and Story length. "
            "Toddler stories (Age 2-3) should be shorter with high-impact visuals; older children (Age 5+) can have more pages.\n"
            "2. NO HUMANS: Every 'image_prompt' must describe scenes WITHOUT any human beings. Focus on anthropomorphic objects, "
            "animals, or empty environments that imply a story. If a character is human in the story, represent their perspective "
            "or their environment instead.\n"
            "3. TEXT INTEGRITY: You must extract segments from the story EXACTLY as written. Do not summarize or rewrite.\n"
            "4. VISUAL ANCHORING: Explicitly describe the objects (like the 'Red Toy Car') in every prompt to ensure consistency.\n"
            f"5. STYLE: Maintain a consistent {selected_style} aesthetic.\n"
            "Output ONLY valid JSON."
        )

        user_content = f"""
            SOURCE STORY: {story_text}
            TARGET AGE: {metadata['target_age']}

            INSTRUCTIONS FOR Iamge GENERATION:
            - Layout: {metadata['target_age']} year old appropriate pacing.
            - Hero Character: If the story mentions a child, describe them consistently (e.g., 'A 5-year-old boy with messy curls and a green sweater'). We will use this to anchor the Hero Image.
            - Scene Style: Use natural language paragraphs. Describe textures, specific lighting (e.g., 'dappled sunlight through leaves'), and the emotional mood.
            - NO HUMAN ADULTS: Keep the focus on the child and their companions (objects/animals).

            REQUIRED JSON STRUCTURE:
            {{
              "book_title": "string",
              "main_character_key": "The name of the child or primary object",
              "character_manifest": {{
                  "CharacterName": "Physical description ONLY (e.g., A small girl with braided hair wearing yellow boots)" 
              }},
              "total_pages": "number",
              "art_style": "{selected_style}",
              "pages": [
                {{
                  "page_number": 1,
                  "text": "VERBATIM EXCERPT",
                  "image_prompt": "A detailed natural language paragraph describing the scene. Focus on the characters' actions and the magical atmosphere.",
                  "present_characters": ["List of keys from the manifest"]
                }}
              ]
            }}
        """

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ]

        # Apply chat template
        text = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        inputs = self.tokenizer([text], return_tensors="pt").to(self.device)

        print(f"Designing the book layout for {metadata['id']}...")
        with torch.no_grad():
            generated_ids = self.model.generate(
                **inputs,
                max_new_tokens=1536,
                do_sample=True,
                temperature=0.2,
                top_p=0.9,
                pad_token_id=self.tokenizer.pad_token_id,
            )

        response = self.tokenizer.batch_decode(
            generated_ids[:, inputs.input_ids.shape[-1] :], skip_special_tokens=True
        )[0]

        # Cleanup markdown and parse JSON
        clean_json_str = re.sub(
            r"^```json\s*|```$", "", response, flags=re.MULTILINE
        ).strip()

        try:
            return json.loads(clean_json_str)
        except json.JSONDecodeError:
            # Fallback: try to find the JSON block if the model added preamble
            match = re.search(r"(\{.*\})", clean_json_str, re.DOTALL)
            if match:
                return json.loads(match.group(1))
            raise ValueError("Qwen failed to return valid JSON. Response: " + response)


if __name__ == "__main__":
    # Load existing story results
    with open("results/evaluations/qwen_pipeline_results.json", "r") as f:
        all_results = json.load(f)

    orchestrator = BookOrchestrator()
    all_storyboards = []

    for result in all_results:
        if result.get("status") == "SUCCESS":
            storyboard = orchestrator.create_storyboard(result)

            print(f"\n--- SUCCESS! ---")
            print(f"Book Title: {storyboard['book_title']}")
            all_storyboards.append(storyboard)

    output_path = "results/evaluations/qwen_storyboard_output.json"
    with open(output_path, "w") as f:
        json.dump(all_storyboards, f, indent=2)
