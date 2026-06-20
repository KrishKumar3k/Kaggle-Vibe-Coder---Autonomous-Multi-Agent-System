import os
import pandas as pd
import numpy as np
from google.adk import Agent
from mcp_server.kaggle_mcp import KaggleMCP
from visualization.antigravity_visualizer import AntigravityVisualizer

class DataAgent(Agent):
    """Responsible for downloading data, EDA, and feature engineering."""
    
    def __init__(self, visualizer: AntigravityVisualizer = None):
        super().__init__(
            name="data_agent",
            description="Downloads Kaggle data, performs EDA, engineers features",
            tools=[self.download_data, self.perform_eda, self.engineer_features]
        )
        self.kaggle = KaggleMCP()
        self.visualizer = visualizer or AntigravityVisualizer()
        
    async def run(self, state: dict) -> dict:
        """Run the Data Agent pipeline step."""
        self.visualizer.log_agent_decision(
            self.name, 
            "Initiating Data Step: Download, EDA, and Feature Engineering", 
            {"competition_url": state.get("competition_url")}
        )
        
        # Extract competition name from URL or config
        url = state.get("competition_url", "titanic")
        competition = url.split("/")[-1] if "/" in url else url
        if not competition:
            competition = "titanic"
            
        state["competition"] = competition
        
        # Step 1: Download data
        download_res = await self.download_data(competition)
        if not download_res.get("success"):
            raise ValueError(f"Failed to download data: {download_res.get('error')}")
            
        state["train_path"] = download_res.get("train_path")
        state["test_path"] = download_res.get("test_path")
        
        # Step 2: EDA
        eda_res = await self.perform_eda(state["train_path"])
        state["eda_insights"] = eda_res
        
        # Step 3: Feature Engineering
        processed_path = await self.engineer_features(state["train_path"], eda_res, state.get("test_path"))
        state["processed_data_path"] = processed_path
        
        return state
        
    async def download_data(self, competition: str) -> dict:
        """Download competition data via MCP."""
        self.visualizer.log_agent_decision(
            self.name, 
            f"Downloading data for competition: {competition}", 
            {"competition": competition}
        )
        res = await self.kaggle.download_competition(competition)
        self.visualizer.log_tool_call("kaggle.download_competition", {"competition": competition}, res)
        return res
        
    async def perform_eda(self, data_path: str) -> dict:
        """Perform exploratory data analysis."""
        self.visualizer.log_agent_decision(
            self.name, 
            f"Performing EDA on dataset: {data_path}", 
            {"data_path": data_path}
        )
        
        try:
            df = pd.read_csv(data_path)
            shape = df.shape
            cols = list(df.columns)
            missing = df.isnull().sum().to_dict()
            dtypes = df.dtypes.astype(str).to_dict()
            
            # Simple column stats for numeric ones
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            summary = df[numeric_cols].describe().to_dict() if len(numeric_cols) > 0 else {}
            
            insights = {
                "shape": shape,
                "columns": cols,
                "missing_values": missing,
                "dtypes": dtypes,
                "summary": summary
            }
            
            self.visualizer.log_tool_call("data_agent.perform_eda", {"data_path": data_path}, {"success": True, "shape": shape})
            return insights
        except Exception as e:
            err_res = {"success": False, "error": str(e)}
            self.visualizer.log_tool_call("data_agent.perform_eda", {"data_path": data_path}, err_res)
            return err_res
            
    async def engineer_features(self, data_path: str, insights: dict, test_path: str = None) -> str:
        """Engineer new features based on EDA insights."""
        self.visualizer.log_agent_decision(
            self.name, 
            f"Engineering features using EDA insights. Training data path: {data_path}", 
            {"train_path": data_path, "test_path": test_path}
        )
        
        try:
            # Train set engineering
            train_df = pd.read_csv(data_path)
            test_df = pd.read_csv(test_path) if (test_path and os.path.exists(test_path)) else None
            
            # Preprocessing configuration based on Titanic columns
            target_col = "Survived" if "Survived" in train_df.columns else None
            
            # Helper to preprocess single df
            def preprocess(df, is_train=True):
                df_clean = df.copy()
                
                # Feature engineering: Extract Title from Name
                if 'Name' in df_clean.columns:
                    df_clean['Title'] = df_clean['Name'].str.extract(r' ([A-Za-z]+)\.', expand=False)
                    df_clean['Title'] = df_clean['Title'].replace(['Lady', 'Countess','Capt', 'Col', 'Don', 'Dr', 'Major', 'Rev', 'Sir', 'Jonkheer', 'Dona'], 'Rare')
                    df_clean['Title'] = df_clean['Title'].replace('Mlle', 'Miss')
                    df_clean['Title'] = df_clean['Title'].replace('Ms', 'Miss')
                    df_clean['Title'] = df_clean['Title'].replace('Mme', 'Mrs')
                    title_mapping = {"Mr": 1, "Miss": 2, "Mrs": 3, "Master": 4, "Rare": 5}
                    df_clean['Title'] = df_clean['Title'].map(title_mapping).fillna(0).astype(int)
                else:
                    df_clean['Title'] = 0
                    
                # Feature engineering: HasCabin indicator
                if 'Cabin' in df_clean.columns:
                    df_clean['HasCabin'] = df_clean['Cabin'].notnull().astype(int)
                else:
                    df_clean['HasCabin'] = 0
                
                # Impute Age with median
                if 'Age' in df_clean.columns:
                    age_median = df_clean['Age'].median()
                    df_clean['Age'] = df_clean['Age'].fillna(age_median)
                    # Add binary indicator for missing age
                    df_clean['Age_WasNull'] = df['Age'].isnull().astype(int)
                    
                # Impute Fare with median
                if 'Fare' in df_clean.columns:
                    fare_median = df_clean['Fare'].median()
                    df_clean['Fare'] = df_clean['Fare'].fillna(fare_median)
                    
                # Impute Embarked with mode
                if 'Embarked' in df_clean.columns:
                    emb_mode = df_clean['Embarked'].mode()[0] if not df_clean['Embarked'].mode().empty else 'S'
                    df_clean['Embarked'] = df_clean['Embarked'].fillna(emb_mode)
                    
                # Categorical Encoding
                if 'Sex' in df_clean.columns:
                    df_clean['Sex'] = df_clean['Sex'].map({'male': 0, 'female': 1}).fillna(0).astype(int)
                    
                if 'Embarked' in df_clean.columns:
                    df_clean['Embarked'] = df_clean['Embarked'].map({'S': 0, 'C': 1, 'Q': 2}).fillna(0).astype(int)
                    
                # Feature engineering: FamilySize
                if 'SibSp' in df_clean.columns and 'Parch' in df_clean.columns:
                    df_clean['FamilySize'] = df_clean['SibSp'] + df_clean['Parch'] + 1
                    df_clean['IsAlone'] = (df_clean['FamilySize'] == 1).astype(int)
                    
                # Drop unmodeled textual columns
                drop_cols = ['Name', 'Ticket', 'Cabin']
                # Drop PassengerId for training features only
                if is_train:
                    drop_cols.append('PassengerId')
                
                cols_to_drop = [c for c in drop_cols if c in df_clean.columns]
                df_clean = df_clean.drop(columns=cols_to_drop)
                
                return df_clean
                
            train_processed = preprocess(train_df, is_train=True)
            processed_train_path = "data/processed_train.csv"
            train_processed.to_csv(processed_train_path, index=False)
            
            if test_df is not None:
                test_processed = preprocess(test_df, is_train=False)
                processed_test_path = "data/processed_test.csv"
                test_processed.to_csv(processed_test_path, index=False)
                
            self.visualizer.log_tool_call(
                "data_agent.engineer_features", 
                {"data_path": data_path}, 
                {"success": True, "processed_train_path": processed_train_path}
            )
            return processed_train_path
        except Exception as e:
            self.visualizer.log_tool_call("data_agent.engineer_features", {"data_path": data_path}, {"success": False, "error": str(e)})
            raise e
