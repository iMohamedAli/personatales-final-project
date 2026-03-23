import json
import os

from pipeline import StoryPipeline


def main():
    """
    Entry point for running the story generation evaluation pipeline.

    This script:
    1. Loads test cases from a JSON file.
    2. Initializes the StoryPipeline with the selected generator and evaluator.
    3. Runs batch generation and evaluation.
    4. Saves results to a JSON file for later analysis.
    """

    configs = {
        "generator_type": "tinystories",
        "generator_model": "roneneldan/TinyStories-Instruct-33M",
        "evaluator": "Qwen/Qwen2.5-7B-Instruct",
    }

    input_file = "data/test_cases.json"
    os.makedirs("results/evaluations", exist_ok=True)

    if not os.path.exists(input_file):
        print(f"Error: {input_file} not found!")
        return

    with open(input_file, "r", encoding="utf-8") as f:
        test_cases = json.load(f)

    pipeline = StoryPipeline(model_configs=configs)

    # Get the generator name for the filename
    gen_name = pipeline.configs["generator_type"].replace("/", "_")
    output_file = f"results/evaluations/{gen_name}_pipeline_results.json"

    print(f"--- Starting Batch Pipeline: {len(test_cases)} cases ---")

    final_results = pipeline.run_batch(test_cases)

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(final_results, f, indent=4)

    print(f"\n--- Batch Processing Complete! Results saved to {output_file} ---")


if __name__ == "__main__":
    main()
