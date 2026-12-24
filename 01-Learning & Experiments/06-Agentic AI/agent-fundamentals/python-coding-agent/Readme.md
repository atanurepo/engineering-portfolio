# Local AI Coding Agent

A locally hosted AI coding assistant built using Python, Ollama, and Qwen3 14B. The agent can interact with a project repository using tool calling, inspect source code, search files, and create new files with user approval.

## A. Local Installation of Ollama Model (Qwen3:14B)

Follow the steps below to install and configure Ollama with the Qwen3 14B model.

### 1. Install Ollama

Download and install Ollama from the official website:

[https://ollama.com/](https://ollama.com/)

### 2. Verify Ollama Installation

After installation, open a terminal or PowerShell and check the installed version:

```bash
ollama --version
```

### 3. Verify Ollama on the Local System

Check whether Ollama is installed and view the available local models:

```bash
ollama list
```

### 4. Download and Run the Qwen3 Model

Execute the following command to download and run the Qwen3 14B model:

```bash
ollama run qwen3:14b
```

### 5. Test the Model

Once the model starts, try a simple question to verify that it is responding correctly:

```text
Explain how Python decorators work.
```

### 6. Start the Ollama Server

Start the Ollama server to expose its local API endpoint:

```bash
ollama serve
```

> **Note:** If Ollama is already running as a background service, you may not need to execute this command again.

### 7. Default API Endpoint

Ollama exposes its local API through the following default endpoint:

```text
http://localhost:11434
```

The OpenAI-compatible API endpoint used by this project is:

```text
http://localhost:11434/v1
```

---

## B. How the Agent Actually Works Internally

The agent follows a multi-step execution pattern in which the LLM decides which tools to invoke, while Python executes the actual operations.

### Stage 1: User Sends a Request

The CLI collects the user's instruction and passes it to the `run_agent()` function.

### Stage 2: Python Sends the Conversation to Ollama

The application sends the following information to the Ollama-hosted LLM:

- System prompt and agent instructions.
- User request.
- Available tool definitions.
- Existing conversation history.

### Stage 3: The Model Selects a Tool

Instead of generating a normal text response, the model may return a structured tool call.

For example, the model might request the `list_files` tool to discover files in the project directory.

### Stage 4: Python Executes the Function

The tool router looks up the requested function name in the tool registry and invokes the corresponding Python function.

The actual file-system operation is performed by Python, not directly by the LLM.

### Stage 5: Tool Output Returns to the Model

The application appends the tool execution result to the conversation history using the corresponding tool-call ID.

The model can now analyse and use the returned information.

### Stage 6: The Model Decides What to Do Next

Based on the tool execution result, the model may decide to:

- Read another file.
- Search for a specific function or code snippet.
- Inspect another directory.
- Execute another available tool.
- Return a final explanation.

This is why the application uses an execution loop rather than making a single model request.

### Stage 7: The Agent Returns Its Final Response

When the model stops requesting additional tools, the application displays its final response to the user.

This execution pattern is commonly called a **Tool-Calling Agent Loop**.

The agent's reasoning and decision-making capabilities are provided by the LLM, while the actual operations are performed by the tools exposed to it.

---

## C. Project Summary

| Component | Technology |
|---|---|
| Programming Language | Python |
| Local LLM Runtime | Ollama |
| Language Model | Qwen3 14B |
| LLM Integration | OpenAI Python SDK |
| Tool Integration | Function / Tool Calling |
| Configuration Management | Python dotenv |

---

## D. Implemented Capabilities

The current implementation supports the following capabilities:

- **Local LLM Inference:** Run the language model locally using Ollama.
- **Project File Discovery:** Discover and list files within the project directory.
- **Source Code Reading:** Read and inspect source-code files.
- **Text-Based Code Search:** Search for specific text across project files.
- **Multi-Step Tool Calling:** Allow the LLM to invoke multiple tools dynamically.
- **Basic Code Analysis:** Analyse source code and explain its functionality.
- **Approval-Based File Creation:** Create new files only after explicit user approval.
- **Basic File-System Guardrails:** Restrict file access and prevent unauthorized file modifications.

---

## E. Repository Structure

The current project follows a simple and modular structure:

```text
python-coding-agent/
│
├── .env
├── .gitignore
├── main.py
├── tools.py
│
└── sample-project/
    └── app/
        └── auth.py
```

### File and Directory Responsibilities

| File / Directory | Responsibility |
|---|---|
| `.env` | Stores environment-specific configuration such as


## Project Structure and File Responsibilities

The project follows a modular architecture that separates LLM integration, tool definitions, and actual file-management operations.

Each Python module has a specific responsibility:

| File | Responsibility |
|---|---|
| `file_operations.py` | Contains the actual Python implementations of file-management operations, such as path validation, file discovery, file reading, code searching, and file creation. |
| `tools.py` | Defines tool schemas compatible with Ollama using the Chat Completions function-calling format and maintains the tool execution registry. |
| `tools_openai.py` | Defines tool schemas compatible with OpenAI's Responses API and maintains the tool execution registry. |
| `main.py` | Implements the agent orchestration logic using Ollama and the locally hosted Qwen3 14B model. |
| `main_openai.py` | Implements the agent orchestration logic using OpenAI models and the OpenAI Responses API. |

### Architectural Design Principles

- **Separation of Concerns:** Keeps file-management logic separate from LLM integration and orchestration.
- **Code Reusability:** Both Ollama and OpenAI agents reuse the same Python file-management implementations through `file_operations.py`.
- **Provider Independence:** Each LLM provider has its own tool definitions, allowing provider-specific function-calling formats.
- **Modularity and Extensibility:** New tools and LLM providers can be integrated without duplicating existing business logic.

**Key Architectural Principle:** The LLM determines which action needs to be performed, the tool definitions describe the available capabilities, and the Python functions execute the actual operations.