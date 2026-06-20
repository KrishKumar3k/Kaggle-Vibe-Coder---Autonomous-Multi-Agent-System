# 🚀 Kaggle Vibe Coder

Kaggle Vibe Coder is an autonomous end-to-end multi-agent system designed to solve Kaggle competitions End-to-End. By orchestrating specialized agents through Google's Agent Development Kit (ADK), it automates data downloading, exploratory data analysis (EDA), feature engineering, ensemble model training, hyperparameter tuning, model evaluation, and final submissions.

---

## 📐 Architecture

The orchestrator operates as a sequential workflow, managing state transfers and audits across three sub-agents:

```
[Orchestrator Agent]
       │
       ▼ (1. Download, EDA, Features)
[Data Agent] ──► Reads train.csv/test.csv ──► Generates processed_train.csv
       │
       ▼ (2. Train Ensemble & Tuning)
[Model Agent] ──► XGBoost & Random Forest ──► Evaluates best candidate model
       │
       ▼ (3. Generate Predictions & Upload)
[Submit Agent] ──► Formats submission.csv ──► Submits via Kaggle API
```

---

## 🔌 Core Concepts Demonstrated

1. **Multi-Agent System (ADK):** Sequential pipeline orchestrating specialized `DataAgent`, `ModelAgent`, and `SubmitAgent`.
2. **Model Context Protocol (MCP) Servers:** Decoupled `kaggle_mcp` and `ml_mcp` servers exposing Kaggle operations and Machine Learning algorithms as standard tool calls.
3. **Antigravity Visualization:** Built-in `AntigravityVisualizer` outputs agent execution traces to the IDE console and feeds the dashboard.
4. **Security Manager:** Active security checking (API keys, file permissions, Fernet encryption of inputs, input sanitization against shell command injection, and audit logging to `logs/audit.json`).
5. **Web Dashboard Dashboard:** Responsive glassmorphic dark-theme UI visualizing agent pipelines, logs, metrics, and audits in real time.
6. **Deployability:** Ready-made container configuration (`Dockerfile`, `docker-compose.yml`, and `deploy.py`).

---

## ⚡ Quick Start

### 1. Prerequisites & Setup
Make sure Python 3.11+ is installed. Clone the repository and run:

```bash
# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # UNIX

# Install dependencies
pip install -r requirements.txt
```

### 2. Credentials Configuration
Create a `.env` file in the root directory (a pre-populated mock one is already created):
```env
KAGGLE_USERNAME=your_kaggle_username
KAGGLE_KEY=your_kaggle_api_key
ENCRYPTION_KEY=your_fernet_encryption_key
MOCK_MODE=True  # Set to False to run real Kaggle CLI submissions
```

### 3. Run the Dashboard
Start the FastAPI server:
```bash
python main.py
```
Open **[http://localhost:8000](http://localhost:8000)** in your web browser. Type `titanic` in the Workbench input and click **Run Autonomous Agents** to watch the agents execute the ML workflow in real time!

### 4. Run via CLI
To trigger the agent pipeline directly in your terminal:
```bash
python main.py --competition titanic
```

---

## 🐳 Containerized Deployment

Run the system in a Docker container using Docker Compose:
```bash
docker-compose up -d --build
```
Access the dashboard at **http://localhost:8000**.
To deploy to Google Cloud Run:
```bash
python deploy.py
```
This script validates your setup and prints the deployment commands for GCP Cloud Run.
