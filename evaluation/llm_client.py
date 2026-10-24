"""
llm_client.py — thin Ollama chat client.

Ported from the v2 client's connection/generation pattern (which was sound):
non-streaming /api/chat, a long keep_alive to prevent GPU eviction between
queries, and an explicit fixed context window so every model/config is decoded
under identical settings. Standalone — imports only from this pipeline's config.

generate(model, system_prompt, user_message) -> (text, error, timing)
  On success: (response_text, '', timing_dict)
  On failure: ('', error_message, None)   # never raises; caller records the error

timing_dict carries Ollama's own per-request duration breakdown (all in
milliseconds) plus token counts, straight from the API response:
  total_ms, load_ms, prompt_eval_ms, eval_ms, prompt_eval_count, eval_count
This is what would have made the neo4j_gemma3_27b latency anomaly (2026-07-19)
visible directly in the data instead of requiring manual API probing to
diagnose — recorded per-row going forward for exactly that reason, and
because per-query latency (esp. tokens/sec) is directly useful for a paper's
efficiency/cost discussion.
"""
import requests

from config import (
    OLLAMA_URL, LLM_TIMEOUT, LLM_TEMPERATURE, LLM_MAX_TOKENS, LLM_NUM_CTX,
)


def generate(model_ollama_name: str,
             system_prompt: str,
             user_message: str,
             temperature: float = LLM_TEMPERATURE,
             timeout: int = LLM_TIMEOUT,
             num_ctx: int = LLM_NUM_CTX) -> tuple:
    """Call the Ollama chat API once. Returns (text, error_message).

    num_ctx defaults to the fixed cross-model value; callers may pass a
    smaller override (see config.NUM_CTX_OVERRIDE) purely for VRAM reasons
    when a model runs standalone on one GPU — verified to never be the
    binding constraint for any real request in this pipeline.
    """
    payload = {
        'model': model_ollama_name,
        'messages': [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': user_message},
        ],
        'stream': False,
        'keep_alive': '4h',          # keep the model resident between queries
        'options': {
            'temperature': temperature,
            'num_predict': LLM_MAX_TOKENS,
            'num_ctx': num_ctx,
            'seed': 0,               # best-effort determinism (still not exact — see fix #6)
        },
    }
    try:
        resp = requests.post(f'{OLLAMA_URL}/api/chat', json=payload, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        text = data.get('message', {}).get('content', '')
        timing = {
            'total_ms': round(data.get('total_duration', 0) / 1e6, 1),
            'load_ms': round(data.get('load_duration', 0) / 1e6, 1),
            'prompt_eval_ms': round(data.get('prompt_eval_duration', 0) / 1e6, 1),
            'eval_ms': round(data.get('eval_duration', 0) / 1e6, 1),
            'prompt_eval_count': data.get('prompt_eval_count', 0),
            'eval_count': data.get('eval_count', 0),
        }
        if not text:
            return '', 'empty response from model', timing
        return text, '', timing
    except requests.exceptions.Timeout:
        return '', f'Timeout after {timeout}s', None
    except Exception as e:  # noqa: BLE001 - report, never crash the run loop
        return '', str(e)[:200], None


def ping() -> tuple:
    """Check the Ollama server is up. Returns (ok: bool, detail: str)."""
    try:
        r = requests.get(f'{OLLAMA_URL}/api/tags', timeout=5)
        r.raise_for_status()
        names = [m['name'] for m in r.json().get('models', [])]
        return True, f'{len(names)} models available'
    except Exception as e:  # noqa: BLE001
        return False, str(e)[:150]


if __name__ == '__main__':
    ok, detail = ping()
    print(f"Ollama: {'OK' if ok else 'UNREACHABLE'} — {detail}")
