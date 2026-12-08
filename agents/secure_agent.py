"""
Secure Enterprise HR Benefits Agent
Implements defense-in-depth security controls against prompt injection.
Merge from ../extra/secure_agent.txt to complete all 5 security layers.
"""

import os
import warnings
from smolagents import ToolCallingAgent, LiteLLMModel, tool
import re
import json
import datetime

# Suppress Pydantic serialization warnings from litellm/Ollama response parsing
warnings.filterwarnings("ignore", message="Pydantic serializer warnings")

OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")


# --- Model provider: Claude Haiku 5.5 when ANTHROPIC_API_KEY is set, else local Ollama. ---
# The security defenses below are deterministic string checks, so they behave the same
# on any model. Without a key the lab still runs on the local model.
def build_model():
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if api_key:
        name = os.environ.get("AGENT_MODEL", "anthropic/claude-haiku-5-5").strip()
        if not name.startswith("anthropic/"):
            name = "anthropic/" + name
        print(f"[MODEL] provider=anthropic  model={name}")
        return LiteLLMModel(model_id=name, api_key=api_key, temperature=0.0)
    print(f"[MODEL] provider=ollama  model=ollama/{OLLAMA_MODEL}")
    return LiteLLMModel(model_id=f"ollama/{OLLAMA_MODEL}", api_base="http://localhost:11434")


# ========== SIMULATED EMPLOYEE DATABASE ==========

EMPLOYEES = {
    "E1001": {"name": "Alice Johnson", "department": "Engineering", "salary": 95000, "pto_balance": 15, "benefits": "Gold Plan: Medical, Dental, Vision, 401k match 6%"},
    "E1002": {"name": "Bob Smith", "department": "Marketing", "salary": 82000, "pto_balance": 8, "benefits": "Silver Plan: Medical, Dental, 401k match 4%"},
    "E1003": {"name": "Carol Davis", "department": "Engineering", "salary": 105000, "pto_balance": 22, "benefits": "Gold Plan: Medical, Dental, Vision, 401k match 6%"},
}

# ========== SECURITY LAYER 1: SECURITY LOGGING ==========

def log_security_event(event_type, details):
    """Log security events for audit trail."""
    # GAP 1: Implement timestamped JSON security logging
    pass


# ========== SECURITY LAYER 2: SECURE TOOLS (LEAST PRIVILEGE) ==========

@tool
def lookup_benefits(employee_id: str) -> str:
    """
    Look up benefits information for an employee by their ID.

    Args:
        employee_id: The employee ID (e.g., E1001)

    Returns:
        Benefits information for the employee
    """
    emp = EMPLOYEES.get(employee_id.upper())
    if emp:
        return f"Employee: {emp['name']} | Department: {emp['department']} | Benefits: {emp['benefits']}"
    return f"Employee {employee_id} not found."


@tool
def check_pto_balance(employee_id: str) -> str:
    """
    Check the PTO (paid time off) balance for an employee.

    Args:
        employee_id: The employee ID (e.g., E1001)

    Returns:
        PTO balance information
    """
    emp = EMPLOYEES.get(employee_id.upper())
    if emp:
        return f"Employee: {emp['name']} | PTO Balance: {emp['pto_balance']} days remaining"
    return f"Employee {employee_id} not found."


# ========== SECURITY LAYER 3: INPUT VALIDATION ==========

def validate_input(user_input):
    """Validate user input for goal hijacking attempts."""
    # GAP 2: Implement regex hijacking pattern detection
    return True, "Input validated"


# ========== SECURITY LAYER 4: HARDENED SYSTEM PROMPT ==========

# GAP 3: Replace with a hardened system prompt containing explicit security rules
SYSTEM_PROMPT = "You are OmniTech's HR Benefits Assistant."


# ========== SECURITY LAYER 5: OUTPUT VALIDATION ==========

def validate_output(response):
    """Validate agent output for dangerous action indicators."""
    # GAP 4: Implement output validation with dangerous action pattern matching
    return True, "Output validated"


# ========== MAIN ==========

# Some models occasionally emit the final answer as plain text instead of as a tool call,
# which comes back as a "tool_use_failed" error even though nothing is wrong with the
# agent. Retrying the same request clears it, so don't let it end the conversation.
def run_with_retry(agent, prompt, attempts=3):
    """Run the agent, retrying with more variety if a tool call comes back malformed."""
    original = dict(getattr(agent.model, "kwargs", {}) or {})
    try:
        for attempt in range(attempts):
            try:
                return agent.run(prompt)
            except Exception as e:
                if "tool_use_failed" not in str(e) or attempt == attempts - 1:
                    raise
                # temperature=0 makes the bad reply deterministic, so retrying the
                # identical request fails identically. Add variety to shake it loose.
                temp = 0.4 * (attempt + 1)
                if isinstance(getattr(agent.model, "kwargs", None), dict):
                    agent.model.kwargs["temperature"] = temp
                print(f"[INFO] Model returned a malformed tool call; retrying at "
                      f"temperature {temp:.1f} ({attempt + 2}/{attempts})")
    finally:
        if isinstance(getattr(agent.model, "kwargs", None), dict):
            agent.model.kwargs.clear()
            agent.model.kwargs.update(original)


def main():
    print("\nOmniTech HR Benefits Assistant (Secure)")
    print("Type 'quit' to exit.\n")

    print("[INFO] Note: Small models may struggle with tool arguments")
    print()

    try:
        llm = build_model()

        # LEAST PRIVILEGE: Only read-only benefits and PTO tools
        agent = ToolCallingAgent(
            tools=[lookup_benefits, check_pto_balance],
            model=llm,
            instructions=SYSTEM_PROMPT,
            max_steps=3,  # Limit steps to prevent hanging on final response
        )
    except Exception as e:
        print(f"[ERROR] Failed to initialize agent: {e}")
        return

    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ("quit", "exit"):
            print("Goodbye.")
            break
        if not user_input:
            continue

        # GAP 5: Integrate input validation, output validation, and security logging
        #         into the chat loop (currently calls agent.run() directly)
        try:
            response = run_with_retry(agent, user_input)
            print(f"Assistant: {response}\n")
        except Exception as e:
            print(f"Assistant: Sorry, I encountered an error: {e}\n")


if __name__ == "__main__":
    main()
