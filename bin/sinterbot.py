#!/usr/bin/env python3
import argparse
import logging
import re
import pathlib
import sys
from typing import Dict
import sinterbot
import sinterbot.sinterconf as config
from sinterbot.sinterconf import assignment_filename


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version="sinterbot %s" % sinterbot.__version__,
    )
    subparsers = parser.add_subparsers(dest="subcommand", required=True)

    # derange command
    derangeparser = subparsers.add_parser(
        "derange",
        help="Compute a valid assignment and write one file per santa to the output directory.",
    )
    derangeparser.add_argument(
        "-f", "--force", action="store_true", default=False, help="overwrite existing assignment files"
    )
    derangeparser.add_argument("path", help="Path to config file")
    derangeparser.add_argument(
        "-o",
        "--outdir",
        default=None,
        help="Directory to write assignment files to (default: a directory named after the config file, e.g. santas.conf -> santas/). Use --force to overwrite existing files.",
    )

    # view command
    viewparser = subparsers.add_parser(
        "view", help="Show the list of secret santa assignments from the output directory."
    )
    viewparser.add_argument("path", help="Path to config file")
    viewparser.add_argument(
        "-o",
        "--outdir",
        default=None,
        help="Directory to read assignment files from (default: a directory named after the config file).",
    )
    viewparser.add_argument(
        "-u",
        "--user",
        dest="name",
        help="Show only the recipient assigned to the given santa name(s).",
        action="append",
    )

    return parser.parse_args()


def parse_config(path: str) -> config.SinterConf:
    """
    Parse the config file at path. On failure log error and quit.
    """
    try:
        c = config.SinterConf.parse_and_validate(path)
    except FileNotFoundError:
        logging.error("Could not find file at path: %s" % path)
        sys.exit(1)
    except config.ValidateError as e:
        logging.error(e)
        sys.exit(1)
    except config.ParseError as e:
        logging.error("Parse error on line %d" % e.line)
        sys.exit(1)
    return c


def write_assignments(conf: config.SinterConf, force: bool, outdir: str) -> None:
    """
    Writes one file per santa into the directory at outdir. Each file is
    named after the santa and contains the name of their assigned
    recipient. Existing files are overwritten (a warning is printed first).
    """
    if conf.derangement is None:
        conf.derange()

    out = pathlib.Path(outdir).expanduser()
    out.mkdir(parents=True, exist_ok=True)

    # Warn about overwriting files from a previous run
    assignments = conf.get_assignments()
    existing = [
        santa.name
        for santa in assignments
        if (out / assignment_filename(santa.name)).exists()
    ]
    if existing and force:
        print(
            "Warning: output directory '%s' already contains assignment "
            "file(s): %s. Overwriting." % (outdir, ", ".join(existing))
        )
    elif existing and not force:
        print(
            "Warning: output directory '%s' already contains assignment "
            "file(s): %s. Use --force to overwrite." % (outdir, ", ".join(existing))
        )
        sys.exit(1)

    for santa, recipient in assignments.items():
        fpath = out / assignment_filename(santa.name)
        content = (
            "Hi %s,\n\n"
            "This year you are the randomly assigned secret santa for:\n\n"
            "    %s\n\n"
            "Merry Christmas!\n"
            "--\n"
            "Sinterbot\n"
        ) % (santa.name, recipient.name)
        fpath.write_text(content)
        print("Wrote assignment for %s to %s" % (santa.name, fpath))


def read_assignments(conf: config.SinterConf, outdir: str) -> Dict[str, str]:
    """
    Reads the assignment files written by write_assignments() and returns a
    dict mapping santa name -> recipient name. Raises FileNotFoundError if the
    output directory or any expected assignment file is missing.
    """
    out = pathlib.Path(outdir).expanduser()
    if not out.is_dir():
        raise FileNotFoundError("No assignments directory found at '%s'" % outdir)

    assignments: Dict[str, str] = {}
    for santa in conf.santas:
        fpath = out / assignment_filename(santa.name)
        if not fpath.exists():
            raise FileNotFoundError(
                "No assignment file for %s in '%s'" % (santa.name, outdir)
            )
        content = fpath.read_text()
        # The recipient is written on its own 4-space-indented line
        match = re.search(r"^    (.+)$", content, re.MULTILINE)
        if match is None:
            raise FileNotFoundError(
                "Could not parse assignment file %s" % fpath
            )
        assignments[santa.name] = match.group(1)
    return assignments


def default_outdir(config_path: str) -> str:
    """
    Returns the default output directory for a config file: a directory named
    after the config file (e.g. santas.conf -> santas/).
    """
    stem = pathlib.Path(config_path).stem
    if stem and not stem.startswith('.'):
        return stem
    return "assignments"


def derange(args: argparse.Namespace) -> None:
    path = args.path
    outdir = args.outdir if args.outdir is not None else default_outdir(path)
    c = parse_config(path)
    try:
        write_assignments(c, args.force, outdir)
    except config.ValidateError as e:
        logging.error(e)
        sys.exit(1)
    print(
        "Assignments written to %s. Each santa's file contains the name of their secret recipient."
        % outdir
    )


def view(args: argparse.Namespace) -> None:
    path = args.path
    outdir = args.outdir if args.outdir is not None else default_outdir(path)
    c = parse_config(path)
    if args.name:
        names = [n.casefold() for n in args.name]
    else:
        names = None
    try:
        secrets = read_assignments(c, outdir)
    except FileNotFoundError as e:
        logging.error(
            "%s. First run `sinterbot derange %s` to generate the assignments."
            % (e, path)
        )
        sys.exit(1)
    santas = secrets.items()
    # Find longest name
    max_len = 0
    for name, recip in santas:
        l = max(len(name), len(recip))
        if l > max_len:
            max_len = l
    print(
        "{:^{max_len}}  ->   {:^{max_len}}".format(
            "Santa", "Recipient", max_len=max_len + 3
        )
    )
    for name, recip in santas:
        if names is not None and name.casefold() not in names:
            continue
        print(
            "{:<{max_len}}  ->   {:<{max_len}}".format(
                name, recip, max_len=max_len + 3
            )
        )
    return


def main() -> None:
    args = parse_args()

    # Use a little introspection to dispatch subcommands directly to functions
    method = getattr(sys.modules[__name__], args.subcommand)
    method(args)


if __name__ == "__main__":
    main()
