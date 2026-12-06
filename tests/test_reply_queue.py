import os
import unittest
from test_woo_review_doctor import doctor, AS_OF, HEADER, row, run_cli, write_csv


class TestReplyQueue(unittest.TestCase):
    def test_sample_order_and_wait(self):
        _, output = run_cli(['examples/reviews.csv', '--as-of', '2026-11-18'])
        queue = output.split('Reply queue (oldest first):\n')[1].splitlines()[1:]
        self.assertEqual([line.split(' | ')[0] for line in queue],
                         ['R-106', 'R-107', 'R-102', 'R-110', 'R-105', 'R-101', 'R-101'])
        self.assertTrue(queue[0].endswith(' | 1 | 12.6'))
        self.assertTrue(queue[1].endswith(' | 1 | 12.6'))

    def test_dates_filters_and_stable_ties(self):
        body = HEADER + ''.join([
            row('missing', rating='1', date=''),
            row('future', rating='2', date='2026-11-19'),
            row('tie-first', rating='1', date='2026-11-17T03:00:00+03:00'),
            row('old', rating='2', date='2026-11-01'),
            row('tie-second', rating='1', date='2026-11-17T00:00:00Z'),
            row('invalid-date', rating='1', date='invalid'),
            row('replied', rating='1', replied='yes'),
            row('pending', rating='1', status='pending'),
            row('invalid-rating', rating='six'), row('positive', rating='5')])
        path = write_csv(body)
        self.addCleanup(os.unlink, path)
        _, output = run_cli([path, '--as-of', '2026-11-18', '--reply-days', '1'])
        queue = output.split('Reply queue (oldest first):\n')[1].splitlines()[1:]
        self.assertEqual([line.split(' | ')[0] for line in queue],
                         ['old', 'tie-first', 'tie-second', 'future', 'missing', 'invalid-date'])
        self.assertTrue(queue[-1].endswith(' | unknown'))
        self.assertTrue(queue[3].endswith(' | -1.0'))

    def test_no_queue_for_clean_input(self):
        _, output = run_cli(['examples/clean.csv', '--as-of', '2026-11-18'])
        self.assertNotIn('Reply queue', output)

    def test_text_render_does_not_change_json(self):
        reviews, findings = doctor.parse_csv('examples/reviews.csv', AS_OF)
        findings.extend(doctor.audit(reviews, AS_OF))
        summary = doctor.summarize(reviews, findings, AS_OF)
        before = doctor.render_json(reviews, findings, summary)
        original = list(reviews)
        doctor.render_text(reviews, findings, summary, AS_OF)
        self.assertEqual(doctor.render_json(reviews, findings, summary), before)
        self.assertEqual(reviews, original)
