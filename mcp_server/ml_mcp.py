import os
import json
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GridSearchCV
import joblib
from mcp.server import Server, NotificationOptions
from mcp.server.models import InitializationOptions
import mcp.server.stdio
import mcp.types as types

# Try to import xgboost; fall back to GradientBoostingClassifier if missing
try:
    import xgboost as xgb
    XGB_AVAILABLE = True
except ImportError:
    from sklearn.ensemble import GradientBoostingClassifier
    XGB_AVAILABLE = False

class MLMCP:
    """MCP Server and Python interface for ML operations."""
    
    def __init__(self):
        self.server = Server("ml-mcp")
        self.setup_tools()
        os.makedirs("models", exist_ok=True)
        
    def setup_tools(self):
        @self.server.list_tools()
        async def handle_list_tools() -> list[types.Tool]:
            return [
                types.Tool(
                    name="train_xgboost",
                    description="Train an XGBoost model on processed data",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "data_path": {"type": "string"},
                            "target_column": {"type": "string"},
                            "params": {"type": "object"}
                        },
                        "required": ["data_path", "target_column"]
                    }
                ),
                types.Tool(
                    name="train_random_forest",
                    description="Train a Random Forest model",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "data_path": {"type": "string"},
                            "target_column": {"type": "string"},
                            "n_estimators": {"type": "integer"}
                        },
                        "required": ["data_path", "target_column"]
                    }
                ),
                types.Tool(
                    name="hyperparameter_tune",
                    description="Perform hyperparameter tuning",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "model_type": {"type": "string"},
                            "data_path": {"type": "string"},
                            "target_column": {"type": "string"}
                        },
                        "required": ["model_type", "data_path", "target_column"]
                    }
                )
            ]
            
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
            if name == "train_xgboost":
                result = await self.train_xgboost(arguments)
            elif name == "train_random_forest":
                result = await self.train_rf(arguments)
            elif name == "hyperparameter_tune":
                result = await self.hyperopt(arguments)
            else:
                result = {"success": False, "error": f"Unknown tool: {name}"}
                
            return [types.TextContent(type="text", text=json.dumps(result))]
            
    async def train_xgboost(self, args: dict) -> dict:
        """Train XGBoost model (or GradientBoosting fallback if xgboost is not available)."""
        try:
            df = pd.read_csv(args["data_path"])
            X = df.drop(columns=[args["target_column"]])
            y = df[args["target_column"]]
            
            # Split features and target
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
            
            params = args.get("params", {})
            max_depth = int(params.get("max_depth", 4))
            n_estimators = int(params.get("n_estimators", 150))
            learning_rate = float(params.get("learning_rate", 0.05))
            
            if XGB_AVAILABLE:
                model = xgb.XGBClassifier(
                    max_depth=max_depth,
                    n_estimators=n_estimators,
                    learning_rate=learning_rate,
                    subsample=0.8,
                    colsample_bytree=0.8,
                    random_state=42
                )
                model_name = "xgboost"
            else:
                # Fallback to sklearn GradientBoosting
                model = GradientBoostingClassifier(
                    max_depth=max_depth,
                    learning_rate=learning_rate,
                    n_estimators=n_estimators,
                    subsample=0.8,
                    random_state=42
                )
                model_name = "gradient_boosting"
                
            model.fit(X_train, y_train)
            accuracy = float(model.score(X_test, y_test))
            
            # Save model
            model_path = f"models/{model_name}_model.pkl"
            joblib.dump(model, model_path)
            
            return {
                "success": True,
                "model_type": model_name,
                "accuracy": accuracy,
                "model_path": os.path.abspath(model_path)
            }
        except Exception as e:
            return {"success": False, "error": f"Failed to train model: {str(e)}"}
            
    async def train_rf(self, args: dict) -> dict:
        """Train Random Forest model."""
        try:
            df = pd.read_csv(args["data_path"])
            X = df.drop(columns=[args["target_column"]])
            y = df[args["target_column"]]
            
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
            
            n_estimators = int(args.get("n_estimators", 150))
            model = RandomForestClassifier(
                n_estimators=n_estimators, 
                max_depth=6, 
                min_samples_split=4, 
                min_samples_leaf=2, 
                max_features='sqrt',
                random_state=42
            )
            model.fit(X_train, y_train)
            
            accuracy = float(model.score(X_test, y_test))
            
            # Save model
            model_path = "models/rf_model.pkl"
            joblib.dump(model, model_path)
            
            return {
                "success": True,
                "model_type": "random_forest",
                "accuracy": accuracy,
                "model_path": os.path.abspath(model_path)
            }
        except Exception as e:
            return {"success": False, "error": f"Failed to train Random Forest: {str(e)}"}
            
    async def hyperopt(self, args: dict) -> dict:
        """Perform simple grid search hyperparameter tuning."""
        try:
            model_type = args["model_type"]
            data_path = args["data_path"]
            target_column = args["target_column"]
            
            df = pd.read_csv(data_path)
            X = df.drop(columns=[target_column])
            y = df[target_column]
            
            if model_type.lower() == "random_forest":
                rf = RandomForestClassifier(random_state=42)
                param_grid = {
                    "n_estimators": [100, 150],
                    "max_depth": [5, 6, 7]
                }
                grid = GridSearchCV(rf, param_grid, cv=3)
                grid.fit(X, y)
                return {
                    "success": True,
                    "best_params": grid.best_params_,
                    "best_score": float(grid.best_score_)
                }
            else: # xgboost / gradient boosting
                if XGB_AVAILABLE:
                    xgb_clf = xgb.XGBClassifier(random_state=42)
                    param_grid = {
                        "n_estimators": [100, 150],
                        "max_depth": [4, 5]
                    }
                    grid = GridSearchCV(xgb_clf, param_grid, cv=3)
                else:
                    gb = GradientBoostingClassifier(random_state=42)
                    param_grid = {
                        "n_estimators": [100, 150],
                        "max_depth": [4, 5]
                    }
                    grid = GridSearchCV(gb, param_grid, cv=3)
                    
                grid.fit(X, y)
                return {
                    "success": True,
                    "best_params": grid.best_params_,
                    "best_score": float(grid.best_score_)
                }
        except Exception as e:
            return {"success": False, "error": f"Failed to perform hyperopt: {str(e)}"}
            
    async def train_ensemble(self, processed_data: str) -> dict:
        """Auxiliary python helper to train both models and return ensemble score."""
        # Used by model agent train_models method
        rf_res = await self.train_rf({"data_path": processed_data, "target_column": "Survived", "n_estimators": 150})
        xgb_res = await self.train_xgboost({"data_path": processed_data, "target_column": "Survived", "params": {"max_depth": 4, "n_estimators": 150, "learning_rate": 0.05}})
        
        return {
            "random_forest": rf_res,
            "xgboost": xgb_res
        }
        
    async def run(self):
        """Run the MCP server in stdio mode."""
        async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="ml-mcp",
                    server_version="1.0.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={}
                    )
                )
            )
