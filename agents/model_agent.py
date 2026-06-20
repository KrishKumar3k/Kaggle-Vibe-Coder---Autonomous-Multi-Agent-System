import os
import joblib
import pandas as pd
from google.adk import Agent
from mcp_server.ml_mcp import MLMCP
from visualization.antigravity_visualizer import AntigravityVisualizer

class ModelAgent(Agent):
    """Responsible for training, tuning, and evaluating models."""
    
    def __init__(self, visualizer: AntigravityVisualizer = None):
        super().__init__(
            name="model_agent",
            description="Trains multiple models, tunes hyperparameters, selects best",
            tools=[self.train_models, self.tune_hyperparameters, self.evaluate]
        )
        self.ml = MLMCP()
        self.visualizer = visualizer or AntigravityVisualizer()
        
    async def run(self, state: dict) -> dict:
        """Run the Model Agent pipeline step."""
        self.visualizer.log_agent_decision(
            self.name, 
            "Initiating Model Step: Ensemble Training and Evaluation", 
            {"processed_data_path": state.get("processed_data_path")}
        )
        
        processed_data = state["processed_data_path"]
        
        # Step 1: Train multiple models
        train_results = await self.train_models(processed_data)
        state["model_training_results"] = train_results
        
        # Step 2: Tuning (optional, run on Random Forest)
        tune_results = await self.tune_hyperparameters("random_forest", processed_data)
        state["tuning_results"] = tune_results
        
        # Step 3: Evaluate and Select Best
        best_results = await self.evaluate(train_results, state.get("test_path"))
        state["best_model_path"] = best_results.get("model_path")
        state["best_model_type"] = best_results.get("model_type")
        state["best_accuracy"] = best_results.get("accuracy")
        state["predictions"] = best_results.get("predictions") # Dict or list of predictions
        
        return state
        
    async def train_models(self, processed_data: str) -> dict:
        """Train multiple models (XGBoost/GradientBoosting, Random Forest) via MLMCP."""
        self.visualizer.log_agent_decision(
            self.name, 
            f"Training models on processed data: {processed_data}", 
            {"data_path": processed_data}
        )
        
        results = await self.ml.train_ensemble(processed_data)
        self.visualizer.log_tool_call("ml.train_ensemble", {"data_path": processed_data}, results)
        return results
        
    async def tune_hyperparameters(self, model_type: str, data: str) -> dict:
        """Perform hyperparameter tuning via MLMCP."""
        self.visualizer.log_agent_decision(
            self.name, 
            f"Tuning hyperparameters for model: {model_type}", 
            {"model_type": model_type, "data_path": data}
        )
        
        args = {
            "model_type": model_type,
            "data_path": data,
            "target_column": "Survived"
        }
        res = await self.ml.hyperopt(args)
        self.visualizer.log_tool_call("ml.hyperparameter_tune", args, res)
        return res
        
    async def evaluate(self, models: dict, test_data_path: str = None) -> dict:
        """Evaluate all models, select the best, and generate predictions on test data."""
        self.visualizer.log_agent_decision(
            self.name, 
            "Evaluating models to determine the best performing candidate.", 
            {"models": models, "test_data_path": test_data_path}
        )
        
        try:
            # Find best model based on accuracy
            best_model_key = None
            best_score = -1.0
            best_model_path = None
            
            for m_key, m_info in models.items():
                if m_info.get("success", False):
                    acc = m_info.get("accuracy", 0.0)
                    if acc > best_score:
                        best_score = acc
                        best_model_key = m_key
                        best_model_path = m_info.get("model_path")
            
            if not best_model_key:
                raise ValueError("No models trained successfully.")
                
            eval_res = {
                "model_type": best_model_key,
                "model_path": best_model_path,
                "accuracy": best_score,
                "predictions": {}
            }
            
            # Predict on test data if provided
            processed_test_path = "data/processed_test.csv"
            if processed_test_path and os.path.exists(processed_test_path):
                # Load test set
                test_df = pd.read_csv(processed_test_path)
                
                # Split features and PassengerId
                pids = test_df["PassengerId"].tolist()
                X_test = test_df.drop(columns=["PassengerId"])
                
                # Load selected model
                model = joblib.load(best_model_path)
                preds = model.predict(X_test)
                
                # Zip into dict of PassengerId -> Prediction
                eval_res["predictions"] = {str(pid): int(pred) for pid, pred in zip(pids, preds)}
                
            self.visualizer.log_tool_call(
                "model_agent.evaluate", 
                {"best_model": best_model_key, "accuracy": best_score}, 
                {"success": True, "predictions_count": len(eval_res["predictions"])}
            )
            return eval_res
        except Exception as e:
            err_res = {"success": False, "error": str(e)}
            self.visualizer.log_tool_call("model_agent.evaluate", {}, err_res)
            raise e
