import os
from google.adk import Agent, SequentialAgent
from agents.data_agent import DataAgent
from agents.model_agent import ModelAgent
from agents.submit_agent import SubmitAgent
from security.security_manager import SecurityManager, SecurityError
from visualization.antigravity_visualizer import AntigravityVisualizer

class OrchestratorAgent:
    """Main orchestrator that manages the entire Kaggle competition workflow."""
    
    def __init__(self, visualizer: AntigravityVisualizer = None):
        self.visualizer = visualizer or AntigravityVisualizer()
        self.security = SecurityManager()
        
        # Instantiate sub-agents with the same shared visualizer
        self.data_agent = DataAgent(visualizer=self.visualizer)
        self.model_agent = ModelAgent(visualizer=self.visualizer)
        self.submit_agent = SubmitAgent(visualizer=self.visualizer)
        
        # Sequential workflow: Data -> Model -> Submit
        self.workflow = SequentialAgent(
            name="kaggle_orchestrator",
            description="Orchestrates end-to-end Kaggle competition solving",
            agents=[
                self.data_agent,
                self.model_agent,
                self.submit_agent
            ]
        )
        
    async def run(self, competition_url: str) -> dict:
        """Execute the full pipeline for a given competition."""
        # Reset visualizer state for a new run
        self.visualizer.reset()
        self.visualizer.set_status("running")
        
        # 1. Security Input Sanitization
        sanitized_url = self.security.sanitize_input(competition_url)
        self.visualizer.log_agent_decision(
            "orchestrator", 
            f"Starting end-to-end workflow for competition: {sanitized_url}", 
            {"raw_input": competition_url, "sanitized_input": sanitized_url}
        )
        self.security.log_audit("workflow_start", {"competition_url": sanitized_url})
        
        # 2. Validate API credentials
        mock_mode = os.getenv("MOCK_MODE", "True").lower() == "true"
        try:
            self.security.validate_api_keys(mock_mode=mock_mode)
            self.visualizer.log_agent_decision(
                "orchestrator", 
                "Security validation passed successfully.", 
                {"mock_mode": mock_mode}
            )
        except SecurityError as e:
            self.visualizer.log_agent_decision("orchestrator", f"Security Validation Failed: {str(e)}", {})
            self.security.log_audit("security_failure", {"error": str(e)})
            self.visualizer.set_status("failed")
            return {"success": False, "error": f"Security validation failed: {str(e)}"}
            
        # 3. Run sequential pipeline
        state = {
            "competition_url": sanitized_url,
            "mock_mode": mock_mode
        }
        
        try:
            final_state = await self.workflow.run(state)
            self.visualizer.log_agent_decision(
                "orchestrator", 
                "Workflow completed successfully!", 
                {"accuracy": final_state.get("best_accuracy")}
            )
            self.security.log_audit("workflow_success", {
                "competition": final_state.get("competition"),
                "accuracy": final_state.get("best_accuracy"),
                "submission_path": final_state.get("submission_path")
            })
            self.visualizer.set_status("completed")
            final_state["success"] = True
            return final_state
        except Exception as e:
            self.visualizer.log_agent_decision("orchestrator", f"Workflow execution crashed: {str(e)}", {})
            self.security.log_audit("workflow_crash", {"error": str(e)})
            self.visualizer.set_status("failed")
            return {"success": False, "error": f"Workflow failed: {str(e)}"}
