# Sahulat  Concierge 

**An AI-powered concierge assistant designed to simplify customer service through intelligent, multilingual conversations.**

Sahulat AI Concierge helps users interact with a conversational assistant to get assistance with services, bookings, and customer requests through a simple web interface.

## ✨ Features

- **AI-Powered Conversations** – Understands user requests and generates helpful responses.
- **Multilingual Support** – Supports English, Urdu, and Roman Urdu interactions.
- **Smart Request Handling** – Uses an orchestration layer to process customer requests.
- **Booking Management** – Handles booking-related workflows and customer actions.
- **Customer Sessions** – Maintains conversation sessions and chat history.
- **SQLite Database** – Stores application data and conversation records.
- **Activity Logs** – Provides visibility into application activity and execution traces.
- **Safety Guardrails** – Includes privacy protection, PII redaction, and action validation.
- **Offline Mode** – Can operate using rule-based responses without an external LLM API.
- **Optional Groq Integration** – Supports an external LLM provider for enhanced responses.

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Flask | Backend web framework |
| SQLite | Database |
| Groq API | Optional LLM integration |
| HTML / CSS / JavaScript | Frontend interface |
| Pytest | Automated testing |
| Git & GitHub | Version control |

## 🏗️ Project Architecture

```text
SahulatAI_Concierge/
│
├── app.py
├── concierge/
│   ├── config.py
│   ├── db.py
│   ├── data/
│   └── orchestrator.py
│
├── templates/
├── static/
├── tests/
├── data/
│
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

*Note: The directory structure above represents the main application components; additional files may exist in the repository.*

## 🚀 Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/Rohama789-blip/SahulatAI_Concierge.git
```

### 2. Navigate to the Project

```bash
cd SahulatAI_Concierge
```

If the project contains a nested application directory, navigate into that directory before running the following commands.

### 3. Create a Virtual Environment

**Windows:**

```bash
python -m venv venv
venv\Scripts\activate
```

**Linux / macOS:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Configure Environment Variables

Create a `.env` file in the project root:

```env
LLM_PROVIDER=none
GROQ_API_KEY=
LLM_MODEL=llama-3.1-8b-instant
SESSION_SPEND_LIMIT_PKR=15000
SAHULAT_SECRET=change-me
```

For optional Groq integration:

```env
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key
LLM_MODEL=llama-3.1-8b-instant
```

Keep your API keys and secret values private. Never commit your real `.env` file to GitHub.

### 6. Run the Application

```bash
python app.py
```

Open your browser:

```text
http://127.0.0.1:5000
```

## 🧪 Run Tests

Run the automated test suite:

```bash
python -m pytest -v
```

The project test suite has previously completed successfully with **16 passing tests**.

## 🔐 Security

- PII redaction for sensitive customer information.
- Guardrails for safer request handling.
- Validation of booking and other sensitive actions.
- Environment-based configuration for API credentials.
- Customer session isolation.

## ☁️ Deployment

The application uses Flask and can be prepared for deployment on cloud hosting platforms such as Vercel.

Deployment requires platform-compatible configuration and an appropriate persistent database solution. Local SQLite storage should not be treated as permanent storage in a serverless deployment.

## 🎯 Project Goal

The goal of Sahulat AI Concierge is to make customer assistance more accessible, efficient, and user-friendly through AI-powered conversations and automated service workflows.


⭐ If you find this project interesting, consider giving it a star on GitHub.

**Built with Python, Flask, and AI.**
