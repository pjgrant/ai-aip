import os
import json
import re
import time
import requests
from smolagents import CodeAgent, LiteLLMModel, tool

import warnings
# LiteLLM's response objects do not line up with the newer pydantic serializer, which
# prints a long harmless warning on every model call. Keep it out of the lab output.
warnings.filterwarnings("ignore", message="Pydantic serializer warnings")

import litellm
# LiteLLM prints a "Give Feedback / Get Help" banner whenever a call fails - including
# the free-tier rate-limit errors this lab waits out on purpose. Keep it off the screen.
litellm.suppress_debug_info = True

# -----------------------------------------------------------------------------
# MEMORY PERSISTENCE (with history)
# -----------------------------------------------------------------------------

# -----------------------------------------------------------------------------
# SMOLAGENTS TOOLS
# -----------------------------------------------------------------------------

# tool to get rates from a URL


# tool to do basic calculations


# -----------------------------------------------------------------------------
# RATE-LIMIT BACKOFF (given code - already merged for you)
# -----------------------------------------------------------------------------
# A hosted model can cap how many tokens a key may use per minute. A CodeAgent
# re-sends the whole conversation on every step, so one ordinary multi-step run can
# reach that ceiling by itself and die partway through with a RateLimitError.
#
# The cap is a rolling one-minute window, so the cure is simply to wait and
# re-issue the SAME request. We retry inside the model wrapper rather than around
# agent.run() on purpose: this way the agent keeps the steps it already completed,
# instead of starting over and spending those tokens a second time.

RATE_LIMIT_WAITS = 5           # how many times we're willing to wait it out
DEFAULT_WAIT_SECONDS = 20.0    # used only if the reply doesn't name a wait time


def is_rate_limit_error(err):
    """True for a provider throttle - as opposed to a real failure worth surfacing."""
    if type(err).__name__ == "RateLimitError":
        return True
    text = str(err).lower()
    return "rate_limit_exceeded" in text or "ratelimiterror" in text


def is_daily_limit(err):
    """Per-day quotas don't clear in a minute, so waiting on them is pointless."""
    text = str(err).lower()
    return "per day" in text or "(tpd)" in text or "(rpd)" in text


def seconds_to_wait(err):
    """Pull a wait time out of the provider's error message, if it gives one."""
    found = re.search(r"try again in ([\d.]+)\s*s", str(err), re.IGNORECASE)
    return float(found.group(1)) + 1.0 if found else DEFAULT_WAIT_SECONDS


class RateLimitRetryModel(LiteLLMModel):
    """A LiteLLMModel that waits out a rate limit instead of failing the run."""

    def generate(self, *args, **kwargs):
        for attempt in range(RATE_LIMIT_WAITS + 1):
            try:
                return super().generate(*args, **kwargs)
            except Exception as err:
                out_of_tries = attempt == RATE_LIMIT_WAITS
                if out_of_tries or is_daily_limit(err) or not is_rate_limit_error(err):
                    raise
                wait = seconds_to_wait(err)
                print(f"[RATE LIMIT] Free-tier tokens-per-minute cap reached. "
                      f"Waiting {wait:.0f}s, then retrying this step "
                      f"({attempt + 1} of {RATE_LIMIT_WAITS}).")
                time.sleep(wait)

# -----------------------------------------------------------------------------
# AGENT CONFIGURATION
# -----------------------------------------------------------------------------
# >>>>> MERGE NOTE (Lab 3 model provider):
#   Which model the CodeAgent reasons with. ANTHROPIC_API_KEY decides:
#
#     ANTHROPIC_API_KEY set   ->  Claude Haiku 5.5 (named below)
#     not set                 ->  the local Ollama model
#
#   Claude Haiku is a capable hosted model for writing code and picking tools.

CLAUDE_MODEL = "anthropic/claude-haiku-5-5"   # LiteLLM name for Claude Haiku 5.5


def build_model():
    """Return the LLM the CodeAgent reasons with.

    Default: Claude Haiku 5.5 when ANTHROPIC_API_KEY is set. Otherwise the local
    Ollama model (llama3.2). Optionally override the model name with LAB3_MODEL.
    """
    api_key = (os.environ.get("ANTHROPIC_API_KEY") or "").strip()
    override = os.environ.get("LAB3_MODEL", "").strip()
    if api_key:
        model_name = override or CLAUDE_MODEL
        if not model_name.startswith("anthropic/"):
            model_name = "anthropic/" + model_name
        print(f"[MODEL] provider=anthropic  model={model_name}")
        # retry=False: smolagents would otherwise retry rate limits itself, silently,
        # for a long time. RateLimitRetryModel (above) waits and tells you it is waiting.
        return RateLimitRetryModel(model_id=model_name, api_key=api_key, temperature=0.0,
                                   retry=False)
    print("[MODEL] ANTHROPIC_API_KEY is NOT set - using the local model.")
    print("[MODEL] provider=ollama  model=ollama_chat/llama3.2")
    return RateLimitRetryModel(
        model_id="ollama_chat/llama3.2",
        api_base="http://localhost:11434",
        num_ctx=4096,
        temperature=0.0,  # deterministic tool use
        retry=False,
    )

model = build_model()


# -----------------------------------------------------------------------------
# QUERY PARSING + FILLING from MEMORY
# -----------------------------------------------------------------------------

def parse_and_fill(query: str):
    """
    Parse user input and fill missing pieces from memory.
    Supports:
      1. "Convert 100 USD to EUR"              → amt, src, tgt
      2. "400 JPY" or "Convert 400 JPY"         → amt, new src, reuse last_to
      3. "Convert 400 to GBP"                  → amt, reuse last_from, new tgt
      4. "200" or "Convert 200"                 → amt only, reuse both last_from & last_to
    Updates memory on success.
    """
    q = query.strip()
    amt = frm = to = None
 

    if not (amt and frm and to):
        raise ValueError(
            "Could not parse query. Examples:\n"
            "  • Convert 100 USD to EUR\n"
            "  • 400 JPY\n"
            "  • Convert 400 to GBP\n"
            "  • 200"
        )

    # Persist the new context
    memory.update({"last_amount": amt, "last_from": frm, "last_to": to})
    save_memory(memory)
    return amt, frm, to

def as_number(result):
    """The CodeAgent may answer with a bare number or a sentence containing one.

    A sentence usually leads with the INPUT amount ("100 USD = 89.51 EUR"),
    so the converted result is the LAST number in the text, not the first.
    """
    try:
        return float(result)
    except (TypeError, ValueError):
        matches = re.findall(r"-?\d[\d,]*\.?\d*", str(result))
        if not matches:
            raise ValueError(f"no number in agent result: {result!r}")
        return float(matches[-1].replace(",", ""))


# -----------------------------------------------------------------------------
# INTERACTIVE LOOP + HISTORY DISPLAY
# -----------------------------------------------------------------------------

if __name__ == "__main__":
    banner = (
        "Currency Converter Agent with Memory & History\n"
        "(type 'exit' to quit, 'history' to show past conversions)\n"
    )
    print(banner)

    while True:
        user_input = input("Enter conversion query: ").strip()
        low = user_input.lower()

        # Handle special commands - exit and history


        # Normal convert request
        
        try:
            amt, frm, to = parse_and_fill(user_input)
            prompt = f"Convert {amt} {frm} to {to}"

            # Run the agent (LLM will call fetch_live_rate & calculate)
         

            # Store and persist this interaction

            # Friendly output
            print(f"{amt} {frm} is approximately {value:.2f} {to}.\n")

        except Exception as e:
            print(f"Error: {e}\n")

