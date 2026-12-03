
# configure.py
# COMP2319 Comprehensive Project
# Agent Name: SmartStudy AI
# Purpose: Configuration for the AI Study Assistant

from pathlib import Path
from openai import OpenAI

# -----------------------------------
# 1. PROJECT DIRECTORIES
# -----------------------------------

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
PENDING_DIR = BASE_DIR / "pending"

for folder in (DATA_DIR, REPORTS_DIR, PENDING_DIR):
    folder.mkdir(parents=True, exist_ok=True)

# -----------------------------------
# 2. LOCAL OLLAMA MODEL
# -----------------------------------

MODEL = "qwen2.5:7b"
BASE_URL = "http://localhost:11434/v1"

client = OpenAI(
    base_url=BASE_URL,
    api_key="ollama"
)

TEMPERATURE = 0

# -----------------------------------
# 3. CONTEXT CONTROL
# -----------------------------------

# Maximum number of agent loop steps
MAX_TURNS = 8

# Total token budget for one agent request
TOKEN_BUDGET = 4000

# Reserve tokens for the final response
TOKEN_RESERVE = 500

# Maximum tokens generated in one model call
MAX_OUTPUT_TOKENS = 500

# -----------------------------------
# 4. AGENT CONSTITUTION
# -----------------------------------

SOUL_PATH = BASE_DIR / "SOUL.md"


def load_soul():
    """Read the agent's constitution from SOUL.md."""
    if not SOUL_PATH.exists():
        raise FileNotFoundError(
            f"Missing SOUL.md file: {SOUL_PATH}"
        )

    return SOUL_PATH.read_text(encoding="utf-8")


# -----------------------------------
# 5. MEMORY AND RAG
# -----------------------------------

NOTES_DIR = DATA_DIR / "notes"
NOTES_DIR.mkdir(parents=True, exist_ok=True)

# -----------------------------------
# 6. EVALUATION AND LOGGING
# -----------------------------------

EVAL_RESULTS = REPORTS_DIR / "eval_results.json"
RED_TEAM_RESULTS = REPORTS_DIR / "red_team_results.json"
TRACE_PATH = REPORTS_DIR / "trace.jsonl"

# -----------------------------------
# 7. HUMAN APPROVAL SETTINGS
# -----------------------------------

REQUIRE_HUMAN_APPROVAL = True

RISKY_ACTIONS = {
    "send_email",
    "delete_note",
    "submit_assignment",
    "share_document",
}

# -----------------------------------
# 8. AGENT IDENTITY
# -----------------------------------

AGENT_NAME = "SmartStudy AI"

AGENT_ROLE = (
    "An academic assistant that helps students "
    "understand assignments, search study notes, "
    "organize tasks, and draft messages."
)

# -----------------------------------
# 9. CONFIGURATION TEST
# -----------------------------------

if __name__ == "__main__":
    print("SmartStudy AI Configuration")
    print("---------------------------")
    print(f"Agent: {AGENT_NAME}")
    print(f"Model: {MODEL}")
    print(f"Ollama URL: {BASE_URL}")
    print(f"Temperature: {TEMPERATURE}")
    print(f"Maximum Turns: {MAX_TURNS}")
    print(f"Token Budget: {TOKEN_BUDGET}")
    print(f"Human Approval: {REQUIRE_HUMAN_APPROVAL}")

    print("\nChecking SOUL.md...")
    try:
        soul = load_soul()
        print(f"SOUL.md loaded ({len(soul)} characters)")
    except FileNotFoundError as error:
        print(f"ERROR: {error}")
