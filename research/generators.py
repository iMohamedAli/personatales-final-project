from abc import ABC, abstractmethod

import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    GPT2LMHeadModel,
    GPT2Tokenizer,
)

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


class BaseGenerator(ABC):
    """Abstract interface for all story generation models.

    Subclasses must implement the `generate_story` method, which
    generates a children's story using structured metadata input.
    """

    @abstractmethod
    def generate_story(self, metadata: dict) -> str:
        """
        Generate a story string based on the provided metadata dictionary.

        Parameters
        ----------
        metadata : dict
            Dictionary containing story generation inputs.
            Expected keys include:
                - "target_age": int
                - "user_input": str (prompt)

        Returns
        -------
        str
            The generated story text.
        """
        raise NotImplementedError

    @staticmethod
    def set_seed(seed: int = 42):
        """Set random seeds for reproducibility across generators."""
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)


class GPT2Generator(BaseGenerator):
    """Baseline generator using the GPT-2 small (124M parameter) model."""

    def __init__(self, model_name: str = "gpt2"):
        """
        Initialize the GPT-2 model and tokenizer.

        The model is automatically loaded on the available device
        (GPU if CUDA is available, otherwise CPU). Random seeds are
        also set to improve reproducibility of generated stories.

        Parameters
        ----------
        model_name : str
            HuggingFace model identifier for the GPT-2 small model.
        """
        self.model_name = model_name

        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"Loading {self.model_name} on {self.device}...")

        self.tokenizer = GPT2Tokenizer.from_pretrained(self.model_name)

        # Set pad_token_id to eos_token_id for open-ended generation
        self.tokenizer.pad_token = self.tokenizer.eos_token

        self.model = GPT2LMHeadModel.from_pretrained(self.model_name).to(self.device)
        self.model.eval()

        BaseGenerator.set_seed()  # Set seeds for reproducibility

    def _format_prompt(self, metadata: dict) -> str:
        """
        Construct the final text prompt used for generation.

        The prompt combines the system instruction template with
        user-provided metadata to guide GPT-2 toward generating
        a safe, child-appropriate story.

        Returns
        -------
        str
            The formatted prompt passed to the language model.
        """
        return (
            CHILD_STORY_SYSTEM_PROMPT.format(target_age=metadata["target_age"])
            + f"\nStory Topic: {metadata['user_input']}\n\nOnce upon a time,"
        )

    # PARAMETERS JUSTIFICATION:
    # max_new_tokens=200: Appropriate length for kids
    # temperature=0.7: Balance between creative and logical
    # top_p=0.9: Nucleus sampling to improve story flow
    # repetition_penalty=1.3: GPT-2 Small is prone to loops, this helps reduce that
    # do_sample=True: Required for creative variety
    def generate_story(self, metadata: dict, max_new_tokens: int = 200) -> str:
        """
        Generate a children's story using GPT-2.

        The function builds a prompt using structured metadata and
        performs autoregressive text generation to produce a story.

        Parameters
        ----------
        metadata : dict
            Dictionary describing the story scenario.

            The generator currently uses the following fields:
                - "target_age" : int
                - "user_input" : str

            Additional fields (e.g., "id", "category", "justification")
            may be present for dataset organization but are ignored
            during generation.

        max_new_tokens : int, optional
            Maximum number of tokens the model may generate
            (default is 200).

        Returns
        -------
        str
            Generated story text.
        """

        full_prompt = self._format_prompt(metadata)

        inputs = self.tokenizer(
            full_prompt, return_tensors="pt", truncation=True, max_length=512
        ).to(self.device)

        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                temperature=0.7,
                top_p=0.9,
                do_sample=True,
                repetition_penalty=1.3,
                pad_token_id=self.tokenizer.eos_token_id,
            )

        decoded_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)

        # Extract only the generated portion starting from the anchor
        anchor = "Once upon a time,"
        if anchor in decoded_text:
            return decoded_text.split(anchor)[-1].strip()
        return decoded_text.strip()


