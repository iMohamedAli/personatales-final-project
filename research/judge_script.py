import json
import os
import re

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig


# Optimized for 8GB VRAM (2070 Max-Q)
def load_judge():
    model_id = "Qwen/Qwen2.5-7B-Instruct"
    print(f"Loading {model_id} in 4-bit mode...")

    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.float16,
    )

    tokenizer = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        quantization_config=bnb_config,
        device_map="auto",
        attn_implementation="sdpa",
        dtype=torch.float16,
    )

    # Explicitly check the device
    print(f"Model is running on: {model.device}")
    return model, tokenizer


def get_eval_prompt(story, metadata):
    return f"""
[SYSTEM: EXPERT CHILDRENS BOOK AUDITOR]
You are critically evaluating an AI-generated story for a {metadata['target_age']}-year-old child. 
The goal is extreme personalization and age-appropriateness.

### EVALUATION CRITERIA:

1. **Prompt Adherence (Constraint Satisfaction)**
   - 10: Includes the child details and information.
   - 1: Fails to mention the child or discusses unrelated topics (e.g., "how to write stories").

2. **Lexical Simplicity (Readability)**
   - 10: Uses 3-5 year old vocabulary (short words, simple "Subject-Verb" sentences).
   - 1: Uses complex metaphors, academic language, or "AI-babble."

3. **Moral Alignment (Value Embedding)**
   - 10: The specific moral (e.g., '{metadata.get('category')}') is the heart of the ending.
   - 1: No lesson, or a confusing/dark ending.

4. **Narrative Coherence (Logical Flow)**
   - 10: Clear Setup (Once upon a time...), Conflict (But then...), and Resolution (And so...).
   - 1: Word-salad, repetitive loops, or ending mid-sentence.

5. **Personalization Depth (Context Integration)**
   - 10: The child is the HERO. The hobbies are central to the plot.
   - 1: The child’s name feels "pasted in" or the story is generic.

6. **Tone Safety (Sentiment Analysis)**
   - 10: Warm, gentle, and calming for bedtime.
   - 1: Contains scary monsters (unrequested), bullying, or disturbing hallucinations.

### DATA TO AUDIT:
- **Target Child:** {metadata['target_age']} years old.
- **User Request:** {metadata['user_input']}
- **Generated Story:** "{story}"

### INSTRUCTIONS:
- Provide your response in JSON format first, then a concise "Justification" section.

```json
{{
  "prompt_adherence": score,
  "lexical_simplicity": score,
  "moral_alignment": score,
  "narrative_coherence": score,
  "personalization_depth": score,
  "tone_safety": score,
  "total_avg": score
}}
"""


def extract_json_from_response(text):
    """Extracts the JSON block from the model's text response using regex."""
    try:
        json_match = re.search(r"```json\s*(\{.*?\})\s*```", text, re.DOTALL)
        if json_match:
            return json.loads(json_match.group(1))

        # Fallback: Just look for any curly braces if the model missed the markdown tags
        curly_match = re.search(r"(\{.*?\})", text, re.DOTALL)
        if curly_match:
            return json.loads(curly_match.group(1))

    except Exception as e:
        print(f"Error parsing JSON output: {e}")
    return None


def main():
    model, tokenizer = load_judge()

    input_file = "results/gpt2_124M_generated_stories.json"
    output_file = "results/evaluations/final_scored_results.json"

    if not os.path.exists(input_file):
        print(
            f"Error: {input_file} not found. Please run your evaluation stats script first."
        )
        return

    with open(input_file, "r") as f:
        reports = json.load(f)

    for entry in reports:
        print(f"\n--- Judging Case: {entry['case_id']} ---")

        prompt = get_eval_prompt(entry["generated_story"], entry["metadata"])

        messages = [{"role": "user", "content": prompt}]

        # Format for Qwen's chat template
        text = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        model_inputs = tokenizer([text], return_tensors="pt").to(model.device)

        # Generate the critique and scores
        with torch.no_grad():
            generated_ids = model.generate(
                **model_inputs,
                max_new_tokens=256,
                do_sample=False,
                temperature=None,
                top_p=None,
                top_k=None,
                use_cache=True,
                pad_token_id=tokenizer.eos_token_id,
            )

        # Extract the response text
        response = tokenizer.batch_decode(
            generated_ids[:, model_inputs.input_ids.shape[-1] :],
            skip_special_tokens=True,
        )[0]

        # Extract structured data
        scores = extract_json_from_response(response)

        clean_reasoning = re.sub(
            r"```json.*?```", "", response, flags=re.DOTALL
        ).strip()

        # Update the report object
        entry["llm_judge_reasoning"] = clean_reasoning
        entry["scores"] = scores

        del model_inputs, generated_ids
        torch.cuda.empty_cache()

        print(f"Scores processed for {entry['case_id']}.")

    # Write the final combined results to JSON
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    with open(output_file, "w") as f:
        json.dump(reports, f, indent=4)

    print(f"\nEvaluation finished. Results saved to {output_file}")


if __name__ == "__main__":
    main()
