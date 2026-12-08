#!/usr/bin/env python3
import argparse
import logging
import re
import pathlib
import sys
import sinterbot.sinterconf as config
from sinterbot.sinterconf import assignment_filename


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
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
        "view", help="Show the list of secret santa assignments."
    )
    viewparser.add_argument("path", help="Path to config file")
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
    c = parse_config(path)
    if args.name:
        names = [n.casefold() for n in args.name]
    else:
        names = None
    secrets = c.get_assignments()
    santas = secrets.items()
    # Find longest name
    max_len = 0
    for santa, recip in santas:
        l = max(len(santa.name), len(recip.name))
        if l > max_len:
            max_len = l
    print(
        "{:^{max_len}}  ->   {:^{max_len}}".format(
            "Santa", "Recipient", max_len=max_len + 3
        )
    )
    for santa, recip in santas:
        if names is not None and santa.name.casefold() not in names:
            continue
        print(
            "{:<{max_len}}  ->   {:<{max_len}}".format(
                santa.name, recip.name, max_len=max_len + 3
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
