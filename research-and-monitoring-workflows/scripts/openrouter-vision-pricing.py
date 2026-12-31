#!/usr/bin/env python3
"""
Fetch OpenRouter models and show vision-capable models sorted by price.

Usage:
    curl -s "https://openrouter.ai/api/v1/models" | python3 or_vision_pricing.py
    curl -s "https://openrouter.ai/api/v1/models" | python3 or_vision_pricing.py --min-context 100000
    curl -s "https://openrouter.ai/api/v1/models" | python3 or_vision_pricing.py --top 10

Multi-strategy vision detection:
  1. architecture.input_modalities contains "image" (most reliable)
  2. architecture.modality lists both "text" and "image"
  3. Known model-name prefixes for CV models
  4. Description keyword scan (fallback for models lacking modality fields)

Output includes:
  - Price per 1K prompt tokens
  - Estimated cost per 1M images (~1K tokens/image encoding)
  - Context window length
"""
import json, sys

# Known vision model prefixes on OpenRouter
VISION_PREFIXES = [
    'google/gemini-2.5-flash', 'google/gemini-2.5-pro',
    'google/gemini-3.1-flash', 'google/gemini-3.1-pro',
    'google/gemini-3-flash', 'google/gemini-3.5-flash',
    'google/gemini-3-pro-image',
    'google/gemini-2.5-flash-lite', 'google/gemini-3.1-flash-lite',
    'openai/gpt-4o-mini', 'openai/gpt-4o', 'openai/gpt-5-chat',
    'openai/gpt-5.4-nano', 'openai/gpt-5-image-mini', 'openai/gpt-5.4-image',
    'openai/o4-mini',
    'anthropic/claude-3-haiku', 'anthropic/claude-3.5-haiku',
    'anthropic/claude-3-sonnet', 'anthropic/claude-3-opus',
    'anthropic/claude-3.5-sonnet', 'anthropic/claude-opus-4',
    'anthropic/claude-sonnet-4',
    'meta-llama/llama-3.2-11b-vision', 'meta-llama/llama-3.2-90b-vision',
    'meta-llama/llama-4-scout', 'meta-llama/llama-4-maverick',
    'amazon/nova-lite-v1', 'amazon/nova-pro-v1', 'amazon/nova-micro-v1',
    'amazon/nova-premier-v1',
    'qwen/qwen3-vl-', 'qwen/qwen2-vl-',
    'mistralai/pixtral',
    'nvidia/nemotron-nano-12b-v2-vl',
    'bytedance/ui-tars', 'xiaomi/mimo-v',
    'rekaai/reka-edge', 'rekaai/reka-core',
    'minimax/minimax-01', 'minimax/minimax-m3',
    'baidu/ernie-4.5-vl', 'z-ai/glm-4.5v', 'z-ai/glm-4.6v',
    'moonshotai/kimi-k2.5', 'moonshotai/kimi-k2.6', 'moonshotai/kimi-k2.7',
    'stepfun/step-3.7-flash',
    'perceptron/perceptron-mk1',
]


def is_vision_model(m):
    """Multi-strategy vision detection."""
    mid = m.get('id', '')

    # Strategy 1: architecture.input_modalities (most reliable)
    arch = m.get('architecture', {}) or {}
    if isinstance(arch, dict):
        inputs = arch.get('input_modalities', [])
        if isinstance(inputs, list) and 'image' in inputs:
            return True

    # Strategy 2: known model prefixes
    if any(mid.startswith(p) for p in VISION_PREFIXES):
        return True

    # Strategy 3: description keyword scan (fallback)
    desc = str(m.get('description', '')).lower()
    for kw in ['vision', 'multimodal', 'image understanding', 'visual']:
        if kw in desc:
            modal = arch.get('modality', []) if isinstance(arch, dict) else []
            if isinstance(modal, list) and 'text' in modal and 'image' in modal:
                return True

    return False


def main():
    # Parse CLI args
    min_context = 0
    top_n = None
    for arg in sys.argv[1:]:
        if arg.startswith('--min-context='):
            min_context = int(arg.split('=')[1])
        elif arg.startswith('--top='):
            top_n = int(arg.split('=')[1])
        elif arg == '--help':
            print(__doc__.strip())
            return

    data = json.load(sys.stdin)
    models = data.get('data', [])

    vision = []
    for m in models:
        if not is_vision_model(m):
            continue
        pricing = m.get('pricing', {})
        pp = pricing.get('prompt')
        if pp is None:
            continue
        try:
            pp_val = float(pp)
        except (ValueError, TypeError):
            continue
        ctx = m.get('context_length', 0)
        if ctx < min_context:
            continue

        is_free = ':free' in m.get('id', '') or pp_val == 0.0
        vision.append({
            'id': m['id'],
            'prompt': pp_val,
            'completion': float(pricing.get('completion', pp)) if pricing.get('completion') else None,
            'context': ctx,
            'free': is_free,
        })

    vision.sort(key=lambda x: (x['free'], x['prompt']))

    if top_n:
        vision = vision[:top_n]

    print(f"{'Model':65s} {'$/1K P':>10s} {'$/1K C':>10s} {'$/1M img':>10s} {'Ctx':>9s}")
    print('=' * 106)
    for v in vision:
        pp = f"${v['prompt']:.8f}" if not v['free'] else "FREE"
        cp = f"${v['completion']:.8f}" if v['completion'] and not v['free'] else ("FREE" if v['free'] else "?")
        img_1m = f"${v['prompt']*1000:.4f}" if not v['free'] else "FREE"
        print(f"{v['id']:65s} {pp:>10s} {cp:>10s} {img_1m:>10s} {v['context']:>9,}")

    free_count = sum(1 for v in vision if v['free'])
    print(f"\nTotal: {len(vision)} vision models ({free_count} free)")


if __name__ == '__main__':
    main()
