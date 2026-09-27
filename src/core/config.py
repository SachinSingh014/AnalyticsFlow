import json
import os
from pathlib import Path

# Path to config file at the root of the project
CONFIG_FILE_PATH = Path(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))) / "config.json"

DEFAULT_CONFIG = {
    "llm": {
        "model_name": "openai/gpt-oss-120b",
        "temperature": 0.0,
        "max_tokens": 2500
    },
    "agents": {
        "interaction_agent": True,
        "data_strategist": True,
        "memory_manager": True,
        "semantic_retriever": True
    }
}

def load_config() -> dict:
    if not CONFIG_FILE_PATH.exists():
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG
    try:
        with open(CONFIG_FILE_PATH, "r", encoding="utf-8") as f:
            user_config = json.load(f)
            # Merge with defaults in case of missing keys
            config = DEFAULT_CONFIG.copy()
            if "llm" in user_config:
                config["llm"].update(user_config["llm"])
            if "agents" in user_config:
                config["agents"].update(user_config["agents"])
            return config
    except Exception as e:
        print(f"Error reading config: {e}")
        return DEFAULT_CONFIG

def save_config(config_data: dict) -> bool:
    try:
        with open(CONFIG_FILE_PATH, "w", encoding="utf-8") as f:
            json.dump(config_data, f, indent=4)
        return True
    except Exception as e:
        print(f"Error saving config: {e}")
        return False
