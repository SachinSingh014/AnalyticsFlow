import json
import os
from pathlib import Path

CONFIG_FILE_PATH = Path(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))) / "config.json"

DEFAULT_CONFIG = {
    "provider": {
        "type": "local",
        "runtime": "ollama"
    },
    "web_search_enabled": False,
    "agents": {
        "supervisor": { "model": "openai/gpt-oss-120b", "temperature": 0.0, "max_tokens": 2500 },
        "interaction": { "model": "openai/gpt-oss-20b", "temperature": 0.0, "max_tokens": 800 },
        "data_strategist": { "model": "qwen/qwen3.8-27b", "temperature": 0.0, "max_tokens": 800 },
        "code_executor": { "model": "openai/gpt-oss-120b", "temperature": 0.0, "max_tokens": 1500 },
        "semantic_retriever": { "model": "openai/gpt-oss-120b", "temperature": 0.0, "max_tokens": 4096 },
        "memory_manager": { "model": "openai/gpt-oss-20b", "temperature": 0.1, "max_tokens": 4096 },
        "report_agent": { "model": "openai/gpt-oss-20b", "temperature": 0.3, "max_tokens": 8192 },
        "validator": { "model": "openai/gpt-oss-120b", "temperature": 0.0, "max_tokens": 4096 },
        "formatter": { "model": "qwen/qwen3.8-27b", "temperature": 0.7, "max_tokens": 800 }
    }
}

def load_config() -> dict:
    if not CONFIG_FILE_PATH.exists():
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG
    try:
        with open(CONFIG_FILE_PATH, "r", encoding="utf-8") as f:
            user_config = json.load(f)
            
            # Deep merge with defaults to ensure all keys exist
            config = DEFAULT_CONFIG.copy()
            if "provider" in user_config:
                config["provider"].update(user_config["provider"])
            
            if "web_search_enabled" in user_config:
                config["web_search_enabled"] = user_config["web_search_enabled"]
                
            if "agents" in user_config:
                for agent, settings in user_config["agents"].items():
                    if agent in config["agents"]:
                        config["agents"][agent].update(settings)
            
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

def get_agent_config(agent_name: str) -> dict:
    """Helper to get specific agent config with fallbacks"""
    config = load_config()
    return config["agents"].get(agent_name, DEFAULT_CONFIG["agents"]["supervisor"])
