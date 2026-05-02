# 🏛️ Solomon: Exploring Local LLM Potential with Microsoft Agent Framework

> **A high-performance autonomous AI Software Architect designed to push the boundaries of local LLMs using `llama.cpp` and the Microsoft Agent Framework.**

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License: AGPLv3](https://img.shields.io/badge/License-AGPLv3-blue.svg?style=for-the-badge)](LICENSE)
[![Microsoft Agent Framework](https://img.shields.io/badge/Microsoft%20Agent%20Framework-1.1+-0078D4?style=for-the-badge&logo=microsoft)](https://github.com/microsoft/agent-framework)
[![llama.cpp](https://img.shields.io/badge/Inference-llama.cpp-6CB52D?style=for-the-badge)](https://github.com/ggerganov/llama.cpp)
[![Playwright](https://img.shields.io/badge/Web-Intelligence-2EAD33?style=for-the-badge&logo=playwright)](https://playwright.dev/)

---

## 🌟 Project Vision

The primary goal of this project is to explore and demonstrate the capabilities of **Local Large Language Models (LLMs)** when orchestrated by a sophisticated agentic framework. By combining the raw power of `llama.cpp` with the structured orchestration of the **Microsoft Agent Framework**, I have created **Solomon**—an elite AI Software Architect.

Solomon is designed to enter unfamiliar codebases, analyze architectural flaws, and implement robust solutions autonomously, all while running entirely on local hardware. This project serves as a benchmark for how local models can handle complex, multi-step engineering tasks without relying on proprietary cloud APIs.

---

## 🚀 Key Innovations

### 1. 🧠 Custom Reasoning Engine
Standard clients often ignore `reasoning_content` (Chain of Thought) from local models. I engineered a custom `ReasoningContentChatCompletionClient` that captures the model's internal monologue, allowing the agent to "think" and self-correct before executing code changes.

### 2. 🔄 The Agentic Loop (Context Optimization)
To overcome the context window constraints of local LLMs, Solomon uses a surgical approach:
1. **Search** $\rightarrow$ Find relevant documentation and source files.
2. **Inspect** $\rightarrow$ Use `dir()` and `help()` to verify system states empirically.
3. **Execute** $\rightarrow$ Apply precise code modifications.
4. **Verify** $\rightarrow$ Validate the result through testing.

### 3. 🔒 Zero-Trust Knowledge Policy
To prevent hallucinations common in local models, Solomon operates under a "Zero-Trust" policy:
- It **must** perform a `web_search` for latest API signatures.
- It uses `markitdown` to clean web content into structured Markdown.
- It validates all system attributes before attempting any implementation.

### 4. 🛠️ Professional Tooling
- **LSP Integration**: Powered by `jedi` for symbolic navigation (Jump to Definition).
- **Web Intelligence**: Playwright-powered automation for real-time documentation retrieval.
- **CLI UX**: A professional terminal interface using `Rich` and `prompt_toolkit`.

---

## ⚡ Local Inference Engine: llama.cpp

This project leverages **llama.cpp**, a highly optimized C++ implementation for LLM inference. It allows for the execution of massive models on consumer hardware through techniques like **quantization (GGUF)** and GPU offloading.

### Why llama.cpp?
- **Efficiency**: Minimal overhead and high performance on both CPU and GPU.
- **Compatibility**: The `llama-server` provides an OpenAI-compatible API, allowing seamless integration with the Microsoft Agent Framework.
- **Privacy & Control**: Complete ownership of the data and the model weights.

### 🛠️ Local Server Configuration
To power Solomon, I run a local inference server with the following configuration (optimized for Gemma 4 31B):

```bash
~/projetos/llama.cpp/build/bin/llama-server \
  -m ~/models/gemma-4-31B-it-UD-Q5_K_XL.gguf \
  -ngl 99 \
  -np 1 \
  -cram 0 \
  --temp 1.0 \
  --top-p 0.95 \
  --top-k 64 \
  -c 48000
```

---

## 🛠️ Technical Stack

| Component | Technology |
| :--- | :--- |
| **Orchestration** | Microsoft Agent Framework (`agent-framework-openai`) |
| **Inference** | `llama.cpp` (Local LLM execution) |
| **Web Tools** | `Playwright`, `MarkItDown` |
| **Navigation** | `jedi` (LSP-powered) |
| **Language** | Python 3.11+ |

---

## 📂 Project Structure

```text
solomon/
├── main.py           # Entry point & configuration manager
├── clients.py        # Custom LLM client for reasoning support
├── prompt.py         # Zero-Trust system prompt logic
├── renderer.py       # Streaming output handler
├── pyproject.toml    # Project metadata & dependencies
├── tools/            # Modular capability sets
│   ├── system.py     # Coding and OS tools
│   ├── web.py        # Browser and search tools
│   └── navigation.py # LSP-powered symbolic navigation
└── tests/            # Unit tests and validation suites
```

---

## ⚙️ Installation & Usage

### 1. Environment Setup
```bash
python -m venv .venv
source .venv/bin/activate
```

### 2. Install Package
**For Production/Standard Use:**
```bash
pip install .
```

**For Development (Editable mode with dev dependencies):**
```bash
pip install -e ".[dev]"
```

### 3. Configuration
Set your local LLM server URL (ensure `llama-server` is running):
```bash
solomon --set-url http://localhost:8080
```

### 4. Run
```bash
solomon --source-dir /path/to/your/project
```

---

## 🔮 Roadmap

- [ ] **Automated Testing**: Integrate `pytest` execution into the agent loop.
- [ ] **Graph-Based Indexing**: Implement a local codebase graph for faster context retrieval.
- [ ] **Multi-Agent**: Add a "Reviewer Agent" to audit Solomon's changes.
- [ ] **Deep Research Agent**: Implement a recursive research agent for autonomous knowledge synthesis and deep-dive technical discovery.

---

## ⚖️ License & Commercial Use

This project is licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)**. 

**Commercial Use**: If you wish to use Solomon within a proprietary environment or as part of a commercial product without the requirements of the AGPLv3, please contact me for a commercial license.

---

## 🤝 Connect

- **LinkedIn**: [Vinícius Silva Ramos](https://www.linkedin.com/in/vinicius-silva-ramos-1640a132/)
- **GitHub**: [viniciussilvaramos](https://github.com/viniciussilvaramos)

---

*Built by Vinícius Silva Ramos — Exploring the frontier of Local AI and Autonomous Engineering.*
