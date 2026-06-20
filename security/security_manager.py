import os
import json
from datetime import datetime
from cryptography.fernet import Fernet
from dotenv import load_dotenv

load_dotenv()

class SecurityError(Exception):
    pass

class SecurityManager:
    """Handles all security concerns: API keys, encryption, audit logging, and input sanitization."""
    
    def __init__(self):
        # Load or generate encryption key
        self.encryption_key = os.getenv("ENCRYPTION_KEY")
        if not self.encryption_key:
            self.encryption_key = Fernet.generate_key().decode()
            
        try:
            self.cipher = Fernet(self.encryption_key.encode())
        except Exception:
            # Fallback in case key is invalid format
            fallback_key = Fernet.generate_key()
            self.cipher = Fernet(fallback_key)
            
        self.audit_log_path = "logs/audit.json"
        os.makedirs("logs", exist_ok=True)
        os.makedirs("models", exist_ok=True)
        os.makedirs("data", exist_ok=True)
        
    def validate_api_keys(self, mock_mode: bool = False):
        """Validate that all required API keys are present."""
        if mock_mode:
            return True
            
        required_keys = ["KAGGLE_USERNAME", "KAGGLE_KEY"]
        missing = [key for key in required_keys if not os.getenv(key)]
        
        if missing:
            raise SecurityError(f"Missing API keys in environment: {', '.join(missing)}")
        
        # Validate Kaggle config file
        kaggle_config_dir = os.path.expanduser("~/.kaggle")
        kaggle_config = os.path.join(kaggle_config_dir, "kaggle.json")
        
        if not os.path.exists(kaggle_config):
            # Try to write it automatically if keys are in environment
            try:
                os.makedirs(kaggle_config_dir, exist_ok=True)
                with open(kaggle_config, "w") as f:
                    json.dump({
                        "username": os.getenv("KAGGLE_USERNAME"),
                        "key": os.getenv("KAGGLE_KEY")
                    }, f)
            except Exception as e:
                raise SecurityError(f"Kaggle credentials not found at {kaggle_config} and failed to write them: {str(e)}")
        
        # Verify file permissions
        try:
            # On Windows, chmod is limited, so we handle OS errors gracefully
            if os.name != 'nt':
                current_mode = oct(os.stat(kaggle_config).st_mode)[-3:]
                if current_mode != "600":
                    os.chmod(kaggle_config, 0o600)
        except Exception:
            pass # Gracefully continue on OS-level permission set restrictions (like Windows NTFS)
            
        return True
        
    def encrypt_sensitive_data(self, data: dict) -> str:
        """Encrypt sensitive user data."""
        json_str = json.dumps(data)
        encrypted = self.cipher.encrypt(json_str.encode())
        return encrypted.decode()
        
    def decrypt_sensitive_data(self, encrypted_data: str) -> dict:
        """Decrypt sensitive user data."""
        decrypted = self.cipher.decrypt(encrypted_data.encode())
        return json.loads(decrypted.decode())
        
    def log_audit(self, event: str, details: dict):
        """Log all agent actions for audit trail."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event": event,
            "details": details
        }
        
        # Write to audit log file
        try:
            with open(self.audit_log_path, "a") as f:
                f.write(json.dumps(log_entry) + "\n")
        except Exception as e:
            print(f"Error writing to audit log: {e}")
            
    def sanitize_input(self, input_str: str) -> str:
        """Sanitize user input to prevent injection attacks."""
        if not input_str:
            return ""
        # Remove potentially dangerous characters
        dangerous = [";", "&&", "||", "`", "$", "(", ")", "|", ">", "<", "\n", "\r"]
        sanitized = input_str
        for char in dangerous:
            sanitized = sanitized.replace(char, "")
        return sanitized