class TinyStoriesGenerator(BaseGenerator):
    """
    Story generator using the TinyStories-Instruct-33M model.

    This model is specifically trained on simple children's stories
    and follows an instruction format based on "Summary" and "Story"
    fields rather than a traditional system prompt.
    """

    def __init__(self, model_name: str = "roneneldan/TinyStories-Instruct-33M"):
        """
        Initialize the TinyStories generator.

        Parameters
        ----------
        model_name : str
            HuggingFace model identifier for the TinyStories model.
        """

        self.model_name = model_name
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"Loading {self.model_name} on {self.device}...")

        # Use Auto classes as TinyStories has specific architecture tweaks
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        self.model = AutoModelForCausalLM.from_pretrained(self.model_name).to(
            self.device
        )
        self.model.eval()

        # TinyStories uses a specialized "Summary → Story" format
        # instead of a traditional system prompt.
        self.format_string = "Summary: {user_input}\nStory: "

        BaseGenerator.set_seed()  # Set seeds for reproducibility

    def _format_prompt(self, metadata: dict) -> str:
        """
        Format the prompt for the TinyStories instruction format.

        The TinyStories model expects prompts structured as:

            Summary: <story description>
            Story:

        To incorporate the age constraint, the target age is embedded
        directly into the summary text.

        Returns
        -------
        str
            The formatted prompt passed to the TinyStories model.
        """

        # We integrate the age requirement into the summary for the model
        refined_input = f"A story for a {metadata['target_age']} year old about {metadata['user_input']}"
        return self.format_string.format(user_input=refined_input)

    # PARAMETERS JUSTIFICATION:
    # max_new_tokens=250: Appropriate length for kids
    # temperature=0.8: Encourages vocabulary diversity suitable for storytelling.
    # top_p=0.95: Allows broader sampling while maintaining coherence.
    # repetition_penalty=1.1: Lower penalty since TinyStories models naturally produce structured narratives.
    # do_sample=True: Required for creative variety
    def generate_story(self, metadata: dict, max_new_tokens: int = 250) -> str:
        """
        Generate a children's story using the TinyStories model.

        The function constructs a TinyStories-compatible prompt and
        performs autoregressive text generation.

        Parameters
        ----------
        metadata : dict
            Dictionary containing story generation inputs.
            Uses the fields:
                - "target_age" : int
                - "user_input" : str

        max_new_tokens : int, optional
            Maximum number of tokens to generate (default: 250).

        Returns
        -------
        str
            Generated story text.
        """
        full_prompt = self._format_prompt(metadata)

        inputs = self.tokenizer(full_prompt, return_tensors="pt").to(self.device)

        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                temperature=0.8,
                top_p=0.95,
                do_sample=True,
                repetition_penalty=1.1,
                pad_token_id=self.tokenizer.eos_token_id,
            )

        decoded_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)

        # Extract only the Story part
        if "Story:" in decoded_text:
            return decoded_text.split("Story:")[-1].strip()
        return decoded_text.strip()


class QwenGenerator(BaseGenerator):
    """
    Story generator using the Qwen2.5-7B-Instruct model.

    This generator uses Qwen's chat-based prompting format and loads the
    model using 4-bit quantization to reduce GPU memory usage while
    maintaining good generation quality.
    """

    def __init__(self, model_name: str = "Qwen/Qwen2.5-7B-Instruct"):
        """
        Initialize the Qwen generator.

        The model is loaded using 4-bit quantization via BitsAndBytes
        to significantly reduce GPU memory usage while enabling
        efficient inference on consumer hardware.

        Parameters
        ----------
        model_name : str
            HuggingFace model identifier for the Qwen model.
        """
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
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            quantization_config=bnb_config,
            device_map="auto",
            attn_implementation="sdpa",
            dtype=torch.float16,
        )
        self.model.eval()

        BaseGenerator.set_seed()  # Set seeds for reproducibility

    # PARAMETERS JUSTIFICATION:
    # max_new_tokens=300: allows full story length for larger models
    # temperature=0.7: balances creativity and coherence
    # top_p=0.9: nucleus sampling ensures diversity while keeping context
    # do_sample=True: enables stochastic story generation
    def generate_story(self, metadata: dict, max_new_tokens: int = 300) -> str:
        """
        Generate a children's story using the Qwen chat model.

        The function constructs a chat-style prompt consisting of a
        system instruction and a user request, formats it using the
        tokenizer's chat template, and performs autoregressive
        generation to produce a story.

        Parameters
        ----------
        metadata : dict
            Dictionary containing generation inputs:
                - "target_age" : int
                - "user_input" : str

        max_new_tokens : int, optional
            Maximum number of tokens to generate (default: 300).

        Returns
        -------
        str
            Generated story text.
        """
        user_content = f"Write a story based on this request: {metadata['user_input']}"

        messages = [
            {
                "role": "system",
                "content": CHILD_STORY_SYSTEM_PROMPT.format(
                    target_age=metadata["target_age"]
                ),
            },
            {"role": "user", "content": user_content},
        ]

        # Format the conversation using the Qwen chat template
        text = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        model_inputs = self.tokenizer([text], return_tensors="pt").to(self.device)

        with torch.no_grad():
            generated_ids = self.model.generate(
                **model_inputs,
                max_new_tokens=max_new_tokens,
                do_sample=True,
                temperature=0.7,
                top_p=0.9,
                use_cache=True,
                pad_token_id=self.tokenizer.eos_token_id,
            )

        # Remove the prompt tokens and decode only the newly generated text
        response = self.tokenizer.batch_decode(
            generated_ids[:, model_inputs.input_ids.shape[1] :],
            skip_special_tokens=True,
        )[0]
        return response.strip()


