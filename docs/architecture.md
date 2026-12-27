\# Enterprise Agentic AI — System Architecture



\## 1. Overview



Enterprise Agentic AI is an API-first procurement intelligence application designed to evaluate supplier proposals against organizational requirements.



The current MVP uses FastAPI, Pydantic, and locally hosted Ollama language models.



Its primary objective is to produce structured, evidence-focused procurement assessments that help human decision-makers identify unsupported supplier claims, missing information, and potential risks.



\*\*Architecture status:\*\* Current implementation documents the MVP. Future capabilities are identified separately.



\## 2. High-Level Architecture



```text

&#x20;                 API CLIENT

&#x20;                     |

&#x20;                     v

&#x20;                FASTAPI APP

&#x20;                     |

&#x20;         +-----------+-----------+

&#x20;         |                       |

&#x20;         v                       v

&#x20;      CHAT API              PROCUREMENT API

&#x20;         |                       |

&#x20;         v                       v

&#x20;   OLLAMA SERVICE          PROCUREMENT AGENTS

&#x20;                                 |

&#x20;                    +------------+------------+

&#x20;                    |                         |

&#x20;                    v                         v

&#x20;             DOCUMENT SERVICE          OLLAMA SERVICE

&#x20;                    |                         |

&#x20;                    v                         v

&#x20;             TEXT EXTRACTION           LOCAL QWEN MODEL

&#x20;                    |                         |

&#x20;                    +------------+------------+

&#x20;                                 |

&#x20;                                 v

&#x20;                        PYDANTIC VALIDATION

&#x20;                                 |

&#x20;                                 v

&#x20;                      STRUCTURED ASSESSMENT

&#x20;                                 |

&#x20;                                 v

&#x20;                          API RESPONSE

```



\## 3. Main Components



\### 3.1 FastAPI Application



Location: `backend/app/main.py`



Responsibilities:



\- Initialize the FastAPI application.

\- Register API routers.

\- Expose the root endpoint.

\- Expose the health-check endpoint.

\- Provide interactive API documentation.



\### 3.2 API Layer



Location: `backend/app/api/`



The API layer accepts client requests, validates incoming data, invokes the relevant services or agents, and returns responses.



Current endpoints include:



| Endpoint | Responsibility |

|---|---|

| `/api/v1/chat` | General interaction with the local AI service |

| `/api/v1/procurement/analyze` | Procurement analysis |

| `/api/v1/procurement/analyze-structured` | Validated structured procurement analysis |

| `/api/v1/procurement/analyze-document` | Uploaded document analysis |



\### 3.3 Procurement Agent



Location: `backend/app/agents/`



The procurement agents analyze supplier information against stated procurement requirements.



The structured procurement agent is responsible for:



1\. Receiving supplier information and procurement requirements.

2\. Constructing an evidence-focused analysis prompt.

3\. Requesting structured output from the language model.

4\. Parsing the model response.

5\. Validating the result against Pydantic schemas.

6\. Enforcing human-review requirements.

7\. Returning the validated assessment.



The agent is designed to distinguish supplier statements from demonstrated evidence.



\### 3.4 Ollama Service



Location: `backend/app/services/ollama.py`



The Ollama service provides the application with a local language-model interface.



Responsibilities:



\- Send requests to the local Ollama API.

\- Support asynchronous HTTP communication.

\- Pass model configuration from application settings.

\- Support structured JSON output using a response format.

\- Handle communication and response errors.



The default development model is `qwen3:4b-openhands`.



Other compatible local Ollama models can be configured through environment variables.



\### 3.5 Structured Procurement Models



Location: `backend/app/models/procurement\_structured.py`



Pydantic models define the expected structure of procurement assessments.



The structured assessment includes:



\- Requirement assessments.

\- Supplier claims.

\- Missing information.

\- Potential risks.

\- Recommended next steps.

\- Preliminary recommendation.

\- Overall evidence status.

\- Human-review status.



Validation helps prevent incomplete or incorrectly structured model output from being returned as a valid assessment.



\### 3.6 Document Extraction Service



Location: `backend/app/services/document\_extractor.py`



The document extraction service supports:



\- PDF

\- DOCX

\- TXT



It performs file validation and extracts text for downstream procurement analysis.



The current implementation includes limits for file size, extracted content, PDF page count, and DOCX archive contents.



Document extraction does not itself establish whether the extracted supplier claims are true.



\## 4. Procurement Analysis Workflow



The current structured procurement workflow follows these stages:



\### Stage 1 — Request Intake



The API receives:



\- Supplier name.

\- Procurement requirements.

\- Supplier proposal text.



Alternatively, the document endpoint accepts an uploaded supported document.



\### Stage 2 — Input Processing



