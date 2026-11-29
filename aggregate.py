import csv
import io
import json
import math
import os
from urllib.parse import quote
from collections import defaultdict
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))


def aggregate(data, code, eval_hash, manifest_hash, blocked, limit=10):
    if not all((code, eval_hash, manifest_hash)):
        raise ValueError('CLASS_CODE, EVAL_HASH, MANIFEST_HASH are required')
    parsed = []
    reader = csv.DictReader(io.StringIO(data))
    if not {'타임스탬프', 'PA3 Score'}.issubset(reader.fieldnames or []):
        raise ValueError('CSV headers do not match the form')
    for row in reader:
        try:
            stamp = row['타임스탬프'].replace('오전', 'AM').replace('오후', 'PM')
            for fmt in ('%Y. %m. %d %p %I:%M:%S', '%Y/%m/%d %H:%M:%S', '%Y. %m. %d %H:%M:%S'):
                try:
                    dt = datetime.strptime(stamp, fmt).replace(tzinfo=KST)
                    break
                except ValueError:
                    pass
            else:
                continue
            v = json.loads(row['PA3 Score'])
            nick, uid = v['nickname'].strip(), v['user_id'].strip()
            if not 1 <= len(nick) <= 40 or not 8 <= len(uid) <= 128:
                continue
            if v['code'] != code or v['eval_hash'] != eval_hash or v['manifest_hash'] != manifest_hash:
                continue
            if nick in blocked.get('nicknames', []) or uid in blocked.get('user_ids', []):
                continue
            keys = ('score', 'psnr', 'ssim', 'lpips', 'flops', 'flops_limit', 'training_seconds')
            if any(isinstance(v[k], bool) for k in keys):
                continue
            record = {k: float(v[k]) for k in keys}
            if any(not math.isfinite(x) or x < 0 for x in record.values()):
                continue
            if record['flops_limit'] <= 0 or record['ssim'] > 1 or record['lpips'] > 1:
                continue
            record.update(nickname=nick, user_id=uid, submitted_at=dt.isoformat(), over_budget=record['flops'] > record['flops_limit'])
            parsed.append((dt, record))
        except (KeyError, ValueError, TypeError, AttributeError):
            continue
    counts, best = defaultdict(int), {}
    for dt, record in sorted(parsed, key=lambda x: x[0]):
        counts[(record['user_id'], dt.date())] += 1
        if counts[(record['user_id'], dt.date())] > limit:
            continue
        key = (record['nickname'], record['user_id'])
        if key not in best or record['score'] > best[key]['score']:
            best[key] = record
    result = sorted(best.values(), key=lambda r: (-r['score'], r['submitted_at']))
    for record in result:
        record['user_id'] = record['user_id'][:4]
    return {'updated_at': datetime.now(timezone.utc).isoformat(), 'entries': result}


def main():
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    info = json.loads(os.environ['GOOGLE_SERVICE_ACCOUNT_JSON'])
    credentials = service_account.Credentials.from_service_account_info(
        info, scopes=['https://www.googleapis.com/auth/spreadsheets.readonly'])
    sheet_id = os.environ['SHEET_ID']
    if not sheet_id.replace('-', '').replace('_', '').isalnum():
        raise ValueError('Invalid spreadsheet ID')
    sheet_range = "'설문지 응답 시트1'!A:B"
    url = f'https://sheets.googleapis.com/v4/spreadsheets/{sheet_id}/values/{quote(sheet_range, safe="")}'
    response = AuthorizedSession(credentials).get(url, timeout=30)
    response.raise_for_status()
    values = response.json().get('values', [])
    if not values:
        raise ValueError('Sheet has no header')
    buffer = io.StringIO(newline='')
    csv.writer(buffer).writerows(values)
    with open('moderation.json', encoding='utf-8') as f:
        blocked = json.load(f)
    result = aggregate(buffer.getvalue(), os.environ.get('CLASS_CODE'), os.environ.get('EVAL_HASH'), os.environ.get('MANIFEST_HASH'), blocked)
    with open('site/leaderboard.json', 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, allow_nan=False)


if __name__ == '__main__':
    main()

