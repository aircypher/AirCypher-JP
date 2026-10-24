"""
anthropic_client.py — thin Claude API client, mirroring llm_client.py's shape
so run_eval.py can treat an Anthropic-backed model the same way as an
Ollama-backed one (same generate() signature, same timing-dict keys where
they overlap).

Cost safety, since this is real money per call (unlike Ollama):
  - thinking is explicitly disabled. Adaptive thinking is ON by default on
    Claude Sonnet 5 and thinking tokens are billed as output tokens -- for
    this task (single Cypher query, already-engineered prompts, some configs
    already have their own explicit CoT protocol) there's no reason to pay
    for extra self-directed reasoning on top of that.
  - temperature is NOT passed. Non-default sampling params 400 on Sonnet 5;
    omitting it is required, not optional (see model-migration notes).
  - every call's real usage.input_tokens / usage.output_tokens is returned
    in the timing dict so run_eval.py can track actual spend as it runs,
    not an estimate.

generate(model, system_prompt, user_message) -> (text, error, timing)
  On success: (response_text, '', timing_dict)
  On failure: ('', error_message, None)   # never raises; caller records the error

timing_dict uses the SAME key names as llm_client.py's Ollama timing dict
('total_ms', 'prompt_eval_count', 'eval_count', ...) so it slots into the
existing predictions CSV schema (core/summary.py PREDICTION_FIELDS) with no
changes there -- prompt_eval_count/eval_count are real billed input/output
token counts here, not estimates. Cost isn't a CSV column (would need a
schema change touching all 66 existing cells); run_eval.py tracks running
spend in-memory instead, using estimate_cost() below.
"""
import time

import anthropic

from config import get_anthropic_api_key, LLM_MAX_TOKENS

# Sonnet 5 pricing as of this writing (see PAPER_METHODS.md / conversation
# record for the source) -- USD per token, not per million, to keep the
# per-call multiply simple. Intro pricing runs through 2026-08-31; update
# these if pricing changes before you finish the sweep.
INPUT_COST_PER_TOKEN = 2.00 / 1_000_000
OUTPUT_COST_PER_TOKEN = 10.00 / 1_000_000

def estimate_cost(prompt_eval_count: int, eval_count: int) -> float:
    return round(prompt_eval_count * INPUT_COST_PER_TOKEN
                 + eval_count * OUTPUT_COST_PER_TOKEN, 6)


_client = None


def get_client():
    global _client
    if _client is None:
        api_key = get_anthropic_api_key()
        if not api_key:
            raise RuntimeError(
                'ANTHROPIC_API_KEY is empty. Add it to .env before running '
                'anything against the real API.')
        _client = anthropic.Anthropic(api_key=api_key)
    return _client


def generate(model_api_name: str,
             system_prompt: str,
             user_message: str,
             timeout: int = 120,
             max_tokens: int = LLM_MAX_TOKENS) -> tuple:
    """Call the Claude API once. Returns (text, error_message, timing_dict)."""
    client = get_client()
    t0 = time.time()
    try:
        response = client.messages.create(
            model=model_api_name,
            max_tokens=max_tokens,
            system=system_prompt,
            thinking={'type': 'disabled'},   # keep cost = visible output only
            # NOTE: temperature/top_p/top_k are not accepted on Sonnet 5 -- omitting
            # is required, not optional (400 invalid_request_error otherwise).
            messages=[{'role': 'user', 'content': user_message}],
            timeout=timeout,
        )
        elapsed_ms = round((time.time() - t0) * 1000, 1)

        if response.stop_reason == 'refusal':
            return '', 'refusal (safety classifier declined)', {
                'total_ms': elapsed_ms, 'prompt_eval_count': 0, 'eval_count': 0,
            }

        text = next((b.text for b in response.content if b.type == 'text'), '')
        in_tok = response.usage.input_tokens
        out_tok = response.usage.output_tokens
        timing = {
            'total_ms': elapsed_ms,
            'load_ms': 0.0,
            'prompt_eval_ms': 0.0,
            'eval_ms': elapsed_ms,
            'prompt_eval_count': in_tok,
            'eval_count': out_tok,
        }
        if not text:
            return '', 'empty response from model', timing
        return text, '', timing
    except anthropic.APIStatusError as e:
        return '', f'{e.status_code}: {e.message}'[:300], None
    except Exception as e:  # noqa: BLE001 - report, never crash the run loop
        return '', str(e)[:300], None


def ping() -> tuple:
    """Check the API key + connectivity with the cheapest possible call."""
    try:
        client = get_client()
        client.messages.create(
            model='claude-sonnet-5', max_tokens=1,
            messages=[{'role': 'user', 'content': 'hi'}],
        )
        return True, 'OK'
    except Exception as e:  # noqa: BLE001
        return False, str(e)[:200]


if __name__ == '__main__':
    ok, detail = ping()
    print(f"Anthropic API: {'OK' if ok else 'UNREACHABLE/ERROR'} — {detail}")
