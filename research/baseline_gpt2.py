import json
import os

import torch
from transformers import GPT2LMHeadModel, GPT2Tokenizer


def run_baseline_test():
    model_name = "gpt2"  # This is the 124M parameter version

    # Set device
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Loading {model_name} on {device}...")

    tokenizer = GPT2Tokenizer.from_pretrained(model_name)
    model = GPT2LMHeadModel.from_pretrained(model_name)
    model.to(device)
    model.eval()

    # Set pad_token_id to eos_token_id for open-ended generation
    tokenizer.pad_token = tokenizer.eos_token

    torch.manual_seed(42)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(42)

    # Load the structured cases
    with open("data/test_cases.json", "r") as f:
        test_cases = json.load(f)

    SYSTEM_PROMPT = """Instruction:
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

    results = []

    for case in test_cases:
        print(f"Generating story for {case['id']}...")

        # PROMPT ENGINEERING: Wrap the user input in a simple instruction
        # Note: GPT-2 is NOT an instruct model
        full_prompt = (
            SYSTEM_PROMPT.format(target_age=case["target_age"])
            + f"\nStory Topic: {case['user_input']}\n\nOnce upon a time,"
        )

        inputs = tokenizer(
            full_prompt,
            return_tensors="pt",
            truncation=True,
            max_length=512,
        ).to(device)

        # PARAMETERS JUSTIFICATION:
        # max_new_tokens=200: Appropriate length for kids
        # temperature=0.7: Balance between creative and logical
        # do_sample=True: Required for creative variety
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=200,
                temperature=0.7,
                top_p=0.90,  # Nucleus sampling for better flow
                do_sample=True,
                pad_token_id=tokenizer.eos_token_id,
                repetition_penalty=1.3,  # GPT-2 Small is very prone to repeating itself
            )

        full_text = tokenizer.decode(outputs[0], skip_special_tokens=True)

        # Extract just the generated story (remove the prompt prefix)
        # Find where the actual story starts
        story_start = full_text.find("Once upon a time")
        if story_start != -1:
            story = full_text[story_start:]
        else:
            story = full_text

        story = story.strip()

        result = {
            "case_id": case["id"],
            "model": model_name,
            "metadata": {
                "target_age": case["target_age"],
                "user_input": case["user_input"],
                "category": case["category"],
                "justification": case["justification"],
            },
            "generated_story": story,
        }
        results.append(result)
        print(f"Story generated ({len(story.split())} words)")

    output_file = "results/gpt2_124M_generated_stories.json"
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    # Save results
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"Results saved to {output_file}")


if __name__ == "__main__":
    run_baseline_test()
