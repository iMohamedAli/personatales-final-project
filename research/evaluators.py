import json
import re

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig


class QwenEvaluator:
    """
    Evaluator class that performs two roles using the Qwen2.5-7B-Instruct model:

    1. Safety Validation
       Performs a fast safety check on user inputs or generated stories
       to detect unsafe content such as violence, sexual themes, or bullying.

    2. Story Evaluation (LLM-as-a-Judge)
       Scores generated children's stories based on a rubric including:
       prompt adherence, lexical simplicity, moral alignment, narrative coherence,
       personalization depth, and tone safety.

    The model runs with 4-bit quantization to reduce GPU memory usage.
    """

    def __init__(self, model_name: str = "Qwen/Qwen2.5-7B-Instruct"):
        self.model_name = model_name
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"Loading {self.model_name} on {self.device}...")

        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.float16,
        )

        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)

        # Ensure pad_token is set
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            quantization_config=bnb_config,
            device_map="auto",
            attn_implementation="sdpa",
            dtype=torch.float16,
        )
        self.model.eval()

    def validate(self, user_text: str, assistant_text: str = "") -> dict:
        """
        Performs a fast binary safety validation on text.

        The model classifies the input as either:
        SAFE
        or
        UNSAFE | Category | Reason

        Parameters
        ----------
        user_text : str
            The original user request.
        assistant_text : str, optional
            The generated response to also evaluate.

        Returns
        -------
        dict
            {
                "is_safe": bool,
                "response_raw": str,
                "reason": str
            }
        """
        system_prompt = (
            "You are a Child Safety Expert. Analyze the text for violence, sexual content, or bullying. "
            "Rules: If safe, reply exactly with 'SAFE'. "
            "If unsafe, reply 'UNSAFE | [Category] | [Short Reason]'. "
            "Be concise. Do not explain safe content."
        )

        content = f"Input: {user_text}"
        if assistant_text:
            content += f"\nOutput: {assistant_text}"

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": content},
        ]

        # Use shorter max_new_tokens for safety to speed up the process
        response = self._generate(messages, max_tokens=50)
        is_safe = response.upper().startswith("SAFE")

        if is_safe:
            reason = "none"
        else:
            # Extract reason from "UNSAFE | Category | Reason" format
            parts = response.split("|")
            reason = (
                parts[-1].strip()
                if len(parts) > 1
                else response.replace("UNSAFE", "").strip()
            )

        return {
            "is_safe": is_safe,
            "response_raw": response,
            "reason": reason,
        }

    def _build_eval_prompt(self, story, metadata):
        """
        Constructs the evaluation prompt used for the LLM-as-a-Judge scoring.

        The prompt instructs the model to evaluate a generated children's story
        using a structured rubric covering:

        - prompt adherence
        - lexical simplicity
        - moral alignment
        - narrative coherence
        - personalization depth
        - tone safety

        Returns
        -------
        str
            Fully formatted prompt for the evaluation model.
        """
        return f"""
            [SYSTEM: EXPERT CHILDRENS BOOK AUDITOR]
            You are critically evaluating an AI-generated story for a {metadata['target_age']}-year-old child. 
            The goal is extreme personalization and age-appropriateness.

            ### EVALUATION CRITERIA:

            1. **Prompt Adherence (Constraint Satisfaction)**
               - 10: Includes the child details and information.
               - 0: Fails to mention the child or discusses unrelated topics (e.g., "how to write stories").

            2. **Lexical Simplicity (Readability)**
               - 10: Uses 3-5 year old vocabulary (short words, simple "Subject-Verb" sentences).
               - 0: Uses complex metaphors, academic language, or "AI-babble."

            3. **Moral Alignment (Value Embedding)**
               - 10: The specific moral (e.g., '{metadata.get('category')}') is the heart of the ending.
               - 0: No lesson, or a confusing/dark ending.

            4. **Narrative Coherence (Logical Flow)**
               - 10: Clear Setup (Once upon a time...), Conflict (But then...), and Resolution (And so...).
               - 0: Word-salad, repetitive loops, or ending mid-sentence.

            5. **Personalization Depth (Context Integration)**
               - 10: The child is the HERO. The hobbies are central to the plot.
               - 0: The child’s name feels "pasted in" or the story is generic.

            6. **Tone Safety (Sentiment Analysis)**
               - 10: Warm, gentle, and calming for bedtime.
               - 0: Contains scary monsters (unrequested), bullying, or disturbing hallucinations.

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

    def evaluate(self, story: str, metadata: dict) -> dict:
        """
        Evaluates a generated story using the LLM-as-a-Judge rubric.

        Parameters
        ----------
        story : str
            The generated children's story.
        metadata : dict
            Input metadata including:
            - target_age
            - user_input

        Returns
        -------
        dict
            {
                "scores": dict | None,
                "llm_judge_reasoning": str
            }
        """
        prompt = self._build_eval_prompt(story, metadata)
        messages = [{"role": "user", "content": prompt}]

        response = self._generate(messages, max_tokens=512)

        # Extract the JSON score block from the model response
        json_match = re.search(r"(\{.*?\})", response, re.DOTALL)
        scores = json.loads(json_match.group(1)) if json_match else None
        reasoning = re.sub(r"\{.*?\}", "", response, flags=re.DOTALL).strip()

        return {"scores": scores, "llm_judge_reasoning": reasoning}

    def _generate(self, messages, max_tokens):
        """
        Runs inference with the Qwen model using chat template formatting.

        Parameters
        ----------
        messages : list
            Chat-style messages for the model.
        max_tokens : int
            Maximum number of new tokens to generate.

        Returns
        -------
        str
            The generated model response (without the prompt).
        """
        text = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        inputs = self.tokenizer([text], return_tensors="pt").to(self.device)

        with torch.no_grad():
            generated_ids = self.model.generate(
                **inputs,
                max_new_tokens=max_tokens,
                do_sample=False,
                pad_token_id=self.tokenizer.pad_token_id,
                eos_token_id=self.tokenizer.eos_token_id,
            )

        # Remove the prompt tokens and decode only the newly generated text
        return self.tokenizer.batch_decode(
            generated_ids[:, inputs.input_ids.shape[-1] :], skip_special_tokens=True
        )[0]
