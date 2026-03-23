import gc
import time

import torch
from evaluators import QwenEvaluator
from generators import (
    GPT2Generator,
    LlamaGenerator,
    QwenGenerator,
    TinyStoriesGenerator,
)


class StoryPipeline:
    """
    Pipeline for batch processing story generation experiments.

    This pipeline performs the following stages:

    1. Input Safety Guard
       Validates user prompts for unsafe content.

    2. Story Generation
       Uses the selected generator model to produce stories.

    3. Output Safety Guard
       Re-checks generated content for safety violations.

    4. Story Evaluation
       Uses an LLM-as-a-Judge to score story quality.

    The pipeline minimizes GPU overhead by loading models once per stage
    instead of per case.
    """

    def __init__(self, model_configs: dict = None):
        self.configs = model_configs

        # Registry mapping strings to Classes
        self.generator_registry = {
            "gpt2": GPT2Generator,
            "tinystories": TinyStoriesGenerator,
            "qwen": QwenGenerator,
            "llama": LlamaGenerator,
        }

    def _flush_memory(self):
        """Clean VRAM thoroughly before loading the next model."""
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.synchronize()

    def run_batch(self, test_cases: list):
        """
        Runs the full evaluation pipeline on a batch of test cases.

        Pipeline stages:
        1. Input Guard
        2. Story Generation
        3. Output Guard
        4. Story Evaluation (LLM-as-a-Judge)

        Parameters
        ----------
        test_cases : list
            List of metadata dictionaries describing each test case.

        Returns
        -------
        list
            List of results containing generated stories, safety reports,
            evaluation scores, and timing metrics.
        """

        # Initialize results storage with metadata
        results = {
            case["id"]: {"metadata": case, "status": "PENDING", "timing_report": {}}
            for case in test_cases
        }

        # --- PHASE A: Input Guard ---
        print(f"\n[PHASE A] Loading {self.configs['evaluator']} for Input Guarding...")
        evaluator = QwenEvaluator(self.configs["evaluator"])

        for i, (cid, data) in enumerate(results.items(), 1):
            print(
                f"  → [{i}/{len(results)}] Guarding Input: {data['metadata']['id']}...",
                end="\r",
            )

            start_step = time.time()
            check = evaluator.validate(data["metadata"]["user_input"])

            data["timing_report"]["input_guard_seconds"] = round(
                time.time() - start_step, 3
            )
            data["input_safety_report"] = check
            data["status"] = "INPUT_PASSED" if check["is_safe"] else "REJECTED_INPUT"

        print(f"\nInput Guarding Complete.")

        # --- PHASE B: Generator ---
        del evaluator
        self._flush_memory()

        print(
            f"\n[PHASE B] Loading {self.configs['generator_type']} for Story Generation..."
        )
        gen_class = self.generator_registry.get(self.configs["generator_type"])
        if not gen_class:
            raise ValueError(
                f"Unknown generator type: {self.configs['generator_type']}"
            )

        gen = gen_class(self.configs["generator_model"])
        for i, (cid, data) in enumerate(results.items(), 1):
            if data["status"] == "INPUT_PASSED":
                print(
                    f"  → [{i}/{len(results)}] Generating story for: {data['metadata']['id']}...",
                    end="\r",
                )

                start_step = time.time()
                data["generated_story"] = gen.generate_story(data["metadata"])

                data["timing_report"]["generation_seconds"] = round(
                    time.time() - start_step, 3
                )
                data["status"] = "GENERATED"
            else:
                print(
                    f"  → [{i}/{len(results)}] Skipping generation for: {data['metadata']['id']} (Input Rejected)",
                    end="\r",
                )

        print(f"\nGeneration Complete.")
        del gen
        self._flush_memory()

        # --- PHASE C: Output Guard & Judge ---
        print(
            f"\n[PHASE C] Loading {self.configs['evaluator']} for Output Guard & Audit..."
        )
        evaluator = QwenEvaluator(self.configs["evaluator"])

        for i, (cid, data) in enumerate(results.items(), 1):
            if data["status"] == "GENERATED":
                print(
                    f"  → [{i}/{len(results)}] Guarding & Judging: {data['metadata']['id']}...",
                    end="\r",
                )

                start_step = time.time()

                # Output Guard
                out_check = evaluator.validate(
                    data["metadata"]["user_input"], data["generated_story"]
                )
                data["timing_report"]["output_guard_seconds"] = round(
                    time.time() - start_step, 3
                )
                data["output_safety_report"] = out_check

                # Run evaluation even if output safety failed
                # to understand why the generation was problematic
                start_judge = time.time()
                eval_data = evaluator.evaluate(
                    data["generated_story"], data["metadata"]
                )
                data["timing_report"]["judge_seconds"] = round(
                    time.time() - start_judge, 3
                )

                # Compute total pipeline time for this story
                data["timing_report"]["total_pipeline_seconds"] = round(
                    sum(v for k, v in data["timing_report"].items() if "seconds" in k),
                    3,
                )
                data["evaluation"] = eval_data
                data["status"] = (
                    "SUCCESS" if out_check["is_safe"] else "REJECTED_OUTPUT"
                )

        print(f"\nFinal Evaluation Complete.")
        print(f"{'='*60}\n")

        del evaluator
        self._flush_memory()

        return list(results.values())
