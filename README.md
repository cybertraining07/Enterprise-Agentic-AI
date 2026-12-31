\# Enterprise Agentic AI



An open-source AI-powered procurement intelligence system designed to help organizations evaluate supplier proposals against business requirements.



The system uses locally hosted language models to analyze supplier submissions, identify evidence gaps, highlight potential risks, and generate structured assessments for human review.



\*\*Project status:\*\* Early-stage MVP — API-first, under active development.



\## The Problem



Organizations evaluating suppliers often receive proposals containing broad promises but limited supporting evidence.



Manually comparing these proposals against procurement requirements can be time-consuming and inconsistent.



Enterprise Agentic AI aims to make this process more structured, transparent, and evidence-focused.



\## Current Features



\- Supplier proposal analysis against procurement requirements.

\- Structured procurement assessments using Pydantic.

\- Evidence evaluation and identification of unsupported claims.

\- Detection of missing supplier information.

\- Identification of potential procurement risks.

\- Recommended follow-up actions.

\- PDF, DOCX, and TXT document uploads.

\- Local AI inference using Ollama.

\- Human review requirements for procurement decisions.



\## Technology Stack



| Component | Technology |

|---|---|

| Backend | FastAPI |

| Language | Python |

| AI inference | Ollama |

| Default local model | qwen3:4b-openhands |

| Data validation | Pydantic |

| HTTP client | HTTPX |

| Document processing | PyMuPDF, python-docx |

| Testing | Pytest |



\## Architecture



```text

Client

&#x20; |

&#x20; v

FastAPI

&#x20; |

&#x20; +---- Chat API

&#x20; |

&#x20; +---- Procurement API

&#x20;         |

&#x20;         v

&#x20;    Procurement Agent

&#x20;         |

&#x20;         v

&#x20;     Ollama Service

&#x20;         |

&#x20;         v

&#x20;    Local Language Model

&#x20;         |

&#x20;         v

&#x20;  Structured Validation

&#x20;         |

&#x20;         v

&#x20;  Procurement Assessment

```



\## Getting Started



\### Prerequisites



\- Python compatible with the dependencies in `backend/requirements.txt`

\- \[Ollama](https://ollama.com/)

\- Git



\### 1. Clone the repository



```bash

git clone https://github.com/cybertraining07/Enterprise-Agentic-AI.git

cd Enterprise-Agentic-AI

```



\### 2. Create a virtual environment



Windows PowerShell:



```powershell

py -m venv .venv

.\\.venv\\Scripts\\Activate.ps1

```



\### 3. Install dependencies



```powershell

python -m pip install --upgrade pip

python -m pip install -r backend\\requirements.txt

```



\### 4. Configure environment variables



```powershell

Copy-Item .env.example .env

```



Default configuration:



```text

APP\_NAME=Enterprise Agentic AI

APP\_VERSION=0.1.0

APP\_ENV=development

DEBUG=true

OLLAMA\_BASE\_URL=http://localhost:11434

OLLAMA\_CHAT\_MODEL=qwen3:4b-openhands

OLLAMA\_EMBEDDING\_MODEL=nomic-embed-text

```



\### 5. Configure Ollama



The default chat model, `qwen3:4b-openhands`, is a locally configured model used during development. It is not guaranteed to be available as a public Ollama registry tag.



If you do not have this model, install a compatible Ollama model and update `OLLAMA\_CHAT\_MODEL` in `.env` to match its installed name.



For example, if you have installed `qwen3:4b-instruct`:



```text

OLLAMA\_CHAT\_MODEL=qwen3:4b-instruct

```



Check installed models:



```powershell

ollama list

```



The embedding model setting is reserved for planned retrieval functionality unless used by a future integration.

### Optional: Configure Nebius Token Factory

The application also supports Nebius Token Factory as an alternative cloud AI provider.

Ollama remains the default provider. To use Nebius, update the following settings in your local `.env` file:

```text
AI_PROVIDER=nebius
NEBIUS_BASE_URL=https://api.tokenfactory.nebius.com/v1
NEBIUS_API_KEY=your_nebius_api_key
NEBIUS_CHAT_MODEL=your_enabled_nebius_model
```

Replace the placeholder values with credentials and a model identifier available to your Nebius account.

**Security:** Keep your API key in `.env`. Never commit API keys or publish them in source code, screenshots, or logs.

To switch back to local inference:

```text
AI_PROVIDER=ollama
```

Nebius usage is subject to your account's available credits, billing arrangements, and model access.

\### 6. Start the API



From the repository root:



```powershell

cd backend

uvicorn app.main:app --reload

```



Available endpoints:



\- API root: http://127.0.0.1:8000/

\- Health check: http://127.0.0.1:8000/health

\- Interactive API documentation: http://127.0.0.1:8000/docs



\## API Endpoints



| Method | Endpoint | Purpose |

|---|---|---|

| GET | `/` | API information |

| GET | `/health` | Health check |

| POST | `/api/v1/chat` | Chat with the local AI service |

| POST | `/api/v1/procurement/analyze` | Procurement proposal analysis |

| POST | `/api/v1/procurement/analyze-structured` | Structured procurement assessment |

| POST | `/api/v1/procurement/analyze-document` | Analyze an uploaded document |



\### Example procurement request



POST `/api/v1/procurement/analyze-structured`



```json

{

&#x20; "supplier\_name": "Northstar Office Supplies",

&#x20; "requirements": "Consistent product quality, reliable delivery, competitive pricing and documented business references.",

&#x20; "proposal\_text": "We supply office equipment and promise weekly deliveries. Our prices are competitive. We have several business customers. We do not include detailed pricing schedules, quality certifications, delivery performance records, or named customer references."

}

```



The response can include:



\- Executive summary

\- Requirement-by-requirement assessment

\- Supplier claims

\- Missing information

\- Potential risks

\- Recommended next steps

\- Preliminary recommendation

\- Overall evidence status

\- Human review status



See `/docs` for the complete API schemas.



\## Running Tests



From the repository root:



```powershell

python -m pytest backend\\tests -v

```



The current development test suite has 32 passing tests.



\## Responsible AI and Human Oversight



This project supports procurement analysis. It does not replace procurement professionals.



\- AI-generated assessments may contain errors.

\- Supplier claims must not automatically be treated as verified facts.

\- Missing evidence should be identified, not invented.

\- Recommendations are preliminary.

\- Human review is required before procurement decisions are approved.

\- The system does not autonomously purchase goods or award contracts.



Avoid submitting confidential supplier or organizational information to untrusted deployments.



\## Roadmap



Planned development:



\- \[ ] Improve procurement evaluation and validation.

\- \[ ] Add retrieval-augmented generation (RAG).

\- \[ ] Add persistent database storage.

\- \[ ] Add evidence references and citations.

\- \[ ] Introduce multi-agent orchestration.

\- \[ ] Add Model Context Protocol (MCP) integrations.

\- \[ ] Add approval workflows and role-based access control.

\- \[ ] Add audit logging and evaluation metrics.

\- \[ ] Build a React and TypeScript frontend.

\- \[ ] Add Docker deployment and CI/CD.

\- \[ ] Explore secure cloud deployment.



These are planned features, not existing capabilities.



\## Contributing



Contributions, bug reports, and suggestions are welcome.



Please open a GitHub issue to discuss significant changes before submitting a pull request.



\## Repository



https://github.com/cybertraining07/Enterprise-Agentic-AI



An evolving open-source AI engineering project focused on enterprise automation, evidence-based analysis, and responsible agentic AI.

