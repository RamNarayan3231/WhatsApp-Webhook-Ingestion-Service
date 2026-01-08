from collections import defaultdict
import time

http_requests = defaultdict(int)
webhook_results = defaultdict(int)
latency_buckets = defaultdict(int)

def observe_http(path, status):
    http_requests[(path, status)] += 1

def observe_webhook(result):
    webhook_results[result] += 1

def observe_latency(ms):
    if ms <= 100:
        latency_buckets["100"] += 1
    if ms <= 500:
        latency_buckets["500"] += 1
    latency_buckets["+Inf"] += 1

def render():
    lines = []
    for (path, status), v in http_requests.items():
        lines.append(f'http_requests_total{{path="{path}",status="{status}"}} {v}')
    for result, v in webhook_results.items():
        lines.append(f'webhook_requests_total{{result="{result}"}} {v}')
    for le, v in latency_buckets.items():
        lines.append(f'request_latency_ms_bucket{{le="{le}"}} {v}')
    return "\n".join(lines)
