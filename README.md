# Enterprise-Agentic-AI
### Evidence-Grounded AI for Enterprise Procurement Decisions

**Problem**

Organisations regularly evaluate supplier proposals containing marketing claims, promises, certifications, pricing information, and supporting documents. Procurement teams must determine whether suppliers have actually demonstrated that they meet the stated requirements.

This process can be time-consuming and difficult to audit. An AI system that simply summarizes supplier proposals may incorrectly treat unsupported claims as verified evidence.

**Solution**

Enterprise-Agentic-AI is a governed AI platform that helps procurement teams analyse supplier proposals using evidence-grounded assessments.

The system evaluates supplier responses against procurement requirements, distinguishes documentary evidence from unsupported claims, identifies missing information, preserves relevant supporting quotations, and assigns structured evidence statuses.

**How it works**

1. The user submits supplier proposal information.
2. The AI agent identifies relevant claims and supporting evidence.
3. The system evaluates evidence against individual procurement requirements.
4. It identifies unsupported claims, incomplete documentation, and missing information.
5. It produces a structured assessment with evidence references and human-review safeguards.

**What makes it different**

Enterprise-Agentic-AI is designed to distinguish what a supplier says from what the submitted documentation actually demonstrates.

Its safeguards include:
- Evidence-grounded classification.
- Validation of supporting quotations.
- Deterministic evaluation checks.
- Negative controls for detecting injected defects.
- Human-review requirements.
- Local observability and trace instrumentation.

**Target users**

- Procurement professionals.
- Supplier evaluation teams.
- Enterprise purchasing departments.
- Organisations seeking more transparent proposal assessments.

**Responsible AI**

The platform supports human decision-making rather than replacing procurement professionals. Its assessments require human review, and its evaluation results are presented with their limitations.

**Vision**

Make enterprise AI assessments more transparent, evidence-grounded, auditable, and accountable.

## Current Features

- Supplier proposal analysis against defined procurement requirements.
- Structured procurement assessments using Pydantic models.
- Requirement-level evidence classification.
- Separation of supplier-reported information from supporting documentary evidence.
- Identification of unsupported claims and evidence gaps.
- Detection of missing supplier information and documents.
- Identification of potential procurement risks.
- Recommended follow-up actions and preliminary recommendations.
- PDF, DOCX, and TXT proposal input support.
- Local language-model inference through Ollama.
- Optional Nebius AI provider integration.
- Human review required for procurement assessments.

The structured assessment includes requirement statuses, supplied information, supporting evidence, evidence gaps, supplier claims, missing information, risks, and recommended actions.

## Technology Stack

| Component | Technology |
|---|---|
| Backend API | FastAPI |
| Language | Python |
| Local inference | Ollama |
| Local model configuration | qwen3:4b-openhands |
| Optional hosted inference | Nebius AI |
| Data validation | Pydantic |
| HTTP client | HTTPX |
| PDF processing | pypdf |
| DOCX processing | python-docx |
| Testing | Pytest |

## Architecture

## Architecture

```text
Client
  |
  v
FastAPI
  |
  +-- Chat API
  |
  +-- Procurement API
         |
         v
  Structured Procurement Agent
         |
         v
     AI Provider Service
         |
         +-------------------+
         |                   |
         v                   v
    Local Ollama       Nebius Token Factory
         |                   |
         v                   v
    Local Model         Hosted Model
         |                   |
         +---------+---------+
                   |
                   v
       Structured Output Validation
                   |
                   v
       Procurement Assessment
                   |
                   v
              Human Review
```

The procurement agent validates model-generated structured output and applies deterministic safeguards to selected evidence-classification cases. These safeguards complement model analysis; they do not replace human verification.

## Getting Started

### Prerequisites

