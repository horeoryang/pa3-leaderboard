import csv
import io
import json
import unittest
from pathlib import Path
from aggregate import aggregate

EVAL = '7ea265f87cac4774bb779390de2520d2b6c1f4439e1b6b57b3c43c277d9ca449'
MANIFEST = 'b725f61107ccfd5f059d424923819af9fc876ce4cd5c4274893acbb0a52b3f40'
BASE = json.loads(Path(__file__).with_name('example.json').read_text(encoding='utf8'))


def sheet(rows, header='타임스탬프'):
    out = io.StringIO(newline='')
    writer = csv.writer(out)
    writer.writerow([header, 'PA3 Score'])
    writer.writerows(rows)
    return out.getvalue()


class AggregateTests(unittest.TestCase):
    def test_real_payload_negative_score_and_no_flops_limit(self):
        p = dict(BASE, score=-51.32, lpips=1.2)
        entries = aggregate(sheet([('2026. 11. 29 오후 1:20:00', json.dumps(p))]), EVAL, MANIFEST, {})['entries']
        self.assertEqual(entries[0]['score'], -51.32)
        self.assertEqual(entries[0]['lpips'], 1.2)
        self.assertIsNone(entries[0]['flops_limit'])
        self.assertNotIn('client_id', entries[0])

    def test_malformed_rows_do_not_block_valid_and_english_header(self):
        bad = dict(BASE, score=10**400)
        wrong = dict(BASE, eval_config_sha256='0'*64)
        data = sheet([('11/29/2026 13:20:00', json.dumps(bad)),
                      ('11/29/2026 13:21:00', 'not json'),
                      ('11/29/2026 13:22:00', json.dumps(wrong)),
                      ('11/29/2026 13:23:00', json.dumps(BASE))], 'Timestamp')
        self.assertEqual(len(aggregate(data, EVAL, MANIFEST, {})['entries']), 1)

    def test_best_limit_and_budget(self):
        rows = []
        for i in range(11):
            p = dict(BASE, score=i, train_time_s=15000)
            rows.append((f'2026. 11. 29 오후 1:{i:02}:00', json.dumps(p)))
        p = dict(BASE, client_id='f'*32, score=5)
        rows.append(('2026. 11. 29 오후 1:20:00', json.dumps(p)))
        entries = aggregate(sheet(rows), EVAL, MANIFEST, {})['entries']
        self.assertEqual([e['score'] for e in entries], [9, 5])
        self.assertFalse(entries[0]['over_budget'])
        limited = aggregate(sheet(rows), EVAL, MANIFEST, {}, flops_limit=1)['entries']
        self.assertTrue(limited[0]['over_budget'])
        self.assertEqual(len(aggregate(sheet(rows), EVAL, MANIFEST, {'client_ids':['f'*32]})['entries']), 1)

    def test_invalid_header_and_missing_hash_fail_closed(self):
        with self.assertRaises(ValueError): aggregate('wrong\n', EVAL, MANIFEST, {})
        with self.assertRaises(ValueError): aggregate(sheet([]), '', MANIFEST, {})

    def test_sheet_controls(self):
        out = io.StringIO(newline='')
        writer = csv.writer(out)
        writer.writerow(['타임스탬프', 'PA3 Score', '공개 제외(제외 입력)', '닉네임 수정(선택)', '점수 수정(선택)'])
        writer.writerow(['2026. 11. 29 오후 1:20:00', json.dumps(BASE), '', '별명', '-12.5'])
        entries = aggregate(out.getvalue(), EVAL, MANIFEST, {})['entries']
        self.assertEqual((entries[0]['nickname'], entries[0]['score']), ('별명', -12.5))
        self.assertNotIn('_original_nickname', entries[0])
        for exclude, score in [('제외', ''), ('', 'NaN'), ('실수', '')]:
            out = io.StringIO(newline='')
            writer = csv.writer(out)
            writer.writerow(['타임스탬프', 'PA3 Score', '공개 제외(제외 입력)', '닉네임 수정(선택)', '점수 수정(선택)'])
            writer.writerow(['2026. 11. 29 오후 1:20:00', json.dumps(BASE), exclude, '', score])
            self.assertEqual(aggregate(out.getvalue(), EVAL, MANIFEST, {})['entries'], [])


if __name__ == '__main__':
    unittest.main()

