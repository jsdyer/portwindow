import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import ROOT, build, metadata


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        shutil.copytree(ROOT / "web", self.root / "web")
        shutil.copyfile(ROOT / "tool.json", self.root / "tool.json")
        shutil.copyfile(ROOT / "README.md", self.root / "README.md")

    def edit(self, **changes):
        tool = json.loads((self.root / "tool.json").read_text())
        tool.update(changes)
        (self.root / "tool.json").write_text(json.dumps(tool))

    def test_build_is_scoped_to_web_and_escapes_metadata(self):
        (self.root / "private.txt").write_text("must not publish")
        self.edit(title='<img src=x onerror="bad()">')
        build(self.root)
        page = (self.root / "dist/index.html").read_text()
        self.assertIn('&lt;img', page)
        self.assertNotIn('<img', page)
        self.assertNotIn('{{', page)
        self.assertRegex(page, r'href="\./style\.css\?v=[a-f0-9]{16}"')
        self.assertFalse((self.root / "dist/private.txt").exists())
        self.assertTrue((self.root / "dist/.nojekyll").exists())

    def test_fee_page_is_discoverable_and_versions_nested_assets(self):
        build(self.root)
        dist = self.root / 'dist'
        route = 'cruise-ship-pilotage-fees/'
        self.assertIn('./' + route, (dist / 'index.html').read_text())
        page = (dist / route / 'index.html').read_text()
        self.assertIn('href="https://coolcode.ca/portwindow/' + route + '"', page)
        self.assertNotIn('{{', page)
        self.assertIn('../style.css?v=', page)
        self.assertIn('./fees.mjs?v=', page)
        self.assertIn('../pilotage.mjs?v=', (dist / route / 'fees.mjs').read_text())

    def test_status_probe_must_match_each_port_even_when_overall_totals_match(self):
        status=self.root/'web/data/status.json'
        original=json.loads(status.read_text())
        original['ports'][0]['count']+=1
        original['ports'][1]['count']-=1
        status.write_text(json.dumps(original))
        with self.assertRaisesRegex(ValueError,'status probe disagree'):build(self.root)

    def test_port_exports_keep_coverage_and_only_matching_calls(self):
        build(self.root)
        capture = json.loads((self.root / 'web/data/index.json').read_text())
        for port in capture['ports']:
            feed = json.loads((self.root / 'dist/data/ports' / (port['code'] + '.json')).read_text())
            self.assertEqual(feed['status'], port['status'])
            for key in ('check_outcome','previous_notice','message'):
                self.assertEqual(feed.get(key),port.get(key) or None)
            self.assertEqual(feed['checked_at'], port['checked_at'])
            expected = [(c['ship'], c['date'], c.get('departure_at')) for c in capture['calls'] if c['port'] == port['code']]
            self.assertEqual([(c['ship'], c['date'], c['departure_at']) for c in feed['calls']], expected)
            self.assertEqual(len(expected), feed['count'])

    def test_static_graph_and_capture_share_a_stable_content_version(self):
        import re
        build(self.root)
        page=(self.root/'dist/index.html').read_text()
        version=re.search(r'app\.mjs\?v=([a-f0-9]{16})',page).group(1)
        app=(self.root/'dist/app.mjs').read_text()
        self.assertIn("'./model.mjs?v="+version+"'",app)
        self.assertIn("'./data/index.json?v="+version+"'",app)
        self.assertIn('style.css?v='+version,page)
        build(self.root)
        self.assertEqual((self.root/'dist/index.html').read_text(),page)
        model=self.root/'web/model.mjs'
        model.write_text(model.read_text()+'\n// Updated dependency\n')
        build(self.root)
        self.assertNotIn('app.mjs?v='+version,(self.root/'dist/index.html').read_text())

    def test_reporting_is_scoped_to_initialized_coolcode_tools(self):
        for owner, slug, enabled in [
            ("jsdyer", "coolcode-tool-template", False),
            ("another-owner", "my-tool", False),
            ("jsdyer", "my-tool", True),
        ]:
            with self.subTest(owner=owner, slug=slug):
                self.edit(id=slug, url=f"/{slug}/", source=f"https://github.com/{owner}/{slug}")
                build(self.root)
                page = (self.root / "dist/index.html").read_text()
                self.assertEqual('/assets/tool-metrics.js' in page, enabled)
                self.assertEqual(f'https://coolcode.ca/report/?tool={slug}' in page, enabled)
                self.assertNotIn("{{", page)

    def test_url_matches_tool_id(self):
        self.edit(url="/different/")
        with self.assertRaises(ValueError): metadata(self.root)

    def test_requires_a_source_sentence_and_a_guide_note(self):
        (self.root / "README.md").write_text("# A tool")
        with self.assertRaisesRegex(ValueError, "README note"):
            metadata(self.root)
        self.edit(data_info={"mode": "local", "detail": ""})
        with self.assertRaisesRegex(ValueError, "homepage card"):
            metadata(self.root)

    def test_browser_access_is_explicit(self):
        self.edit(access="install")
        with self.assertRaisesRegex(ValueError, "immediately usable"):
            metadata(self.root)

    def test_failed_build_keeps_existing_output(self):
        build(self.root)
        existing = (self.root / "dist/index.html").read_bytes()
        self.edit(source="javascript:bad()")
        with self.assertRaises(ValueError): build(self.root)
        self.assertEqual((self.root / "dist/index.html").read_bytes(), existing)


if __name__ == "__main__": unittest.main()
