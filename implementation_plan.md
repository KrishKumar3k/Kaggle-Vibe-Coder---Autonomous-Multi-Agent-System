# Kaggle Vibe Coder: Implementation Plan

Kaggle Vibe Coder is an autonomous multi-agent system designed to solve Kaggle competitions end-to-end. It implements a sequential agent workflow (Data Agent → Model Agent → Submit Agent) orchestrated by a root Orchestrator. The system communicates via Model Context Protocol (MCP) servers, features an active Security Manager, and includes a premium visual dashboard with real-time tracking and audit logging.

## User Review Required

> [!IMPORTANT]
> **Kaggle Credentials & API Keys:** The Kaggle API requires `KAGGLE_USERNAME` and `KAGGLE_KEY` env variables or a `~/.kaggle/kaggle.json` config file. We will implement a robust mock mode so the entire system can be fully demonstrated and tested end-to-end (e.g. using a mock competition like Titanic with local datasets) even if the user does not have Kaggle credentials configured.
>
> **google-adk Framework:** Since the `google-adk` package is not pre-installed in the environment, we will add a fallback mechanism. If `google-adk` is not available after installation, the system will use a local implementation of `google.adk` (matching the required class interfaces for `Agent` and `SequentialAgent`) to ensure code executes without issues.

## Open Questions

> [!NOTE]
> 1. **Default Competition for Testing:** Should we use the **Titanic - Machine Learning from Disaster** competition as the default target for the demo? We can include local mock data for Titanic in case the Kaggle CLI is not authenticated.
> 2. **Environment/Dependencies:** Are you okay with us setting up a python virtual environment (`.venv`) to isolate all the dependencies like `fastapi`, `uvicorn`, `cryptography`, `mcp`, `pandas`, `xgboost`, `scikit-learn`?

## Proposed Changes

We will create the directory structure and files as outlined below:

---

### 1. Foundation & Dependencies

#### [NEW] [requirements.txt](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/requirements.txt)
Lists all Python dependencies including `fastapi`, `uvicorn`, `cryptography`, `pandas`, `scikit-learn`, `xgboost`, `mcp`, `python-dotenv`, and `google-adk` (if available, otherwise we write a fallback).

#### [NEW] [.env](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/.env)
Contains environment variables: `KAGGLE_USERNAME`, `KAGGLE_KEY`, `ENCRYPTION_KEY`, and a `MOCK_MODE=True` flag for easy out-of-the-box local testing.

#### [NEW] [.gitignore](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/.gitignore)
Ignores `.env`, `__pycache__`, downloaded data zip files, saved model pkl files, and standard virtual environment files.

---

### 2. MCP Server Layer

#### [NEW] [kaggle_mcp.py](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/mcp_server/kaggle_mcp.py)
Implements the Kaggle MCP server. Exposes tools:
- `download_competition`
- `submit_to_kaggle`
- `check_leaderboard`
Includes mock fallbacks if Kaggle API keys are invalid.

#### [NEW] [ml_mcp.py](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/mcp_server/ml_mcp.py)
Implements the ML MCP server. Exposes tools:
- `train_xgboost`
- `train_random_forest`
- `hyperparameter_tune`
Automatically falls back to basic classifier/regressor training if advanced libraries are missing.

---

### 3. Agent Framework & ADK Implementation

#### [NEW] [fallback_adk.py](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/agents/fallback_adk.py)
Provides a lightweight local fallback implementation of `google.adk` (`Agent` and `SequentialAgent` classes) to ensure imports pass and execution flows seamlessly if the external library installation fails.

#### [NEW] [data_agent.py](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/agents/data_agent.py)
Manages the data stage:
- Downloads competition files.
- Generates EDA summary metrics (stats, shape, null counts).
- Performs categorical encoding and missing value imputation, writing the processed datasets to `data/processed_train.csv` and `data/processed_test.csv`.

#### [NEW] [model_agent.py](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/agents/model_agent.py)
Manages the training/modeling stage:
- Orchestrates training XGBoost/Random Forest.
- Conducts simple hyperparameter validation.
- Evaluates test accuracy/validation metrics, selecting and saving the best model object.

#### [NEW] [submit_agent.py](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/agents/submit_agent.py)
Manages the submission stage:
- Formats predicted target outputs into a valid CSV format matching Titanic sample structure.
- Submits results to Kaggle via the Kaggle MCP tool.

#### [NEW] [orchestrator.py](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/agents/orchestrator.py)
Orchestrates the sequential flow (Data Agent → Model Agent → Submit Agent) while managing global state variables and handles fallback paths in case of errors.

---

### 4. Security & Audit Logging

#### [NEW] [security_manager.py](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/security/security_manager.py)
Validates credential configurations, executes Fernet encryption/decryption on sensitive inputs, handles file permissions, and appends actions to `logs/audit.json`. Includes input sanitization to guard against command injection attacks.

---

### 5. Visualization & Dashboard UI

#### [NEW] [antigravity_visualizer.py](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/visualization/antigravity_visualizer.py)
Logs decisions and tool calls. Saves current runs to a JSON workflow trace so they can be rendered dynamically in the web UI.

#### [NEW] [index.html](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/frontend/index.html)
A premium dashboard using a dark slate theme, responsive layout, CSS micro-animations, glassmorphism card styling, interactive controls, and visual node representations of agent execution stages.

#### [NEW] [main.py](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/main.py)
Application entry point. Hosts the FastAPI endpoints (handling dashboard stats, running the agent workflow asynchronously, reading audit logs) and starts the dashboard web server.

---

### 6. Deployment & Configuration

#### [NEW] [Dockerfile](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/Dockerfile)
Builds a Python environment with Kaggle CLI, copy requirements, and run the main entry point.

#### [NEW] [docker-compose.yml](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/docker-compose.yml)
Runs API and volume mounts for logs, data, and models.

#### [NEW] [deploy.py](file:///c:/Users/kumar/Documents/kaggle%20assignment/Kaggle%20Vibe%20Coder/deploy.py)
Provides deployment diagnostics and helper utilities.

---

## Verification Plan

### Automated Tests & Checks
- Run dry-runs of each MCP server to verify schema listings.
- Run a full pipeline execution run using `--competition titanic` (in both Mock Mode and Real Mode).
- Verify outputs exist in `logs/audit.json`, `data/`, and `models/`.

### Manual Verification
- Start FastAPI with `python main.py` and open `http://localhost:8000`.
- Verify the premium UI layout works: displays active state updates, interactive runs, node execution tree, and logs.
