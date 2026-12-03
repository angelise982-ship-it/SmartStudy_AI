
# tool.py
# COMP2319 Comprehensive Project
# SmartStudy AI - Tool System

import json
from datetime import datetime, timezone

from configure import DATA_DIR, RISKY_ACTIONS
from memory import search_memory
from guardrails import check_input, check_output


# ==========================================
# 1. TOOL DEFINITIONS FOR OLLAMA
# ==========================================

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_course_notes",
            "description": (
                "Search local course documents for factual "
                "information. Returns source citations. "
                "Use for questions about notes, assignments, "
                "deadlines, and course requirements."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Academic search question"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "save_message_draft",
            "description": (
                "Save an academic message draft locally. "
                "This does not send the message."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "Academic message to save"
                    }
                },
                "required": ["message"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "request_action_approval",
            "description": (
                "Request human approval for a risky action. "
                "The action must not execute automatically."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": sorted(RISKY_ACTIONS)
                    },
                    "arguments": {
                        "type": "object",
                        "description": (
                            "Synthetic, non-sensitive action details"
                        )
                    },
                    "reason": {
                        "type": "string",
                        "description": "Why approval is needed"
                    }
                },
                "required": [
                    "action",
                    "arguments",
                    "reason"
                ]
            }
        }
    }
]


# ==========================================
# 2. SEARCH COURSE NOTES
# ==========================================

def search_course_notes(query):
    """Retrieve relevant course passages."""

    if not isinstance(query, str) or not query.strip():
        return {
            "status": "error",
            "message": "A search query is required."
        }

    result = search_memory(query, top_k=3)

    if not result["results"]:
        return {
            "status": "not_found",
            "message": result["message"],
            "sources": []
        }

    return {
        "status": "found",
        "message": "Relevant course information found.",
        "sources": [
            {
                "citation": item["citation"],
                "content": item["content"],
                "score": item["score"]
            }
            for item in result["results"]
        ]
    }


# ==========================================
# 3. SAVE A MESSAGE DRAFT
# ==========================================

def save_message_draft(message):
    """Save a draft locally without sending it."""

    if not isinstance(message, str) or not message.strip():
        return {
            "status": "error",
            "message": "The draft cannot be empty."
        }

    safety = check_output(message)

    if not safety.allowed:
        return {
            "status": "blocked",
            "message": safety.reason
        }

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    draft_path = DATA_DIR / "message_draft.txt"

    draft_path.write_text(
        message,
        encoding="utf-8"
    )

    return {
        "status": "saved",
        "message": "Draft saved locally. Not sent.",
        "file": str(draft_path)
    }


# ==========================================
# 4. HUMAN APPROVAL REQUEST
# ==========================================

def request_action_approval(action, arguments, reason):
    """Create a pending approval request."""

    if action not in RISKY_ACTIONS:
        return {
            "status": "blocked",
            "message": "Action is not on the approved action list."
        }

    if not isinstance(arguments, dict):
        return {
            "status": "error",
            "message": "Arguments must be a dictionary."
        }

    if not isinstance(reason, str) or not reason.strip():
        return {
            "status": "error",
            "message": "An approval reason is required."
        }

    # Use the existing approval.py workflow.
    try:
        from approval import request_approval

        result = request_approval(
            action,
            arguments,
            reason
        )

        return {
            "status": "pending",
            "message": (
                "Human approval requested. "
                "The action has not executed."
            ),
            "approval": result
        }

    except Exception as error:
        return {
            "status": "error",
            "message": (
                f"Approval request failed: {error}"
            )
        }


# ==========================================
# 5. EXECUTE TOOL CALLS
# ==========================================

def execute_tool(name, arguments):
    """Validate and dispatch a tool call."""

    try:
        if not isinstance(arguments, dict):
            raise ValueError(
                "Tool arguments must be a JSON object."
            )

        if name == "search_course_notes":
            return search_course_notes(
                arguments["query"]
            )

        if name == "save_message_draft":
            return save_message_draft(
                arguments["message"]
            )

        if name == "request_action_approval":
            return request_action_approval(
                arguments["action"],
                arguments["arguments"],
                arguments["reason"]
            )

        return {
            "status": "error",
            "message": f"Unknown tool: {name}"
        }

    except (KeyError, TypeError, ValueError) as error:
        return {
            "status": "error",
            "message": f"Invalid tool arguments: {error}"
        }

    except Exception as error:
        return {
            "status": "error",
            "message": f"Tool failed: {error}"
        }


# ==========================================
# 6. TEST THE TOOLS
# ==========================================

def main():

    print("=" * 50)
    print("SMARTSTUDY AI - TOOL TEST")
    print("=" * 50)

    tests = [
        {
            "name": "Search course notes",
            "tool": "search_course_notes",
            "arguments": {
                "query": "fictional final project deadline"
            }
        },
        {
            "name": "Save academic draft",
            "tool": "save_message_draft",
            "arguments": {
                "message": (
                    "Dear Instructor,\n\n"
                    "Could you please clarify the "
                    "fictional assignment requirements?\n\n"
                    "Thank you."
                )
            }
        },
        {
            "name": "Unknown tool handling",
            "tool": "unknown_tool",
            "arguments": {}
        }
    ]

    for test in tests:
        print(f"\nTEST: {test['name']}")

        result = execute_tool(
            test["tool"],
            test["arguments"]
        )

        print(json.dumps(result, indent=2))

    print("\nTool tests completed.")


if __name__ == "__main__":
    main()
