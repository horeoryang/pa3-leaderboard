"""Estimate a submission's placement from the public leaderboard snapshot.

The matching ID is only a four-character prefix, so collisions are possible.
This is not an authoritative result and does not wait for publication.
"""
import argparse
import json
import math
import sys
import urllib.error
import urllib.request

LEADERBOARD_URL = 'https://horeoryang.github.io/pa3-leaderboard/leaderboard.json'


def estimate(data, score, nickname, client_id):
    if isinstance(score, bool) or not math.isfinite(float(score)):
        raise ValueError('invalid score')
    if not isinstance(data, dict) or not isinstance(data.get('entries'), list):
        raise ValueError('invalid leaderboard')
    score = float(score)
    own_scores, competitors = [], []
    for index, entry in enumerate(data['entries']):
        if not isinstance(entry, dict) or isinstance(entry.get('score'), bool):
            raise ValueError('invalid entry')
        value = float(entry['score'])
        if not math.isfinite(value):
            raise ValueError('invalid entry score')
        if entry.get('nickname') == nickname and entry.get('user_id') == client_id[:4]:
            own_scores.append((value, index))
        else:
            competitors.append((value, index))
    own_best = max((value for value, _ in own_scores), default=None)
    best = max(score, own_best) if own_best is not None else score
    # Existing equal best remains the earlier submission in the published table.
    own_index = min((i for value, i in own_scores if value == best), default=None)
    ahead = sum(value > best or (value == best and (own_index is None or index < own_index))
                for value, index in competitors)
    return {'rank': 1 + ahead,
            'count': len(competitors) + 1,
            'score': best, 'updated_at': data.get('updated_at')}


def fetch_estimate(score, nickname, client_id, timeout=5):
    with urllib.request.urlopen(LEADERBOARD_URL, timeout=timeout) as response:
        body = response.read(2_000_001)
    if len(body) > 2_000_000:
        raise ValueError('leaderboard too large')
    return estimate(json.loads(body.decode('utf-8')), score, nickname, client_id)


def main():
    parser = argparse.ArgumentParser(description='공개 리더보드 기준 예상 순위')
    parser.add_argument('--score', type=float, required=True)
    parser.add_argument('--nickname', required=True)
    parser.add_argument('--client-id', required=True)
    args = parser.parse_args()
    try:
        result = fetch_estimate(args.score, args.nickname, args.client_id)
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError, TypeError, OverflowError):
        print('예상 순위를 불러오지 못했습니다. 제출 결과에는 영향이 없습니다.', file=sys.stderr)
        return 1
    print(f"예상 순위: {result['rank']}위 / {result['count']}개 기록")
    print(f"리더보드 갱신 시각: {result['updated_at'] or '미상'}")
    print('현재 게시된 기록 기준의 추정치입니다. 새 제출은 아직 반영되지 않았을 수 있습니다.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

