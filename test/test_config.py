import unittest
import shutil
import tempfile
import os
import sys
import sinterbot.sinterconf as config
from sinterbot.sinterconf import assignment_filename
from bin.sinterbot import write_assignments
import bin.sinterbot as cli

TESTDIR = 'test/'

class TestParse(unittest.TestCase):
    def test_successful_parse(self):
        c = config.SinterConf.parse_and_validate(TESTDIR+'test.conf')
        self.assertEqual(c.mincycle, 3)
        self.assertEqual(len(c.bl.list), 2)
        self.assertEqual(len(c.santas.santas), 5)
        self.assertEqual(len(c.santas.names()), 5)

    def test_names_only(self):
        """Test that a config with just names parses fine"""
        c = config.SinterConf.parse_and_validate(TESTDIR+'namesonly.conf')
        self.assertEqual(c.mincycle, 2)
        self.assertEqual(len(c.bl.list), 0)
        self.assertEqual(len(c.santas.santas), 3)

    def test_wrong_blacklist(self):
        """Test that typo in blacklist raises exception"""
        with self.assertRaises(config.ValidateError):
            config.SinterConf.parse_and_validate(TESTDIR+'wrongbl.conf')

    def test_big_mincycle(self):
        """Test that a mincycle > n will not validate"""
        with self.assertRaises(config.ValidateError):
            config.SinterConf.parse_and_validate(TESTDIR+'bigm.conf')

    def test_infeasible_constraints(self):
        """Test that unsatisfiable constraints raise ValidateError, not hang"""
        c = config.SinterConf.parse_and_validate(TESTDIR+'infeasible.conf')
        with self.assertRaises(config.ValidateError):
            c.derange()

    def test_duplicate_names(self):
        """Test that duplicate santa names do not validate"""
        with self.assertRaises(config.ValidateError):
            config.SinterConf.parse_and_validate(TESTDIR+'dups.conf')

    def test_too_few_santas(self):
        """Test that fewer than two santas does not validate"""
        with self.assertRaises(config.ValidateError):
            config.SinterConf.parse_and_validate(TESTDIR+'single.conf')

    def test_malformed_line(self):
        """Test that malformed config file raises exception"""
        with self.assertRaises(config.ParseError) as err:
            c = config.SinterConf(TESTDIR+'malformed.conf')
            c.parse()
        self.assertEqual(err.exception.line, 4)