- Python 3.13
- Git
- [Ollama](https://ollama.com/download) for local inference
- An Ollama-compatible chat model

### 1. Clone the repository

```powershell
git clone https://github.com/cybertraining07/Enterprise-Agentic-AI.git
cd Enterprise-Agentic-AI
```

### 2. Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install backend dependencies

```powershell
pip install -r backend\requirements.txt
```

### 4. Install and configure Ollama

Install Ollama and make sure its service is running.

Download the public Qwen3 chat model:

```powershell
ollama pull qwen3:4b
```

### 5. Configure environment variables

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

For a fresh installation, open `.env` and configure the chat model:

```dotenv
AI_PROVIDER=ollama
OLLAMA_CHAT_MODEL=qwen3:4b

```

The repository's example configuration uses `qwen3:4b-openhands` as its default chat model. This is a custom local Ollama model used for the project's existing benchmark results; it is not a publicly pullable model tag. Use `qwen3:4b` for the reproducible fresh-install setup above.

### Optional: Configure Nebius Token Factory

The application also supports hosted inference through Nebius Token Factory.

To use it, configure the following values in `.env`:

```dotenv
AI_PROVIDER=nebius
NEBIUS_BASE_URL=https://api.tokenfactory.nebius.com/v1
NEBIUS_API_KEY=your_nebius_api_key
NEBIUS_CHAT_MODEL=your_nebius_model
```

Obtain an API key and select an available model through Nebius. Keep API credentials private and do not commit your `.env` file.

### 6. Start the API

From the repository root, activate the virtual environment if it is not already active, then run:

```powershell
cd backend
uvicorn app.main:app --reload
```

The API is available at:

- API root: http://127.0.0.1:8000
- Interactive API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Root endpoint |
| GET | `/health` | Health check |
| POST | `/api/v1/chat` | Chat interface |
| POST | `/api/v1/procurement/analyze` | Procurement analysis |
| POST | `/api/v1/procurement/analyze-structured` | Structured procurement assessment |
| POST | `/api/v1/procurement/analyze-document` | Document-based procurement analysis |

Refer to the interactive API documentation at `/docs` for request schemas and endpoint details.

## Example Procurement Requirements

A procurement assessment can evaluate requirements such as:

1. Demonstrated reliable on-time delivery performance.
2. Verified quality management certification.
3. Transparent and documented pricing.
4. Demonstrated capacity to fulfil at least 500 orders weekly.

The agent evaluates the supplier's submitted proposal against these requirements and identifies where supporting evidence is missing or insufficient.

## Evidence and Responsible AI

The system is designed to distinguish supplier statements from evidence that can actually be examined in the submitted proposal.

A supplier's assertion that a report, certificate, or record exists does not establish that the underlying document was provided or verified.

The system:

- Identifies evidence gaps and missing documentation.
- Avoids treating selected supplier-reported claims as independently verified documentary evidence.
- Produces structured assessments for review.
- Requires human review before procurement decisions.

**The system does not autonomously approve suppliers, award contracts, or make purchasing decisions.**

Its output is decision support, not a substitute for procurement due diligence.

## Testing and Evaluation

The backend test suite currently reports **49 passing tests** and **2 non-blocking deprecation warnings**.

The warnings concern an unset `pytest-asyncio` fixture loop-scope configuration and Starlette's deprecated integration with `httpx` in `TestClient`. Neither warning currently causes test failures.

Run the tests from the repository root:

```powershell
.\.venv\Scripts\Activate.ps1
cd .\backend
$env:PYTHONPATH = (Get-Location).Path
python -m pytest -q
```

An eight-case synthetic evidence-quality benchmark was run using the configured local Ollama model (`qwen3:4b-openhands`). All eight scenarios passed, covering supported, partially supported, insufficient evidence, and not demonstrated classifications.

Additional evaluation checks reported:

- **9/9** deterministic evaluation checks passed.
- **6/6** evaluated quotations passed validation.
- **5/5** injected defects detected by negative controls.

The backend also includes local OpenTelemetry tracing for procurement analysis and LLM interactions. Future AGI platform export is not yet implemented.

These are targeted evaluation results, not a comprehensive measure of model accuracy or production performance.

For detailed results, benchmark scenarios, reproducibility instructions, tracing details, and limitations, see [Evaluation and Observability](docs/EVALUATION.md).

## Current Limitations

- The project is an early-stage MVP.
- Assessment quality depends partly on the submitted proposal and language-model output.
- Evidence safeguards cover defined cases and are not a substitute for comprehensive document verification.
- Human review remains necessary.
- A dedicated frontend is not currently included.
- Future AGI evaluation integration is not yet documented as implemented.

## Roadmap

- Future AGI evaluation and observability integration.
- Expanded evidence-grounding and adversarial test coverage.
- Retrieval-augmented generation (RAG).
- Persistent procurement records and audit logging.
- Multi-agent orchestration.
- MCP integration.
- Human approval workflows.
- Dedicated frontend.
- Docker deployment and hosting options.

## Contributing

Contributions, bug reports, and suggestions are welcome.

Please open an issue to discuss significant changes before submitting a pull request.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
