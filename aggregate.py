"""Aggregate the skeleton's schema-1 Form payload; never publish raw rows."""
import csv
import io
import json
import math
import os
import re
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

KST = timezone(timedelta(hours=9))
ID = re.compile(r'^[0-9a-f]{32}$')
HASH = re.compile(r'^[0-9a-f]{64}$')
MAX_JSON = 16384


def number(value, *, nonnegative=True):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('not numeric')
    value = float(value)
    if not math.isfinite(value) or (nonnegative and value < 0):
        raise ValueError('invalid number')
    return value


def timestamp(value):
    value = value.strip().replace('오전', 'AM').replace('오후', 'PM')
    for fmt in ('%Y. %m. %d %p %I:%M:%S', '%Y. %m. %d %H:%M:%S',
                '%Y/%m/%d %H:%M:%S', '%m/%d/%Y %H:%M:%S',
                '%m/%d/%Y %I:%M:%S %p'):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=KST)
        except ValueError:
            pass
    raise ValueError('unknown timestamp format')


def aggregate(data, eval_hash, manifest_hash, blocked, limit=10, flops_limit=None, time_limit=14400):
    if not all(isinstance(h, str) and HASH.fullmatch(h) for h in (eval_hash, manifest_hash)):
        raise ValueError('Official hashes must be 64 lowercase hex characters')
    if limit < 1 or time_limit <= 0 or (flops_limit is not None and flops_limit <= 0):
        raise ValueError('Invalid limits')
    reader = csv.DictReader(io.StringIO(data))
    fields = reader.fieldnames or []
    time_key = next((k for k in ('타임스탬프', 'Timestamp') if k in fields), None)
    if not time_key or 'PA3 Score' not in fields:
        raise ValueError('Unexpected CSV headers')
    rows = []
    for row in reader:
        try:
            raw = row['PA3 Score']
            if len(raw) > MAX_JSON:
                continue
            p = json.loads(raw)
            dt = timestamp(row[time_key])
            nick, uid = p['nickname'], p['client_id']
            if not isinstance(nick, str) or nick != nick.strip() or not 1 <= len(nick) <= 20:
                continue
            if not isinstance(uid, str) or not ID.fullmatch(uid) or p.get('schema') != 1 or isinstance(p.get('schema'), bool):
                continue
            if p['eval_config_sha256'] != eval_hash or p['manifest_sha256'] != manifest_hash:
                continue
            if nick in blocked.get('nicknames', []) or uid in blocked.get('client_ids', []):
                continue
            excluded = (row.get('공개 제외(제외 입력)') or '').strip().lower()
            if excluded not in ('', '아니오', 'no', 'false', '0'):
                continue
            original_nick = nick
            override_nick = (row.get('닉네임 수정(선택)') or '').strip()
            if override_nick:
                if len(override_nick) > 20:
                    continue
                nick = override_nick
            score = number(p['score'], nonnegative=False)
            override_score = (row.get('점수 수정(선택)') or '').strip().replace(',', '')
            if override_score:
                score = float(override_score)
                if not math.isfinite(score):
                    continue
            psnr = number(p['psnr'], nonnegative=False)
            ssim = number(p['ssim'], nonnegative=False)
            lpips = number(p['lpips'])
            flops = number(p['flops_used'])
            seconds = number(p['train_time_s'])
            if not -1 <= ssim <= 1:
                continue
            record = {'nickname': nick, '_original_nickname': original_nick, 'client_id': uid, 'score': score, 'psnr': psnr,
                      'ssim': ssim, 'lpips': lpips, 'flops': flops, 'flops_limit': flops_limit,
                      'training_seconds': seconds, 'time_limit': time_limit,
                      'over_budget': seconds > time_limit or (flops_limit is not None and flops > flops_limit),
                      'submitted_at': dt.isoformat()}
            rows.append((dt, record))
        except (KeyError, ValueError, TypeError, AttributeError, OverflowError, RecursionError):
            continue
    counts, best = defaultdict(int), {}
    for dt, record in sorted(rows, key=lambda x: x[0]):
        counts[(record['client_id'], dt.date())] += 1
        if counts[(record['client_id'], dt.date())] > limit:
            continue
        key = (record['_original_nickname'], record['client_id'])
        if key not in best or record['score'] > best[key]['score']:
            best[key] = record
    entries = sorted(best.values(), key=lambda r: (-r['score'], r['submitted_at']))
    for record in entries:
        record['user_id'] = record.pop('client_id')[:4]
        del record['_original_nickname']
    return {'updated_at': datetime.now(timezone.utc).isoformat(), 'entries': entries}


def main():
    url = os.environ['SHEET_CSV_URL']
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.hostname != 'docs.google.com':
        raise ValueError('Unexpected CSV URL')
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            data = response.read(10000001)
    except Exception:
        raise RuntimeError('Could not fetch published CSV') from None
    if len(data) > 10000000:
        raise ValueError('CSV is too large')
    decoded = data.decode('utf-8-sig')
    headers = csv.DictReader(io.StringIO(decoded)).fieldnames or []
    required_controls = {'공개 제외(제외 입력)', '닉네임 수정(선택)', '점수 수정(선택)'}
    if not required_controls.issubset(headers):
        raise ValueError('Sheet management columns are missing; not publishing')
    with open('moderation.json', encoding='utf-8') as f:
        blocked = json.load(f)
    flop_cap = os.environ.get('FLOPS_LIMIT', '').strip()
    result = aggregate(decoded, os.environ.get('EVAL_HASH'),
                       os.environ.get('MANIFEST_HASH'), blocked,
                       flops_limit=float(flop_cap) if flop_cap else None)
    print(f"Validated leaderboard entries: {len(result['entries'])}")
    with open('site/leaderboard.json', 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, allow_nan=False)


if __name__ == '__main__':
    main()

