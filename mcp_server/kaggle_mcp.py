import os
import json
import subprocess
import pandas as pd
import numpy as np
from mcp.server import Server, NotificationOptions
from mcp.server.models import InitializationOptions
import mcp.server.stdio
import mcp.types as types

class KaggleMCP:
    """MCP Server and Python interface for Kaggle API integration."""
    
    def __init__(self, mock_mode: bool = None):
        self.server = Server("kaggle-mcp")
        if mock_mode is None:
            # Check environment
            self.mock_mode = os.getenv("MOCK_MODE", "True").lower() == "true"
        else:
            self.mock_mode = mock_mode
            
        self.setup_tools()
        
    def setup_tools(self):
        @self.server.list_tools()
        async def handle_list_tools() -> list[types.Tool]:
            return [
                types.Tool(
                    name="download_competition",
                    description="Download a Kaggle competition dataset",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "competition": {"type": "string"}
                        },
                        "required": ["competition"]
                    }
                ),
                types.Tool(
                    name="submit_to_kaggle",
                    description="Submit predictions to a Kaggle competition",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file_path": {"type": "string"},
                            "competition": {"type": "string"},
                            "message": {"type": "string"}
                        },
                        "required": ["file_path", "competition"]
                    }
                ),
                types.Tool(
                    name="check_leaderboard",
                    description="Check current leaderboard position",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "competition": {"type": "string"}
                        },
                        "required": ["competition"]
                    }
                )
            ]
            
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
            if name == "download_competition":
                result = await self.download_competition(arguments["competition"])
            elif name == "submit_to_kaggle":
                result = await self.submit(
                    arguments["file_path"], 
                    arguments["competition"], 
                    arguments.get("message", "Auto-submitted by Vibe Coder")
                )
            elif name == "check_leaderboard":
                result = await self.get_leaderboard(arguments["competition"])
            else:
                result = {"success": False, "error": f"Unknown tool: {name}"}
                
            return [types.TextContent(type="text", text=json.dumps(result))]
            
    async def download_competition(self, competition: str) -> dict:
        """Download competition data. Writes to data/ directory."""
        os.makedirs("data", exist_ok=True)
        
        if self.mock_mode or competition.lower() == "titanic":
            # Generate realistic mock Titanic data
            train_path = "data/train.csv"
            test_path = "data/test.csv"
            
            # Create training mock data
            np.random.seed(42)
            n_train = 500
            
            pclasses = np.random.choice([1, 2, 3], size=n_train, p=[0.2, 0.3, 0.5])
            sexes = np.random.choice(["male", "female"], size=n_train, p=[0.6, 0.4])
            ages = np.round(np.random.normal(30, 15, size=n_train)).clip(1, 80)
            cabins = [np.random.choice([np.nan, f"C{np.random.randint(10, 99)}"]) for _ in range(n_train)]
            
            # Calculate Survived with correlations (realistic Titanic rules)
            survived_probs = []
            for i in range(n_train):
                prob = 0.15
                if sexes[i] == "female":
                    prob += 0.50
                if pclasses[i] == 1:
                    prob += 0.20
                elif pclasses[i] == 2:
                    prob += 0.10
                if ages[i] < 12:
                    prob += 0.15
                if not pd.isna(cabins[i]):
                    prob += 0.10
                survived_probs.append(min(max(prob, 0.02), 0.98))
                
            survived = np.random.binomial(1, survived_probs)
            
            # Generate names with appropriate titles
            names = []
            for i in range(1, n_train + 1):
                if sexes[i-1] == "female":
                    title = np.random.choice(["Mrs.", "Miss."])
                else:
                    title = "Mr."
                names.append(f"Passenger, {title} {i}")
                
            train_data = {
                "PassengerId": np.arange(1, n_train + 1),
                "Survived": survived,
                "Pclass": pclasses,
                "Name": names,
                "Sex": sexes,
                "Age": ages,
                "SibSp": np.random.choice([0, 1, 2, 3], size=n_train, p=[0.7, 0.2, 0.08, 0.02]),
                "Parch": np.random.choice([0, 1, 2], size=n_train, p=[0.8, 0.15, 0.05]),
                "Ticket": [f"PC {np.random.randint(10000, 99999)}" for _ in range(n_train)],
                "Fare": np.round(np.random.exponential(32, size=n_train), 2),
                "Cabin": cabins,
                "Embarked": np.random.choice(["S", "C", "Q"], size=n_train, p=[0.7, 0.2, 0.1])
            }
            # Inject some NaNs in Age/Cabin/Embarked
            train_df = pd.DataFrame(train_data)
            train_df.loc[train_df.sample(frac=0.1, random_state=1).index, 'Age'] = np.nan
            train_df.loc[train_df.sample(frac=0.02, random_state=2).index, 'Embarked'] = np.nan
            train_df.to_csv(train_path, index=False)
            
            # Create testing mock data
            n_test = 200
            test_pclasses = np.random.choice([1, 2, 3], size=n_test, p=[0.2, 0.3, 0.5])
            test_sexes = np.random.choice(["male", "female"], size=n_test, p=[0.6, 0.4])
            test_ages = np.round(np.random.normal(30, 15, size=n_test)).clip(1, 80)
            test_cabins = [np.random.choice([np.nan, f"C{np.random.randint(10, 99)}"]) for _ in range(n_test)]
            
            test_names = []
            for i in range(n_train + 1, n_train + n_test + 1):
                if test_sexes[i - n_train - 1] == "female":
                    title = np.random.choice(["Mrs.", "Miss."])
                else:
                    title = "Mr."
                test_names.append(f"Passenger, {title} {i}")
                
            test_data = {
                "PassengerId": np.arange(n_train + 1, n_train + n_test + 1),
                "Pclass": test_pclasses,
                "Name": test_names,
                "Sex": test_sexes,
                "Age": test_ages,
                "SibSp": np.random.choice([0, 1, 2, 3], size=n_test, p=[0.7, 0.2, 0.08, 0.02]),
                "Parch": np.random.choice([0, 1, 2], size=n_test, p=[0.8, 0.15, 0.05]),
                "Ticket": [f"PC {np.random.randint(10000, 99999)}" for _ in range(n_test)],
                "Fare": np.round(np.random.exponential(32, size=n_test), 2),
                "Cabin": test_cabins,
                "Embarked": np.random.choice(["S", "C", "Q"], size=n_test, p=[0.7, 0.2, 0.1])
            }
            test_df = pd.DataFrame(test_data)
            test_df.loc[test_df.sample(frac=0.1, random_state=3).index, 'Age'] = np.nan
            test_df.to_csv(test_path, index=False)
            
            return {
                "success": True,
                "competition": competition,
                "train_path": os.path.abspath(train_path),
                "test_path": os.path.abspath(test_path),
                "message": "Mock competition data created successfully."
            }
            
        # Real Kaggle CLI invocation
        cmd = f"kaggle competitions download -c {competition} -p data/"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        success = result.returncode == 0
        
        # If successfully downloaded, we try to unzip it
        if success:
            zip_file = os.path.join("data", f"{competition}.zip")
            if os.path.exists(zip_file):
                import zipfile
                try:
                    with zipfile.ZipFile(zip_file, 'r') as zip_ref:
                        zip_ref.extractall("data/")
                    os.remove(zip_file)
                except Exception as e:
                    return {"success": False, "error": f"Failed to unzip: {str(e)}"}
            
            train_file = os.path.join("data", "train.csv")
            test_file = os.path.join("data", "test.csv")
            return {
                "success": True,
                "competition": competition,
                "train_path": os.path.abspath(train_file) if os.path.exists(train_file) else None,
                "test_path": os.path.abspath(test_file) if os.path.exists(test_file) else None,
                "output": result.stdout
            }
            
        return {
            "success": False,
            "output": result.stdout,
            "error": result.stderr
        }
        
    async def submit(self, file_path: str, competition: str, message: str) -> dict:
        """Submit predictions to Kaggle."""
        if not os.path.exists(file_path):
            return {"success": False, "error": f"File not found: {file_path}"}
            
        if self.mock_mode:
            # Simulate submission
            backup_path = f"data/mock_submitted_{competition}.csv"
            try:
                df = pd.read_csv(file_path)
                df.to_csv(backup_path, index=False)
                return {
                    "success": True,
                    "output": f"Mock Submission Successful! Saved to {backup_path}",
                    "score": 0.785,
                    "error": ""
                }
            except Exception as e:
                return {"success": False, "error": f"Mock submission read error: {str(e)}"}
                
        # Real Kaggle CLI submit
        cmd = f'kaggle competitions submit -c {competition} -f {file_path} -m "{message}"'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        return {
            "success": result.returncode == 0,
            "output": result.stdout,
            "error": result.stderr
        }
        
    async def get_leaderboard(self, competition: str) -> dict:
        """Check leaderboard position."""
        if self.mock_mode:
            mock_leaderboard = (
                "Rank  Team Name            Score    Last Submission\n"
                "1     Kaggle Expert        0.89200  2026-06-19\n"
                "124   Kaggle Vibe Coder    0.78500  Just Now (Mock)\n"
                "2500  Random Baseline      0.62100  2026-05-12"
            )
            return {
                "success": True,
                "leaderboard": mock_leaderboard
            }
            
        cmd = f"kaggle competitions leaderboard -c {competition} -s"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        return {
            "success": result.returncode == 0,
            "leaderboard": result.stdout,
            "error": result.stderr
        }
        
    async def run(self):
        """Run the MCP server in stdio mode."""
        async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="kaggle-mcp",
                    server_version="1.0.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={}
                    )
                )
            )
