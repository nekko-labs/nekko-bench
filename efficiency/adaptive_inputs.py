"""Measure input sizes only, using llama-server's own template and tokenizer."""
import json
import sys
import urllib.request
from statistics import mean
from collections import defaultdict
from adaptive_cost import schedule, prepare, capture


def post(endpoint, **body):
    request = urllib.request.Request('http://127.0.0.1:19865/'+endpoint,
                                     json.dumps(body).encode(), {'Content-Type':'application/json'})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def count(text, system):
    messages = [dict(role='user', content=text)]
    if system:
        messages.insert(0, dict(role='system', content=system))
    prompt = post('apply-template', messages=messages, chat_template_kwargs=dict(enable_thinking=False))['prompt']
    return len(post('tokenize', content=prompt, add_special=True, parse_special=True)['tokens'])


if __name__ == '__main__':
    native = capture(sys.argv[1])
    groups = defaultdict(list)
    for i, family, policy, q, evidence, _ in schedule():
        groups[policy].append(count(*prepare(policy, q, evidence, native)))
    for policy, sizes in groups.items():
        print(policy, len(sizes), mean(sizes), max(sizes))
