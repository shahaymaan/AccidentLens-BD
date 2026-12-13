"""HTTP smoke tests against a running local Compose deployment; no paid APIs or writes."""
import json
import math
import os
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = 'http://127.0.0.1:' + os.getenv('ACCIDENTLENS_BACKEND_PORT', '8000')
FRONT = 'http://127.0.0.1:' + os.getenv('ACCIDENTLENS_FRONTEND_PORT', '8501')
KEY = os.environ['ACCIDENTLENS_API_KEY']


def http(path, method='GET', data=None, auth=False, status=200, base=BASE):
    headers = {'Accept': 'application/json'}
    if auth:
        headers['X-API-Key'] = KEY
    if data is not None:
        headers['Content-Type'] = 'application/json'
    req = Request(base + path, method=method, headers=headers,
                  data=None if data is None else json.dumps(data).encode('utf-8'))
    try:
        with urlopen(req, timeout=20) as response:
            code, body = response.status, response.read()
    except HTTPError as error:
        code, body = error.code, error.read()
    assert code == status, f'{method} {path}: expected HTTP {status}, got {code}'
    try:
        return json.loads(body)
    except (ValueError, UnicodeError):
        return body.decode('utf-8', errors='replace')


def wait_ready(path, base):
    deadline = time.monotonic() + 90
    while True:
        try:
            return http(path, base=base)
        except (URLError, TimeoutError, ConnectionError, AssertionError):
            if time.monotonic() >= deadline:
                raise
            time.sleep(2)


def main():
    assert wait_ready('/health', BASE)['status'] == 'healthy'
    wait_ready('/_stcore/health', FRONT)
    print('PASS: backend and frontend health')
    same = http('/demo/case?case=same')
    different = http('/demo/case?case=different')
    missing = http('/demo/case?case=missing')
    assert same['data_origin'] == 'synthetic' and same['linkage']['prediction'] == 1
    assert different['linkage']['prediction'] == 0
    assert missing['linkage'] is None and missing['comparison_rejected']
    assert len(same['taxonomy']) == 25
    http('/demo/case?case=invalid', status=422)
    print('PASS: public cases and invalid selection')
    for case, prediction in [(same, 1), (different, 0)]:
        pair = dict(zip(('mention_a', 'mention_b'), [x['accident'] for x in case['reports']]))
        fresh = http('/linkage/compare', 'POST', pair, auth=True)['linkage']
        assert fresh['prediction'] == prediction
        assert fresh['requires_human_review'] is True
        assert len(fresh['contributions']) == 13
        log_odds = fresh['intercept'] + sum(c['contribution'] for c in fresh['contributions'])
        assert math.isclose(log_odds, fresh['log_odds'], abs_tol=1e-6)
        assert math.isclose(1 / (1 + math.exp(-log_odds)), fresh['matching_score'], abs_tol=1e-6)
    pair = dict(zip(('mention_a', 'mention_b'), [x['accident'] for x in missing['reports']]))
    http('/linkage/compare', 'POST', pair, auth=True, status=422)
    print('PASS: uncached protected ML comparisons, explanations and missing data guard')
    for path in ('/reports', '/events', '/hfacs/reviews', '/hfacs/taxonomy'):
        http(path, status=401)
        http(path, auth=True)
    for path in ('/extraction/extract', '/discovery/web-search', '/reports/register', '/events/create', '/events/link', '/hfacs/reviews', '/linkage/compare', '/linkage/predict'):
        http(path, 'POST', {}, status=401)
    http('/extraction/extract', 'POST', {'article_text': ''}, auth=True, status=422)
    paths = http('/openapi.json')['paths']
    if '/extraction/image' in paths:
        http('/extraction/image', 'POST', {}, status=401)
        http('/extraction/image', 'POST', {'image_base64': 'not-an-image', 'mime_type': 'image/png', 'confirmed': True}, auth=True, status=422)
        print('PASS: image extraction authentication and invalid image rejection')
    print('PASS: protected endpoints and validation')
    print('ALL CI SMOKE TESTS PASSED')


if __name__ == '__main__':
    main()
