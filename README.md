# Sahulat AI Concierge

### A Multi-Agent Conversational AI Platform for Everyday Services

\<p align="center">   \<a href="[https://sahulat-concierge-rk.vercel.app/](https://sahulat-concierge-rk.vercel.app/)">     \<img src="[https://img.shields.io/badge/Live%20Demo-Visit%20Application-16A34A?style=for-the-badge](https://img.shields.io/badge/Live%20Demo-Visit%20Application-16A34A?style=for-the-badge)" alt="Live Demo">   \</a>   \<img src="[https://img.shields.io/badge/Python-Flask-3776AB?style=for-the-badge&logo=python&logoColor=white](https://img.shields.io/badge/Python-Flask-3776AB?style=for-the-badge\&logo=python\&logoColor=white)" alt="Python Flask">   \<img src="[https://img.shields.io/badge/Frontend-JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black](https://img.shields.io/badge/Frontend-JavaScript-F7DF1E?style=for-the-badge\&logo=javascript\&logoColor=black)" alt="JavaScript">   \<img src="[https://img.shields.io/badge/Database-SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white](https://img.shields.io/badge/Database-SQLite-003B57?style=for-the-badge\&logo=sqlite\&logoColor=white)" alt="SQLite">   \<img src="[https://img.shields.io/badge/Deployment-Vercel%20%2B%20Railway-000000?style=for-the-badge](https://img.shields.io/badge/Deployment-Vercel%20%2B%20Railway-000000?style=for-the-badge)" alt="Deployment"> \</p>

---

## Overview

**Sahulat AI Concierge** is a multi-agent conversational AI application designed to simplify access to everyday services through a unified interface.

Built around the concept of a Pakistani super app, the platform enables users to interact with specialized AI agents for home services, healthcare appointments, and customer support.

Instead of navigating multiple service workflows, users can communicate through a single conversational interface. An orchestration layer identifies the user's intent, routes requests to the appropriate specialist agent, and coordinates the required tools.

The system combines rule-based natural language understanding, optional LLM-assisted intent classification, persistent booking records, execution tracing, and confirmation-based safety controls.

**Project:** FemHack 2026 × Sahulat
**Challenge:** AIDS-F — Option 4: Multi-Agent Sahulat Concierge

## Live Application

