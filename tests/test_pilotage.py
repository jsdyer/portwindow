import hashlib
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import check_pilotage as guide


class GuideTests(unittest.TestCase):
    def test_replacement_and_edits_require_review(self):
        links = dict(guide.Links(guide.PAGE.read_text()).links)
        docs = {links['guide']: f'<a href="{links["edition"]}">Guide</a>'.encode(),
                links['edition']: b'known PDF'}
        with patch.object(guide, 'DIGEST', hashlib.sha256(b'known PDF').hexdigest()):
            guide.check(docs.get)
            docs[links['edition']] = b'updated PDF'
            with self.assertRaisesRegex(ValueError, 'contents'):
                guide.check(docs.get)
            docs[links['guide']] = b'<a href="/Customer-Guide-next.pdf">New</a>' + docs[links['guide']]
            with self.assertRaisesRegex(ValueError, 'First listed'):
                guide.check(docs.get)