The application validates incoming data.



For uploaded documents, the extraction service checks the file and extracts its text.



\### Stage 3 — AI Analysis



The procurement agent sends the requirements and proposal information to the configured Ollama model.



The prompt instructs the model to:



\- Evaluate each requirement.

\- Identify supplier claims.

\- Avoid inventing evidence.

\- Identify information gaps.

\- Highlight potential procurement risks.

\- Recommend follow-up actions.



\### Stage 4 — Structured Output



The language model is instructed to return data matching the procurement assessment schema.



\### Stage 5 — Validation



The application parses and validates the model response using Pydantic.



Invalid structured responses are handled as analysis errors rather than accepted as successful assessments.



\### Stage 6 — Human Review



The resulting assessment includes a preliminary recommendation and review status.



Human review remains mandatory before procurement decisions are approved.



\### Stage 7 — API Response



The API returns the validated procurement assessment to the client.



\## 5. Configuration



Application configuration is managed through:



\- `backend/app/core/config.py`

\- `.env.example`

\- `.env`



Important environment variables:



| Variable | Purpose |

|---|---|

| `APP\_NAME` | Application name |

| `APP\_VERSION` | Application version |

| `APP\_ENV` | Runtime environment |

| `DEBUG` | Development debug setting |

| `OLLAMA\_BASE\_URL` | Local Ollama service URL |

| `OLLAMA\_CHAT\_MODEL` | Configured chat model |

| `OLLAMA\_EMBEDDING\_MODEL` | Reserved embedding model configuration |



Secrets and local environment settings must not be committed to the public repository.



\## 6. Error Handling and Validation



The current implementation includes:



\- Request validation.

\- Structured response validation.

\- Document type validation.

\- Document size and extraction limits.

\- Ollama communication error handling.

\- Invalid model-output handling.

\- API-level error responses.



These controls improve reliability but do not guarantee that every AI-generated assessment is factually correct.



\## 7. Security and Human Oversight



The system is intended to support, not replace, human procurement professionals.



Important safeguards include:



\- Supplier claims are not automatically considered verified.

\- Missing evidence is explicitly identified.

\- Model-generated recommendations are preliminary.

\- Structured responses are validated before being returned.

\- Human approval is required before procurement decisions.

\- Autonomous purchasing and contract awards are outside the current scope.



Future production deployments will require additional security controls, access management, auditability, and operational monitoring.



\## 8. Testing Strategy



Automated tests are maintained under `backend/tests/`.



The current test suite covers areas including:



\- Application health.

\- Configuration.

\- Ollama service behavior.

\- Procurement agent behavior.

\- Structured model validation.

\- Document extraction.

\- Document upload endpoints.



The current development baseline is 32 passing tests.



Run tests from the repository root:



```powershell

python -m pytest backend\\tests -v

```



\## 9. Planned Architecture Evolution



The architecture is expected to evolve incrementally.



\### Phase 1 — Strengthen the MVP



\- Improve analysis reliability.

\- Expand structured validation.

\- Improve error handling.

\- Expand automated tests.



\### Phase 2 — Evidence-Grounded Retrieval



\- Add persistent document storage.

\- Introduce document chunking and embeddings.

\- Implement retrieval-augmented generation.

\- Attach evidence references to assessment findings.



\### Phase 3 — Agentic Orchestration



\- Introduce specialized procurement agents.

\- Add controlled agent coordination.

\- Implement tool permissions.

\- Add approval gates for sensitive actions.



\### Phase 4 — Enterprise Capabilities



\- Add database-backed persistence.

\- Introduce role-based access control.

\- Implement audit trails.

\- Add evaluation and observability.

\- Integrate supported external systems through MCP.



\### Phase 5 — User Interface and Deployment



\- Build a React and TypeScript frontend.

\- Add Docker-based deployment.

\- Establish CI/CD workflows.

\- Explore secure cloud hosting.



These phases describe planned work and should not be interpreted as completed functionality.



\## 10. Design Principles



The project follows several engineering principles:



1\. \*\*Evidence before conclusions:\*\* Separate claims from supporting evidence.

2\. \*\*Human oversight:\*\* Keep consequential procurement decisions under human control.

3\. \*\*Local-first development:\*\* Support local AI inference without mandatory paid AI APIs.

4\. \*\*Structured outputs:\*\* Validate model-generated data before returning it.

5\. \*\*Incremental development:\*\* Build and test capabilities before expanding architecture.

6\. \*\*Transparency:\*\* Identify missing information and limitations rather than concealing uncertainty.



\---



\*\*Repository:\*\* https://github.com/cybertraining07/Enterprise-Agentic-AI



\*\*Status:\*\* Open-source development MVP.