| Component        | URL                                                                               |
| ---------------- | --------------------------------------------------------------------------------- |
| Live Frontend    | [Visit Application](https://sahulat-concierge-rk.vercel.app/)                     |
| Backend API      | [Railway Backend](https://sahulatconcierge-production.up.railway.app/)            |
| API Health Check | [Check API Status](https://sahulatconcierge-production.up.railway.app/api/health) |
| Source Code      | [GitHub Repository](https://github.com/Rohama789-blip/Sahulat_Concierge)          |

## Key Capabilities

- **Multi-Agent Orchestration:** Routes user requests to specialized agents based on detected intent.
- **Home Services:** Supports provider discovery, availability checks, booking creation, and cancellation.
- **Healthcare Appointments:** Handles doctor appointment requests and related workflows.
- **Policy & Support:** Retrieves answers from the Sahulat policy FAQ.
- **Conversational Interface:** Supports English and Roman Urdu interactions.
- **Contextual Memory:** Maintains conversation context and persisted booking history.
- **Wallet Simulation:** Demonstrates wallet charges and session spending limits.
- **Human-in-the-Loop:** Supports escalation for complaints, refunds, and urgent medical requests.
- **Execution Observability:** Records agent steps and tool calls for inspection.
- **Safety Controls:** Applies PII redaction, prompt-injection checks, and explicit action confirmation.

---

## System Architecture

The following architecture illustrates how the user interface, backend API, safety layer, orchestration engine, specialist agents, tools, and database work together.

```mermaid
flowchart TD
    U(["User"]) --> UI["Web Interface<br/>HTML, CSS, JavaScript"]
    UI --> API["Flask REST API"]
    API --> SG["Safety Gate & Guardrails"]
    SG --> NLU["Natural Language Understanding"]
    NLU --> ORC["Agent Orchestrator"]

    ORC --> HS["Home Services Agent"]
    ORC --> HA["Health Appointments Agent"]
    ORC --> PS["Policy & Support Agent"]

    HS --> TL["Tool Execution Layer"]
    HA --> TL
    PS --> TL

    TL --> DB[("SQLite Database")]
    TL --> FAQ["Policy FAQ Retrieval"]
    TL --> WAL["Simulated Wallet"]

    ORC --> TRACE["Execution Tracing"]
    TRACE --> INS["Insights Dashboard"]

    DB --> RESP["Response Generation"]
    FAQ --> RESP
    WAL --> RESP
    RESP --> UI

    style U fill:#d1fae5,stroke:#059669,color:#064e3b
    style ORC fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    style TL fill:#fef3c7,stroke:#d97706,color:#78350f
    style DB fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
```

### Request Lifecycle

1. **User Input:** The user submits a request through the web interface.
2. **Safety Validation:** The safety layer checks for sensitive information and potentially unsafe input.
3. **Intent Recognition:** The NLU layer identifies the intent using deterministic rules, with an optional LLM fallback for unknown intents.
4. **Agent Selection:** The orchestrator selects the appropriate specialist agent.
5. **Tool Execution:** The selected agent invokes the relevant tools.
6. **Action Confirmation:** Write operations require a valid confirmation grant.
7. **Data Persistence:** Results and relevant state are stored.
8. **Response & Tracing:** The application returns a response and records execution traces.

## Multi-Agent Design

| Agent                     | Primary Responsibility                           |
| ------------------------- | ------------------------------------------------ |
| Orchestrator              | Intent routing, agent coordination, and handoffs |
| Home Services Agent       | Service discovery, availability, and bookings    |
| Health Appointments Agent | Doctor appointment workflows                     |
| Policy & Support Agent    | FAQ retrieval and customer support               |

The orchestrator separates request coordination from domain-specific execution, making the architecture easier to understand and extend.

## Safety & Security

Safety is implemented at both the orchestration and tool-execution layers.

| Control                | Implementation                          |
| ---------------------- | --------------------------------------- |
| PII Protection         | Sensitive information redaction in logs |
| Prompt Injection       | Input checks and guardrails             |
| Booking Confirmation   | Explicit user confirmation              |
| Payment Confirmation   | Confirmation grant verification         |
| Confirmation Integrity | HMAC-signed grants                      |
| Spending Controls      | Per-session spending limit              |
| Unsafe Requests        | Refusal and out-of-scope handling       |
| Observability          | Redacted execution traces               |

**Important:** Booking creation, cancellation, and wallet charge operations require a confirmation grant. The tools independently verify the grant before performing write operations.

## Technology Stack

| Layer                          | Technology                      |
| ------------------------------ | ------------------------------- |
| Frontend                       | HTML5, CSS3, JavaScript         |
| Backend                        | Python, Flask                   |
| Database                       | SQLite                          |
| Agent Architecture             | Multi-Agent Orchestration       |
| Natural Language Understanding | Rule-based intent recognition   |
| Optional LLM                   | Groq                            |
| Policy Retrieval               | FAQ-based retrieval             |
| Security                       | Guardrails, PII Redaction, HMAC |
| Testing                        | Pytest                          |
| Frontend Hosting               | Vercel                          |
| Backend Hosting                | Railway                         |

## Application Modules

The application includes 12 user-facing pages.

| Module          | Description                            |
| --------------- | -------------------------------------- |
| Home            | Application overview and navigation    |
| Services        | Service catalogue and examples         |
| How It Works    | Workflow explanation                   |
| Agents          | Agent roles and architecture           |
| Safety          | Security and guardrail information     |
| Login           | Demo customer selection                |
| Concierge Chat  | Conversational AI interface            |
| Bookings        | Booking history and actions            |
| Wallet & Memory | Wallet simulation and stored context   |
| Help Centre     | Searchable policy FAQ                  |
| Insights        | Execution traces and evaluation        |
| About           | Project details and technical overview |

---

## Repository Structure

```text
Sahulat_Concierge/
│
├── backend/
│   ├── app.py
│   ├── Procfile
│   ├── requirements.txt
│   ├── .env.example
│   │
│   ├── concierge/
│   │   ├── agents.py
│   │   ├── orchestrator.py
│   │   ├── tools.py
│   │   ├── guardrails.py
│   │   ├── policy_rag.py
│   │   ├── tracing.py
│   │   └── db.py
│   │
│   ├── data/
│   ├── eval/
│   └── tests/
│
├── frontend/
│   ├── index.html
│   ├── chat.html
│   ├── services.html
│   ├── bookings.html
│   ├── wallet.html
│   ├── login.html
│   ├── agents.html
│   ├── insights.html
│   ├── help.html
│   ├── safety.html
│   ├── about.html
│   ├── how-it-works.html
│   │
│   ├── css/
│   ├── js/
│   └── assets/
│
├── docs/
│
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.x
- Git
- pip

### 1. Clone the Repository

```bash
git clone https://github.com/Rohama789-blip/Sahulat_Concierge.git

cd Sahulat_Concierge
```

### 2. Navigate to Backend

```bash
cd backend
```

### 3. Create a Virtual Environment

**Windows:**

```powershell
python -m venv .venv
.venv\Scripts\activate
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the Application

```bash
python app.py
```

Open the application:

[http://127.0.0.1:5000](http://127.0.0.1:5000)

The backend also serves the frontend during local development, allowing the application to run through a single local server.

### Optional LLM Configuration

The application supports an optional Groq integration for unknown-intent classification.

Configure the environment variables in your deployment environment:

```env
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key
```

The application can operate using its rule-based functionality without an LLM API key.

Never commit API keys or production secrets to the repository.

---

## Deployment Architecture

The production application uses separate frontend and backend hosting.

```mermaid
flowchart TD
    U(["Users"]) --> V["Vercel<br/>Static Frontend"]
    V -->|"HTTPS API Requests"| R["Railway<br/>Backend Hosting"]
    R --> F["Flask Application"]
    F --> A["Agent Orchestrator"]
    A --> T["Tools & Services"]
    T --> DB[("SQLite Database")]
    A --> RESP["API Response"]
    RESP --> V
    V --> U

    style U fill:#d1fae5,stroke:#059669,color:#064e3b
    style V fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    style R fill:#fef3c7,stroke:#d97706,color:#78350f
    style DB fill:#ede9fe,stroke:#7c3aed,color:#4c1d95
```

### Frontend — Vercel

| Setting           | Value                           |
| ----------------- | ------------------------------- |
| Repository        | Sahulat_Concierge               |
| Root Directory    | frontend                        |
| Framework Preset  | Other                           |
| Build Command     | Not required                    |
| Output Directory  | .                               |
| Production Domain | sahulat-concierge-rk.vercel.app |

### Backend — Railway

| Setting           | Value                                      |
| ----------------- | ------------------------------------------ |
| Repository        | Sahulat_Concierge                          |
| Root Directory    | backend                                    |
| Framework         | Flask / Python                             |
| Server            | Gunicorn via Procfile                      |
| Production Domain | sahulatconcierge-production.up.railway.app |

### API Configuration

File: `frontend/js/config.js`

```javascript
const PROD_API = "https://sahulatconcierge-production.up.railway.app";
```

The frontend uses this configuration to communicate with the deployed backend.

### Railway Environment Configuration

Review `backend/.env.example` and configure the required environment variables in Railway.

Important deployment settings include:

- `SAHULAT_SECRET`
- `CORS_ORIGINS`
- `SERVE_FRONTEND=0`
- `LLM_PROVIDER=none` when the optional LLM is not required
- `SAHULAT_DB` when using a persistent database volume

For persistent SQLite storage, attach a Railway Volume and configure the database path, for example:

```env
SAHULAT_DB=/data/sahulat.db
```

Configure `CORS_ORIGINS` with the exact deployed frontend origin:

```env
CORS_ORIGINS=https://sahulat-concierge-rk.vercel.app
```

Keep `SAHULAT_SECRET` stable across deployments. Changing it can invalidate existing confirmation grants.

---

## Testing & Evaluation

Run automated tests from the backend directory:

```bash
python -m pytest -q
```

Run the evaluation suite:

```bash
python -m eval.run_eval
```

### Recorded Project Evaluation

| Evaluation Area        |  Result |
| ---------------------- | ------: |
| Evaluation Scenarios   |      10 |
| Evaluation Assertions  |     103 |
| Automated Pytest Tests |      26 |
| Scenario Pass Rate     |   10/10 |
| Assertion Pass Rate    | 103/103 |

Evaluation reports and supporting materials are maintained in the `docs/` directory.

These results describe the project's recorded test runs, not a guarantee of production reliability.

---

## Current Limitations

The project is a functional prototype and demonstration of multi-agent service orchestration.

- Wallet transactions are simulated; no real payment gateway is connected.
- Login uses demo customer selection rather than production authentication.
- The optional Groq integration is disabled by default.
- Intent recognition primarily relies on deterministic rules and patterns.
- The LLM fallback is not evaluated against a live model in the recorded evaluation.
- Policy answers are extracted from the FAQ rather than generated freely.
- Availability data is limited to the supplied demonstration dataset.
- The application targets a single backend server; in-memory sessions are not designed for horizontal scaling.
- SQLite requires persistent storage configuration on Railway to retain data across service replacement or redeployment.

## Future Roadmap

Potential areas for further development include:

- Production authentication and authorization.
- Integration with real payment gateways.
- Scalable persistent database infrastructure.
- Improved multilingual natural language understanding.
- Real-time service provider integrations.
- Distributed session management.
- Expanded evaluation datasets and monitoring.
- Production-grade observability and alerting.

## AI Development Disclosure

AI coding assistance was used during development for code, interface, and documentation support. The project author reviewed the implementation.

The runtime architecture is rule-based first. The optional Groq integration is used for unknown-intent classification and is disabled by default. The system uses synthetic Sahulat demonstration data.

---

## Author & Repository

**Author:** Rohama789-blip

**GitHub Repository:**
[https://github.com/Rohama789-blip/Sahulat_Concierge](https://github.com/Rohama789-blip/Sahulat_Concierge)

**Live Application:**
[https://sahulat-concierge-rk.vercel.app/](https://sahulat-concierge-rk.vercel.app/)

---

\<p align="center">
&#x20; \<strong>Sahulat AI Concierge\</strong>\<br>
&#x20; Making everyday services simpler through conversational AI.
\</p>