class TestWriteAssignments(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.c = config.SinterConf.parse_and_validate(TESTDIR+'test.conf')

    def tearDown(self):
        shutil.rmtree(self.tmpdir)

    def test_write_assignments(self):
        """Test that one file per santa is written with correct content"""
        write_assignments(self.c, False, self.tmpdir)
        assignments = self.c.get_assignments()
        self.assertEqual(len(assignments), 5)
        for santa, recipient in assignments.items():
            fpath = os.path.join(self.tmpdir, assignment_filename(santa.name))
            self.assertTrue(os.path.exists(fpath))
            with open(fpath) as f:
                content = f.read()
            self.assertIn(santa.name, content)
            self.assertIn(recipient.name, content)

    def test_overwrite_with_force(self):
        """Test that --force overwrites existing files (with a warning)"""
        write_assignments(self.c, True, self.tmpdir)
        # second run: different derangement, files should be overwritten
        self.c.derangement = None
        write_assignments(self.c, True, self.tmpdir)
        assignments = self.c.get_assignments()
        for santa in assignments:
            fpath = os.path.join(self.tmpdir, assignment_filename(santa.name))
            self.assertTrue(os.path.exists(fpath))
            with open(fpath) as f:
                content = f.read()
            self.assertIn(assignments[santa].name, content)

    def test_no_force_refuses_to_overwrite(self):
        """Test that without --force, existing files are left untouched and
        the program exits with an error"""
        write_assignments(self.c, False, self.tmpdir)
        # record original file contents
        original = {}
        for santa in self.c.get_assignments():
            fpath = os.path.join(self.tmpdir, assignment_filename(santa.name))
            with open(fpath) as f:
                original[fpath] = f.read()
        # second run without --force should refuse
        self.c.derangement = None
        with self.assertRaises(SystemExit):
            write_assignments(self.c, False, self.tmpdir)
        # files must be unchanged
        for fpath, content in original.items():
            with open(fpath) as f:
                self.assertEqual(f.read(), content)

    def test_no_force_first_run_ok(self):
        """Test that a first run (no existing files) works without --force"""
        write_assignments(self.c, False, self.tmpdir)
        for santa in self.c.get_assignments():
            fpath = os.path.join(self.tmpdir, assignment_filename(santa.name))
            self.assertTrue(os.path.exists(fpath))

    def test_read_assignments_roundtrip(self):
        """Test that read_assignments returns exactly what was written"""
        write_assignments(self.c, False, self.tmpdir)
        expected = {s.name: r.name for s, r in self.c.get_assignments().items()}
        self.assertEqual(cli.read_assignments(self.c, self.tmpdir), expected)

    def test_read_assignments_missing_dir(self):
        """Test that reading a nonexistent output dir raises FileNotFoundError"""
        with self.assertRaises(FileNotFoundError):
            cli.read_assignments(self.c, os.path.join(self.tmpdir, 'nope'))

    def test_read_assignments_missing_file(self):
        """Test that a missing assignment file raises FileNotFoundError"""
        write_assignments(self.c, False, self.tmpdir)
        # remove one santa's file
        santa = self.c.santas[0]
        os.remove(os.path.join(self.tmpdir, assignment_filename(santa.name)))
        with self.assertRaises(FileNotFoundError):
            cli.read_assignments(self.c, self.tmpdir)


class TestDefaultOutdir(unittest.TestCase):
    def test_default_outdir(self):
        """Test that the default output dir is named after the config file"""
        self.assertEqual(cli.default_outdir('santas.conf'), 'santas')
        self.assertEqual(cli.default_outdir('confs/xmas2020.conf'), 'xmas2020')
        self.assertEqual(cli.default_outdir('.conf'), 'assignments')


class TestParseArgs(unittest.TestCase):
    def test_version_flag(self):
        """Test that -v/--version prints the version and exits"""
        import sinterbot
        old_argv = sys.argv
        try:
            for flag in ('-v', '--version'):
                sys.argv = ['sinterbot', flag]
                with self.assertRaises(SystemExit) as ctx:
                    cli.parse_args()
                self.assertEqual(ctx.exception.code, 0)
        finally:
            sys.argv = old_argv
        self.assertTrue(sinterbot.__version__)

    def test_outdir_default(self):
        """Test that --outdir defaults to None (resolved from config path)"""
        old_argv = sys.argv
        try:
            sys.argv = ['sinterbot', 'derange', 'x.conf']
            self.assertIsNone(cli.parse_args().outdir)
        finally:
            sys.argv = old_argv

    def test_force_flag(self):
        """Test that the derange subcommand parses --force/-f"""
        old_argv = sys.argv
        try:
            sys.argv = ['sinterbot', 'derange', 'x.conf']
            self.assertFalse(cli.parse_args().force)
            sys.argv = ['sinterbot', 'derange', 'x.conf', '--force']
            self.assertTrue(cli.parse_args().force)
            sys.argv = ['sinterbot', 'derange', '-f', 'x.conf']
            self.assertTrue(cli.parse_args().force)
        finally:
            sys.argv = old_argv

class TestFilename(unittest.TestCase):
    def test_filename_sanitize(self):
        self.assertEqual(assignment_filename('Santa A'), 'Santa A.txt')
        self.assertEqual(assignment_filename('Bob/“the builder”'), 'Bob_the builder_.txt')
        self.assertEqual(assignment_filename('...'), '....txt')

if __name__ == '__main__':
    unittest.main()
