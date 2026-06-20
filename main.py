import os
import argparse
import asyncio
import json
import uvicorn
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from agents.orchestrator import OrchestratorAgent
from visualization.antigravity_visualizer import AntigravityVisualizer

app = FastAPI(title="Kaggle Vibe Coder Dashboard")

# Ensure folders exist
os.makedirs("logs", exist_ok=True)
os.makedirs("frontend", exist_ok=True)
os.makedirs("data", exist_ok=True)
os.makedirs("models", exist_ok=True)

class RunRequest(BaseModel):
    competition: str = "titanic"

# Shared orchestrator run task tracker
current_task = {
    "status": "idle",
    "competition": None,
    "error": None,
    "accuracy": None,
    "best_model": None
}

async def run_pipeline_task(competition_url: str):
    global current_task
    current_task["status"] = "running"
    current_task["competition"] = competition_url
    current_task["error"] = None
    current_task["accuracy"] = None
    current_task["best_model"] = None
    
    try:
        visualizer = AntigravityVisualizer(session_id="current")
        orchestrator = OrchestratorAgent(visualizer=visualizer)
        result = await orchestrator.run(competition_url)
        
        if result.get("success", False):
            current_task["status"] = "completed"
            current_task["accuracy"] = result.get("best_accuracy")
            current_task["best_model"] = result.get("best_model_type")
        else:
            current_task["status"] = "failed"
            current_task["error"] = result.get("error", "Unknown pipeline error")
    except Exception as e:
        current_task["status"] = "failed"
        current_task["error"] = str(e)

@app.post("/api/run")
async def start_pipeline(req: RunRequest, background_tasks: BackgroundTasks):
    global current_task
    if current_task["status"] == "running":
        raise HTTPException(status_code=400, detail="Pipeline is already running")
        
    background_tasks.add_task(run_pipeline_task, req.competition)
    return {"message": "Pipeline started successfully", "status": "running"}

@app.get("/api/status")
async def get_status():
    global current_task
    session_file = "logs/session_current.json"
    session_data = {
        "agents": [],
        "tool_calls": [],
        "decisions": [],
        "timeline": [],
        "status": current_task["status"]
    }
    
    if os.path.exists(session_file):
        try:
            with open(session_file, "r") as f:
                disk_data = json.load(f)
                session_data.update(disk_data)
        except Exception:
            pass
            
    # Always synchronize status
    session_data["status"] = current_task["status"]
    return {
        "task": current_task,
        "session": session_data
    }

@app.get("/api/audit")
async def get_audit_logs():
    audit_file = "logs/audit.json"
    logs = []
    if os.path.exists(audit_file):
        try:
            with open(audit_file, "r") as f:
                for line in f:
                    if line.strip():
                        logs.append(json.loads(line.strip()))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to read audit log: {str(e)}")
    return logs

@app.get("/")
async def root():
    # Redirect to index.html
    return FileResponse("frontend/index.html")

# Serve frontend directory static files directly
app.mount("/static", StaticFiles(directory="frontend"), name="static")


# CLI Execution Block
async def run_cli(competition: str):
    print(f"\n[START] Starting Kaggle Vibe Coder CLI for competition: {competition}")
    visualizer = AntigravityVisualizer(session_id="cli")
    orchestrator = OrchestratorAgent(visualizer=visualizer)
    
    result = await orchestrator.run(competition)
    
    print("\n[SUMMARY] Execution Summary:")
    if result.get("success", False):
        print(f"[SUCCESS] Best Model: {result.get('best_model_type')} with Accuracy: {result.get('best_accuracy'):.4f}")
        print(f"[FILE] Submission file: {result.get('submission_path')}")
        print(f"[GRAPH] Visualizing session graph:")
        visualizer.render_in_antigravity()
    else:
        print(f"[FAILED] Failed: {result.get('error')}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Kaggle Vibe Coder End-to-End Orchestrator")
    parser.add_argument("--competition", type=str, help="Competition name or url (e.g. titanic)")
    parser.add_argument("--port", type=int, default=8000, help="Web Server Port")
    parser.add_argument("--host", type=str, default="127.0.0.1", help="Web Server Host")
    
    args = parser.parse_args()
    
    if args.competition:
        # CLI Mode
        asyncio.run(run_cli(args.competition))
    else:
        # Web Dashboard Mode
        print(f"[SERVER] Starting Web Dashboard Server at http://{args.host}:{args.port}")
        uvicorn.run(app, host=args.host, port=args.port)
