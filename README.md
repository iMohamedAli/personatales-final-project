# PersonaTales: Personalized AI Children’s Storybook Generation

**PersonaTales** is an end-to-end multimodal AI pipeline designed to create personalized children's stories. By orchestrating Large Language Models (LLMs), Stable Diffusion (SDXL), and Text-to-Speech (TTS), the system generates unique narratives, consistent character illustrations based on a child's photo, and high-quality audio narration.

---

## System Architecture & Hardware Requirements

This project is optimized for **local deployment** to ensure data privacy and utilize consumer-grade hardware. All benchmarks were conducted on the following environment:

* **Processor:** Intel Core i7-9750H (6 Cores, 12 Threads) @ 2.60GHz
* **Memory:** 32GB DDR4 RAM
* **GPU:** NVIDIA GeForce RTX 2070 Max-Q (8GB GDDR6 VRAM)
* **System:** Windows 11 Pro (x64)

### Recommended Production Specs
To scale this system or reduce latency, the following hardware is recommended:
* **GPU:** NVIDIA RTX 3090/4090 or A10G (24GB+ VRAM)
* **RAM:** 32GB - 64GB
* **Storage:** 100GB+ NVMe SSD (for model weights and local caching)

---

## Setup & Execution

### 1. Backend & AI Pipeline (`/research`)
The backend handles the core orchestration of Qwen (Text/Safety), SDXL (Image), and Qwen3-TTS (Audio).

1.  **Navigate to the research directory:**
    ```bash
    cd research
    ```
2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
3.  **Start the API Server:**
    ```bash
    python server.py
    ```
    *The server runs by default on `http://localhost:8000`.*

### 2. Frontend Interface (`/frontend`)
The user interface is built with **Next.js** to allow users to input child details and upload reference photos.

1.  **Navigate to the frontend directory:**
    ```bash
    cd frontend
    ```
2.  **Install Node modules:**
    ```bash
    npm install
    ```
3.  **Run the development server:**
    ```bash
    npm run dev
    ```
    *Access the UI at `http://localhost:3000`.*
