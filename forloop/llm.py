"""Minimal OpenAI-compatible chat client (works with Ollama, vLLM, OpenAI, DeepSeek, Together...).
Env: LLM_BASE_URL (e.g. http://localhost:11434/v1), LLM_API_KEY (any string for local servers).
Temperature is fixed to 0, as in Zhao et al."""
import json, os, urllib.request
def chat(model, prompt, base_url=None, api_key=None, max_tokens=4096):
    base_url = base_url or os.environ['LLM_BASE_URL']
    api_key = api_key or os.environ.get('LLM_API_KEY', 'none')
    body = json.dumps({'model': model, 'temperature': 0, 'max_tokens': max_tokens,
                       'messages': [{'role': 'user', 'content': prompt}]}).encode()
    req = urllib.request.Request(base_url.rstrip('/') + '/chat/completions', body,
        {'Content-Type': 'application/json', 'Authorization': f'Bearer {api_key}'})
    return json.load(urllib.request.urlopen(req, timeout=600))['choices'][0]['message']['content']