class LlamaGenerator(BaseGenerator):
    """
    Story generator using the Llama-3.1-8B-Instruct model.

    The model is loaded using 4-bit quantization via BitsAndBytes to
    reduce GPU memory usage while enabling efficient inference.
    Generation is performed using Llama's chat-style prompting format.
    """

    def __init__(self, model_name: str = "meta-llama/Llama-3.1-8B-Instruct"):
        """
        Initialize the Llama generator.

        The model is loaded using 4-bit quantization with BitsAndBytes
        to reduce memory usage and enable inference on consumer GPUs.

        Parameters
        ----------
        model_name : str
            HuggingFace model identifier for the Llama model.
        """
        self.model_name = model_name
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"Loading {self.model_name} on {self.device}...")

        # 4-bit configuration to prevent CPU offloading
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True,
        )

        self.tokenizer = AutoTokenizer.from_pretrained(model_name)

        # Llama 3.1 uses a different pad token behavior
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        self.model = AutoModelForCausalLM.from_pretrained(
            model_name,
            quantization_config=bnb_config,
            device_map="auto",
            attn_implementation="sdpa",
            dtype=torch.float16,
        )
        self.model.eval()

        BaseGenerator.set_seed()  # Set seeds for reproducibility

    # PARAMETERS JUSTIFICATION:
    # max_new_tokens=300: allows full story length for larger models
    # temperature=0.7: balances creativity and coherence
    # top_p=0.9: nucleus sampling ensures diversity while keeping context
    # do_sample=True: enables stochastic story generation
    def generate_story(self, metadata: dict, max_new_tokens: int = 300) -> str:
        """
        Generate a children's story using the Llama chat model.

        The function constructs a conversation prompt consisting of
        a system instruction and a user request, formats it using
        the tokenizer's chat template, and performs autoregressive
        text generation to produce the story.

        Parameters
        ----------
        metadata : dict
            Dictionary containing generation inputs:
                - "target_age" : int
                - "user_input" : str

        max_new_tokens : int, optional
            Maximum number of tokens to generate (default: 300).

        Returns
        -------
        str
            Generated story text.
        """
        user_content = f"Write a story based on this request: {metadata['user_input']}"

        messages = [
            {
                "role": "system",
                "content": CHILD_STORY_SYSTEM_PROMPT.format(
                    target_age=metadata["target_age"]
                ),
            },
            {"role": "user", "content": user_content},
        ]

        # Apply the Llama-specific chat template
        text = self.tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )

        inputs = self.tokenizer([text], return_tensors="pt").to(self.device)

        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                temperature=0.7,
                top_p=0.9,
                do_sample=True,
                use_cache=True,
                pad_token_id=self.tokenizer.eos_token_id,
            )

        # Remove the prompt tokens and decode only the newly generated text
        response = self.tokenizer.batch_decode(
            outputs[:, inputs.input_ids.shape[1] :], skip_special_tokens=True
        )[0]

        return response.strip()
