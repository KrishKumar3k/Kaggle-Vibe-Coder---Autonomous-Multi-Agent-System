import os
import json
from datetime import datetime
from typing import List, Dict

class AntigravityVisualizer:
    """
    Generates visual representations of agent workflows for Antigravity IDE
    and updates session files for web UI dashboard visualization.
    """
    
    def __init__(self, session_id: str = "current"):
        self.session_id = session_id
        self.session_file = f"logs/session_{session_id}.json"
        os.makedirs("logs", exist_ok=True)
        
        self.session_data = {
            "agents": [],
            "tool_calls": [],
            "decisions": [],
            "timeline": [],
            "status": "idle"
        }
        self.load_session()
        
    def load_session(self):
        """Load session data from disk if it exists, otherwise write initial state."""
        if os.path.exists(self.session_file):
            try:
                with open(self.session_file, "r") as f:
                    self.session_data = json.load(f)
            except Exception:
                pass
        else:
            self.save_session()
            
    def save_session(self):
        """Save session data to disk."""
        try:
            with open(self.session_file, "w") as f:
                json.dump(self.session_data, f, indent=2)
            # Also save a symbolic link or static file for current session dashboard reads
            with open("logs/session_current.json", "w") as f:
                json.dump(self.session_data, f, indent=2)
        except Exception as e:
            print(f"Error saving visualizer session: {e}")
            
    def set_status(self, status: str):
        """Set execution status (running, completed, failed, idle)."""
        self.session_data["status"] = status
        self.save_session()
        
    def log_agent_decision(self, agent_name: str, decision: str, context: dict):
        """Log agent decisions for visualization."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "agent": agent_name,
            "decision": decision,
            "context": context
        }
        self.session_data["decisions"].append(entry)
        self.session_data["timeline"].append({
            "timestamp": entry["timestamp"],
            "type": "decision",
            "agent": agent_name,
            "message": f"Decision: {decision}"
        })
        
        # Add to agents set if not present
        if agent_name not in self.session_data["agents"]:
            self.session_data["agents"].append(agent_name)
            
        self.save_session()
        
        # Output in Antigravity-compatible format
        print(f"[ANTIGRAVITY] AGENT: {agent_name} | DECISION: {decision}")
        
    def log_tool_call(self, tool_name: str, args: dict, result: dict):
        """Log tool calls for visualization."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "tool": tool_name,
            "arguments": args,
            "result": result
        }
        self.session_data["tool_calls"].append(entry)
        self.session_data["timeline"].append({
            "timestamp": entry["timestamp"],
            "type": "tool_call",
            "tool": tool_name,
            "message": f"Invocated tool '{tool_name}' with args {json.dumps(args)}"
        })
        self.save_session()
        
        # Output in Antigravity-compatible format
        print(f"[ANTIGRAVITY] TOOL: {tool_name} | ARGS: {json.dumps(args)}")
        
    def generate_workflow_graph(self) -> dict:
        """
        Generate a visual graph of the agent workflow.
        Returns a dictionary of nodes and edges.
        """
        graph = {
            "nodes": [],
            "edges": []
        }
        
        # Predefined agent steps
        steps = [
            {"id": "data_agent", "label": "Data Agent (EDA & Features)", "type": "agent"},
            {"id": "model_agent", "label": "Model Agent (Train & Evaluation)", "type": "agent"},
            {"id": "submit_agent", "label": "Submit Agent (Format & Submission)", "type": "agent"}
        ]
        
        for step in steps:
            # Check if this agent has decisions logged to color it active
            active = any(d["agent"] == step["id"] for d in self.session_data["decisions"])
            graph["nodes"].append({
                "id": step["id"],
                "label": step["label"],
                "type": step["type"],
                "status": "completed" if active else "pending"
            })
            
        # Draw linear edges
        graph["edges"].append({"source": "data_agent", "target": "model_agent", "label": "Processed Data"})
        graph["edges"].append({"source": "model_agent", "target": "submit_agent", "label": "Predictions"})
        
        # Dynamic tool/decision nodes
        for idx, decision in enumerate(self.session_data["decisions"]):
            node_id = f"dec_{idx}"
            graph["nodes"].append({
                "id": node_id,
                "label": f"Decision: {decision['decision'][:40]}...",
                "type": "decision",
                "agent": decision["agent"]
            })
            graph["edges"].append({
                "source": decision["agent"],
                "target": node_id,
                "label": "Decided"
            })
            
        for idx, tool in enumerate(self.session_data["tool_calls"]):
            node_id = f"tool_{idx}"
            graph["nodes"].append({
                "id": node_id,
                "label": f"Tool: {tool['tool']}",
                "type": "tool",
                "status": "success" if tool.get("result", {}).get("success", True) else "failed"
            })
            # Link tool to the agent that called it (heuristic lookup or generic connector)
            # Find the active agent during this tool call
            calling_agent = "data_agent"
            if "submit" in tool["tool"].lower() or "generate" in tool["tool"].lower():
                calling_agent = "submit_agent"
            elif "train" in tool["tool"].lower() or "rf" in tool["tool"].lower() or "xgboost" in tool["tool"].lower():
                calling_agent = "model_agent"
                
            graph["edges"].append({
                "source": calling_agent,
                "target": node_id,
                "label": "Call"
            })
            
        return graph
        
    def reset(self):
        """Reset the session data."""
        self.session_data = {
            "agents": [],
            "tool_calls": [],
            "decisions": [],
            "timeline": [],
            "status": "idle"
        }
        self.save_session()
        
    def render_in_antigravity(self):
        """Render the workflow representation in stdout."""
        graph = self.generate_workflow_graph()
        print("\n=== AGENT WORKFLOW VISUALIZATION ===\n")
        print("NODES:")
        for node in graph["nodes"]:
            print(f"  - [{node['type'].upper()}] {node['id']}: {node['label']}")
        print("\nEDGES:")
        for edge in graph["edges"]:
            print(f"  - {edge['source']} -> {edge['target']} ({edge['label']})")
        print("\n=== END VISUALIZATION ===\n")
        return graph
