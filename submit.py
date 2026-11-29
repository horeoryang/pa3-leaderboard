"""Provisional submitter; adapt fields to the official PA3 evaluation output."""
import argparse
import getpass
import json
import math
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

FORM = 'https://docs.google.com/forms/d/e/1FAIpQLSdvteXr6u8e4xeNRiKU1ud0o5iy9Sf0t3zhwoNXEviIQcsIFg'
ENTRY = 'entry.1550998399'
REQUIRED = ('score', 'psnr', 'ssim', 'lpips', 'flops', 'flops_limit', 'training_seconds', 'eval_hash', 'manifest_hash')


def main():
    parser = argparse.ArgumentParser(description='PA3 참고용 리더보드 제출')
    parser.add_argument('summary', type=Path, help='평가 및 예산 요약 JSON')
    parser.add_argument('--nickname', required=True)
    parser.add_argument('--expected-eval-hash', required=True)
    parser.add_argument('--expected-manifest-hash', required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    data = json.loads(args.summary.read_text(encoding='utf-8'))
    payload = {key: data[key] for key in REQUIRED}
    for key in ('score', 'psnr', 'ssim', 'lpips', 'flops', 'flops_limit', 'training_seconds'):
        value = payload[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError(f'{key} 값이 올바르지 않습니다.')
    if payload['flops_limit'] <= 0 or payload['ssim'] > 1 or payload['lpips'] > 1:
        raise ValueError('지표 또는 예산 값이 범위를 벗어났습니다.')
    if payload['eval_hash'] != args.expected_eval_hash or payload['manifest_hash'] != args.expected_manifest_hash:
        raise ValueError('공식 평가 또는 manifest hash와 다릅니다.')
    nickname = args.nickname.strip()
    if not 1 <= len(nickname) <= 40:
        raise ValueError('닉네임은 1~40자여야 합니다.')
    identity_file = Path.home() / '.pa3-leaderboard-id'
    if identity_file.exists():
        user_id = identity_file.read_text(encoding='utf-8').strip()
        uuid.UUID(user_id)
    elif args.dry_run:
        user_id = '<제출 시 생성>'
    else:
        user_id = str(uuid.uuid4())
        identity_file.write_text(user_id, encoding='utf-8')
    payload.update(nickname=nickname, user_id=user_id)
    if float(payload['flops']) > float(payload['flops_limit']):
        print('경고: FLOPs 예산을 초과했습니다. 제출은 허용됩니다.')
    if args.dry_run:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        print('dry-run: 전송하지 않았습니다.')
        return
    payload['code'] = getpass.getpass('수업 공통 코드: ')
    body = urllib.parse.urlencode({ENTRY: json.dumps(payload, ensure_ascii=False)}).encode()
    request = urllib.request.Request(FORM + '/formResponse', data=body, method='POST')
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            if response.status != 200:
                raise RuntimeError(f'HTTP {response.status}')
        print('요청을 전송했습니다. 반영은 주기적으로 이루어집니다. 첫 사용 전 실제 시트에서 수신 여부를 확인하세요.')
    except (urllib.error.URLError, TimeoutError, RuntimeError) as error:
        print(f'전송 실패: {error}\n다음 양식에 JSON을 직접 붙여넣으세요: {FORM}/viewform', file=sys.stderr)
        print(json.dumps(payload, ensure_ascii=False))
        sys.exit(1)


if __name__ == '__main__':
    main()

