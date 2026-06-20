import os
import subprocess
from dotenv import load_dotenv

load_dotenv()

def deploy_to_cloud():
    """Diagnose local credentials and display instructions for cloud/local deploy."""
    print("=== Kaggle Vibe Coder Deployment Diagnostics ===")
    
    # Check credentials
    env_vars = {
        "KAGGLE_USERNAME": os.getenv("KAGGLE_USERNAME"),
        "KAGGLE_KEY": os.getenv("KAGGLE_KEY"),
        "ENCRYPTION_KEY": os.getenv("ENCRYPTION_KEY"),
        "MOCK_MODE": os.getenv("MOCK_MODE")
    }
    
    print("\nEnvironment Variables:")
    for key, value in env_vars.items():
        masked_val = "SET" if value else "MISSING"
        if key == "MOCK_MODE":
            masked_val = value or "True (Default)"
        print(f"  {key}: {masked_val}")
        
    print("\nChecking Docker local status...")
    try:
        res = subprocess.run(["docker", "--version"], capture_output=True, text=True)
        if res.returncode == 0:
            print(f"  Docker is available: {res.stdout.strip()}")
            # Build docker image
            print("  Building local docker image 'vibe-coder'...")
            build_res = subprocess.run(["docker", "build", "-t", "vibe-coder", "."], capture_output=True, text=True)
            if build_res.returncode == 0:
                print("  [SUCCESS] Docker image built successfully!")
            else:
                print("  [FAILED] Docker build failed (is the Docker daemon running?)")
        else:
            print("  [WARNING] Docker CLI found but failed to run.")
    except FileNotFoundError:
        print("  [WARNING] Docker is not installed or not in PATH.")

    print("\n--- DEPLOYMENT INSTRUCTIONS ---")
    print("\nTo run locally with Docker Compose:")
    print("  docker-compose up -d")
    
    print("\nTo deploy to Google Cloud Run:")
    print("  gcloud run deploy vibe-coder --source . --port 8000 --allow-unauthenticated")
    
    print("\nTo run the agent locally in mock mode:")
    print("  python main.py")
    
if __name__ == "__main__":
    deploy_to_cloud()
