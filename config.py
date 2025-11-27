import json
import os
from typing import Dict, List, Optional


class ConfigManager:
    """Handles loading and managing configuration settings"""

    def __init__(self, config_path: str = "intern_genius_config.json"):
        self.config_path = config_path
        self.config = self._load_config()

    def _load_config(self) -> dict:
        """Load configuration from JSON file"""
        try:
            with open(self.config_path, "r") as f:
                return json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"Configuration file '{self.config_path}' not found")
        except json.JSONDecodeError:
            raise ValueError(f"Invalid JSON format in '{self.config_path}'")

    def get(self, key: str, default=None):
        """Get configuration value by key"""
        return self.config.get(key, default)

    def get_required(self, key: str):
        """Get required configuration value, raise error if missing"""
        if key not in self.config:
            raise ValueError(f"Required configuration key '{key}' not found")
        return self.config[key]

    # -------------------------------
    # 🔑 MAIN API KEY FOR AI
    # -------------------------------
    @property
    def api_key(self) -> str:
        return self.get_required("api_key")

    # -------------------------------
    # 📄 RESUME FILE
    # -------------------------------
    @property
    def resume_path(self) -> str:
        return self.get_required("resume_path")

    # -------------------------------
    # 🔐 LINKEDIN LOGIN DETAILS
    # -------------------------------
    @property
    def linkedin_email(self) -> str:
        return self.get_required("linkedin_email")

    @property
    def linkedin_password(self) -> str:
        return self.get_required("linkedin_password")

    # -------------------------------
    # JOB SEARCH SETTINGS
    # -------------------------------
    @property
    def keywords(self) -> list:
        return self.get("keywords", ["software engineer"])

    @property
    def cities(self) -> list:
        return self.get("cities", ["India"])

    @property
    def application_limit(self) -> int:
        return self.get("application_limit", 20)

    @property
    def ai_model_name(self) -> str:
        """LLM Model Name"""
        return self.get("ai_model_name", "meta-llama/Llama-3.3-70B-Instruct-Turbo-Free")

    # -------------------------------
    # BROWSER SETTINGS
    # -------------------------------
    @property
    def browser_timeout(self) -> int:
        return self.get("browser_timeout", 15)

    @property
    def headless(self) -> bool:
        return self.get("headless", False)

    @property
    def save_screenshots(self) -> bool:
        return self.get("save_screenshots", False)

    # -------------------------------
    # LOGGING
    # -------------------------------
    @property
    def log_applied(self) -> bool:
        return self.get("log_applied", True)

    @property
    def log_file(self) -> str:
        return self.get("log_file", "intern_genius_log.csv")
