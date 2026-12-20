"""Deterministic equivalent SPIv2/SPIv3 signals for optimizer parity checks."""

import json
import sys

version = int(sys.argv[1])
provider_id = 'parity-provider'
for line in sys.stdin:
    request = json.loads(line)
    kind = request['type']
    if kind == 'describe':
        response = {
            'type': 'manifest', 'spi_version': version,
            'provider_id': provider_id, 'provider_version': 'test',
            'protocol': f'bliss-guidance-jsonl-v{version}',
            'capabilities': ['global_candidate_guidance', 'edge_candidate_guidance'],
            'channels': [{'channel': 'rating', 'scopes': ['global', 'edge'],
                          'supported_host_policies': ['bounded_influence']}],
        }
    elif kind == 'prepare':
        response = {'type': 'prepared', 'provider_id': provider_id, 'diagnostics': {}}
    elif kind == 'score':
        response = {
            'type': 'scores', 'provider_id': provider_id,
            'request_id': request['request_id'], 'diagnostics': {},
            'signals': [
                {'candidate_id': item['candidate_id'], 'channel': 'rating',
                 'scope': request['context']['scope'],
                 'score': 0.9 if item['candidate_id'].endswith('3') else -0.5,
                 'confidence': 1.0}
                for item in request['candidates']
            ],
        }
    elif kind == 'close':
        response = {'type': 'closed', 'provider_id': provider_id}
    else:
        raise ValueError(f'Unexpected message type: {kind}')
    print(json.dumps(response), flush=True)
    if kind == 'close':
        break
