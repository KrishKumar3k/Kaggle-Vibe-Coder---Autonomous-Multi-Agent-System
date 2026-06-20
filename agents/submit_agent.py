import os
import pandas as pd
from google.adk import Agent
from mcp_server.kaggle_mcp import KaggleMCP
from visualization.antigravity_visualizer import AntigravityVisualizer

class SubmitAgent(Agent):
    """Responsible for generating submission and submitting to Kaggle."""
    
    def __init__(self, visualizer: AntigravityVisualizer = None):
        super().__init__(
            name="submit_agent",
            description="Generates submission CSV and submits to Kaggle",
            tools=[self.generate_submission, self.submit_to_kaggle]
        )
        self.kaggle = KaggleMCP()
        self.visualizer = visualizer or AntigravityVisualizer()
        
    async def run(self, state: dict) -> dict:
        """Run the Submit Agent pipeline step."""
        self.visualizer.log_agent_decision(
            self.name, 
            "Initiating Submit Step: Generating CSV and uploading to Kaggle", 
            {"predictions_count": len(state.get("predictions", {}))}
        )
        
        predictions = state["predictions"]
        competition = state["competition"]
        
        # Step 1: Generate submission file
        sub_path = await self.generate_submission(predictions, competition)
        state["submission_path"] = sub_path
        
        # Step 2: Submit to Kaggle
        sub_res = await self.submit_to_kaggle(sub_path, competition)
        state["submission_results"] = sub_res
        
        return state
        
    async def generate_submission(self, predictions: dict, competition: str) -> str:
        """Generate submission CSV in the required format."""
        self.visualizer.log_agent_decision(
            self.name, 
            f"Generating submission CSV for competition: {competition}", 
            {"predictions_count": len(predictions)}
        )
        
        try:
            os.makedirs("data", exist_ok=True)
            sub_path = f"data/submission_{competition}.csv"
            
            # Format predictions into DataFrame
            # Column headers: PassengerId, Survived
            data = []
            for pid, pred in predictions.items():
                data.append({
                    "PassengerId": int(pid),
                    "Survived": int(pred)
                })
                
            df = pd.DataFrame(data)
            df.to_csv(sub_path, index=False)
            
            self.visualizer.log_tool_call(
                "submit_agent.generate_submission", 
                {"competition": competition, "count": len(predictions)}, 
                {"success": True, "submission_path": sub_path}
            )
            return sub_path
        except Exception as e:
            err_res = {"success": False, "error": str(e)}
            self.visualizer.log_tool_call("submit_agent.generate_submission", {}, err_res)
            raise e
            
    async def submit_to_kaggle(self, submission_path: str, competition: str) -> dict:
        """Submit to Kaggle via MCP."""
        self.visualizer.log_agent_decision(
            self.name, 
            f"Uploading submission file {submission_path} to Kaggle", 
            {"submission_path": submission_path, "competition": competition}
        )
        
        res = await self.kaggle.submit(submission_path, competition, "Auto-submitted by Kaggle Vibe Coder")
        self.visualizer.log_tool_call(
            "kaggle.submit", 
            {"file_path": submission_path, "competition": competition}, 
            res
        )
        return res
