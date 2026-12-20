"""Tests for the easy-flowchart skill. Run: python3 -m unittest discover -s tests -v"""
import glob
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_DIR = os.path.join(ROOT, 'skills', 'easy-flowchart')


def load_tool():
    spec = importlib.util.spec_from_file_location('fprg_tool', os.path.join(SKILL_DIR, 'scripts', 'fprg_tool.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T = load_tool()
EXAMPLES = ('assets/example_even_sum.fprg', 'assets/example_checkout_discount.fprg',
            'assets/example_scores_array.fprg', 'assets/example_scooter_start.fprg',
            '../../tests/fixtures/patterns.fprg')


def read(rel):
    with open(os.path.join(SKILL_DIR, rel), encoding='utf-8') as f:
        return f.read()


class Examples(unittest.TestCase):
    def setUp(self):
        T.set_theme('flowgorithm')

    def test_examples_are_clean(self):
        for name in EXAMPLES:
            r = T.process(read(name))
            self.assertIsNone(r['fatal'], name)
            self.assertEqual(r['errors'], [], name)
            self.assertEqual(r['warnings'], [], name)
            self.assertIn('<svg', r['svg'])

    def test_normalized_output_is_stable(self):
        r1 = T.process(read('assets/example_checkout_discount.fprg'))
        r2 = T.process(r1['xml'])
        strip = lambda x: re.sub(r'name="saved" value="[^"]*"', '', x)
        self.assertEqual(strip(r1['xml']), strip(r2['xml']))


class Repair(unittest.TestCase):
    def test_broken_llm_output(self):
        r = T.process(read('assets/broken_llm_output.md'))
        self.assertIsNone(r['fatal'])
        joined = ' '.join(r['notes'])
        self.assertIn('auto-escaped', joined)
        self.assertIn('variables', joined)
        self.assertIn('<body>', joined)
        self.assertIn('fileversion="3.0"', r['xml'])
        self.assertNotIn('<body>\n                    <output', r['xml'].split('<while')[1])
        msgs = ' '.join(e['text'] for e in r['errors'])
        self.assertIn('"total"', msgs)  # undeclared variable is reported, not hidden

    def test_fatal_on_garbage(self):
        r = T.process('this is not xml')
        self.assertTrue(r['fatal'])

    def test_if_gets_then_and_else(self):
        src = ('<flowgorithm fileversion="3.0"><attributes/><function name="Main" type="None" variable="">'
               '<parameters/><body><declare name="x" type="Integer"/>'
               '<if expression="x &gt; 0"><then/></if></body></function></flowgorithm>')
        r = T.process(src)
        self.assertIn('<else/>', r['xml'])


class Lint(unittest.TestCase):
    def lint_msgs(self, body):
        src = ('<flowgorithm fileversion="3.0"><attributes/><function name="Main" type="None" variable="">'
               '<parameters/><body>%s</body></function></flowgorithm>' % body)
        r = T.process(src)
        return [e['text'] for e in r['errors']], [w['text'] for w in r['warnings']]

    def test_single_equals_warns(self):
        e, w = self.lint_msgs('<declare name="x" type="Integer"/><if expression="x = 1"><then/><else/></if>')
        self.assertTrue(any('single "="' in m for m in w))

    def test_input_without_prompt_warns(self):
        e, w = self.lint_msgs('<declare name="x" type="Integer"/><input variable="x"/>')
        self.assertTrue(any('not preceded' in m for m in w))

    def test_undeclared_variable_errors(self):
        e, w = self.lint_msgs('<assign variable="y" expression="1"/>')
        self.assertTrue(any('"y"' in m for m in e))

    def test_return_variable_declared_in_body_is_ok(self):
        r = T.process(read('assets/example_checkout_discount.fprg'))
        self.assertFalse([e for e in r['errors'] if 'more than once' in e['text']])


class Themes(unittest.TestCase):
    def tearDown(self):
        T.set_theme('flowgorithm')

    def test_default_theme_has_per_element_colours(self):
        T.set_theme('flowgorithm')
        svg = T.process(read('assets/example_checkout_discount.fprg'))['svg']
        for cls in ('fc-declare', 'fc-input', 'fc-output', 'fc-assign', 'fc-if', 'fc-while', 'fc-call', 'fc-terminal'):
            self.assertIn('.%s{' % cls, svg)
        self.assertNotIn('#c81e1e', svg)

    def test_classic_red_still_available(self):
        T.set_theme('classic-red')
        svg = T.process(read('assets/example_even_sum.fprg'))['svg']
        self.assertIn('#c81e1e', svg)

    def test_default_text_contrast_meets_aa(self):
        T.set_theme('flowgorithm')
        for role, ratio in T.contrast_report().items():
            self.assertGreaterEqual(ratio, 4.5, role)


class SkillPackage(unittest.TestCase):
    def test_frontmatter_follows_agent_skills_spec(self):
        s = read('SKILL.md')
        fm = s.split('---')[1]
        name = re.search(r'^name:\s*(\S+)', fm, re.M).group(1)
        desc = re.search(r'^description:\s*(.+)', fm, re.M).group(1)
        self.assertEqual(name, os.path.basename(SKILL_DIR))
        self.assertRegex(name, r'^[a-z0-9]+(-[a-z0-9]+)*$')
        self.assertLessEqual(len(name), 64)
        self.assertTrue(0 < len(desc) <= 1024)
        self.assertLessEqual(s.count('\n'), 500)

    def test_files_referenced_by_skill_exist(self):
        s = read('SKILL.md')
        for rel in re.findall(r'`((?:references|scripts|assets)/[^`\s]+)`', s):
            self.assertTrue(glob.glob(os.path.join(SKILL_DIR, rel)), rel)

    def test_no_em_dash_in_skill_files(self):
        for base, _, names in os.walk(SKILL_DIR):
            for n in names:
                if n.endswith(('.md', '.py', '.fprg')):
                    with open(os.path.join(base, n), encoding='utf-8') as f:
                        self.assertNotIn('\u2014', f.read(), n)


class Safety(unittest.TestCase):
    def test_doctype_and_entity_rejected(self):
        bad = '<?xml version="1.0"?><!DOCTYPE a [<!ENTITY x "y">]><flowgorithm fileversion="3.0"/>'
        r = T.process(bad)
        self.assertIn('not allowed', r['fatal'])


class Labels(unittest.TestCase):
    def tearDown(self):
        T.YES, T.NO = T.LABELS['en']

    def test_default_labels_are_english(self):
        self.assertEqual(T.LABELS['en'], ('Yes', 'No'))
        self.assertEqual((T.YES, T.NO), ('Yes', 'No'))
        svg = T.process(read('assets/example_even_sum.fprg'))['svg']
        self.assertIn('>Yes<', svg)
        self.assertNotIn('>Ya<', svg)

    def test_indonesian_labels_on_request(self):
        T.YES, T.NO = T.LABELS['id']
        svg = T.process(read('assets/example_even_sum.fprg'))['svg']
        self.assertIn('>Ya<', svg)


class Cli(unittest.TestCase):
    TOOL = os.path.join(SKILL_DIR, 'scripts', 'fprg_tool.py')

    def run_tool(self, *args, stdin=None):
        return subprocess.run([sys.executable, '-I', self.TOOL, *args], input=stdin,
                              capture_output=True, text=True)

    def test_exit_zero_and_files(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.run_tool(os.path.join(SKILL_DIR, 'assets/example_even_sum.fprg'), '--out-dir', d)
            self.assertEqual(p.returncode, 0, p.stderr)
            rep = json.loads(p.stdout)
            self.assertTrue(rep['ok'])
            self.assertTrue(any(f.endswith('.fprg') for f in rep['files']))
            self.assertTrue(any(f.endswith('.svg') for f in rep['files']))
            self.assertIn('text_contrast', rep)

    def test_exit_one_on_lint_error(self):
        src = ('<flowgorithm fileversion="3.0"><attributes/><function name="Main" type="None" variable="">'
               '<parameters/><body><assign variable="y" expression="1"/></body></function></flowgorithm>')
        with tempfile.TemporaryDirectory() as d:
            p = self.run_tool('-', '--out-dir', d, stdin=src)
            self.assertEqual(p.returncode, 1)
            self.assertFalse(json.loads(p.stdout)['ok'])

    def test_exit_two_on_garbage_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.run_tool('-', '--out-dir', d, stdin='not xml')
            self.assertEqual(p.returncode, 2)
            self.assertEqual(os.listdir(d), [])

    def test_palette_override(self):
        with tempfile.TemporaryDirectory() as d:
            pal = os.path.join(d, 'p.json')
            with open(pal, 'w') as f:
                json.dump({'assign': '#123456'}, f)
            p = self.run_tool(os.path.join(SKILL_DIR, 'assets/example_even_sum.fprg'),
                              '--out-dir', d, '--palette', pal)
            self.assertEqual(p.returncode, 0, p.stderr)
            with open(os.path.join(d, 'Sum-of-even-numbers.svg')) as f:
                self.assertIn('#123456', f.read())

    def test_png_written_when_backend_available(self):
        import shutil
        try:
            import cairosvg  # noqa: F401
            has = True
        except Exception:
            has = bool(shutil.which('rsvg-convert') or shutil.which('inkscape'))
        if not has:
            self.skipTest('no PNG backend installed')
        with tempfile.TemporaryDirectory() as d:
            p = self.run_tool(os.path.join(SKILL_DIR, 'assets/example_even_sum.fprg'), '--out-dir', d, '--png')
            self.assertTrue(any(f.endswith('.png') for f in json.loads(p.stdout)['files']))
            self.assertTrue(os.path.getsize(os.path.join(d, 'Sum-of-even-numbers.png')) > 1000)

    def test_estimated_roles_disclosed_and_override_removes_them(self):
        p = self.run_tool(os.path.join(SKILL_DIR, 'assets/example_even_sum.fprg'), '--out-dir', tempfile.mkdtemp())
        rep = json.loads(p.stdout)
        self.assertIn('assign', rep['estimated_roles'])
        self.assertTrue(any('estimates' in n for n in rep['notes']))
        with tempfile.TemporaryDirectory() as d:
            pal = os.path.join(d, 'p.json')
            with open(pal, 'w') as f:
                json.dump({'assign': '#123456'}, f)
            rep = json.loads(self.run_tool(os.path.join(SKILL_DIR, 'assets/example_even_sum.fprg'),
                                           '--out-dir', d, '--palette', pal).stdout)
            self.assertNotIn('assign', rep['estimated_roles'])
        rep = json.loads(self.run_tool(os.path.join(SKILL_DIR, 'assets/example_even_sum.fprg'),
                                       '--out-dir', tempfile.mkdtemp(), '--theme', 'classic-red').stdout)
        self.assertEqual(rep['estimated_roles'], [])

    def test_shipped_palettes_match_themes(self):
        for name in ('flowgorithm', 'classic-red'):
            p = self.run_tool('x', '--theme', name, '--dump-palette')
            self.assertEqual(p.returncode, 0, p.stderr)
            with open(os.path.join(SKILL_DIR, 'assets', 'palettes', name + '.json')) as f:
                self.assertEqual(json.loads(p.stdout), json.load(f), name)


class Accessibility(unittest.TestCase):
    def test_svg_has_role_title_and_desc(self):
        svg = T.process(read('assets/example_scores_array.fprg'))['svg']
        self.assertIn('role="img"', svg)
        self.assertIn('<desc id="fc-desc">', svg)
        self.assertRegex(svg, r'<desc id="fc-desc">Flowchart &quot;.+&quot;: \d+ steps? in \d+ function')


class RepairAttrs(unittest.TestCase):
    def test_ampersand_and_inner_quotes(self):
        src = ('<flowgorithm fileversion="3.0"><attributes/><function name="Main" type="None" variable="">'
               '<parameters/><body><output expression=""Tom & Jerry"" newline="True"/></body></function></flowgorithm>')
        r = T.process(src)
        self.assertIsNone(r['fatal'])
        self.assertIn('auto-escaped', ' '.join(r['notes']))
        self.assertIn('&amp;', r['xml'])


class Docs(unittest.TestCase):
    def test_no_em_dash_in_repo_text(self):
        banned = ('\u2014',)
        for base, dirs, names in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in ('.git', '__pycache__', 'dist')]
            for n in names:
                if n.endswith(('.md', '.py', '.json', '.yml', '.fprg')):
                    with open(os.path.join(base, n), encoding='utf-8') as f:
                        txt = f.read()
                    for b in banned:
                        self.assertNotIn(b, txt, os.path.join(base, n))

    def test_versions_agree(self):
        with open(os.path.join(ROOT, '.claude-plugin', 'plugin.json')) as f:
            v = json.load(f)['version']
        self.assertIn('version: "%s"' % v, read('SKILL.md'))
        with open(os.path.join(ROOT, 'CHANGELOG.md')) as f:
            self.assertIn('## ' + v, f.read())

    def test_compact_prompt_fits_chatgpt_limit(self):
        with open(os.path.join(ROOT, 'prompts', 'compact-1500.md'), encoding='utf-8') as f:
            self.assertLessEqual(len(f.read()), 1500)


if __name__ == '__main__':
    unittest.main()
