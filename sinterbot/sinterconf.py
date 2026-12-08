import logging
import pathlib
import re
from typing import Dict, Iterator, List, Optional, Tuple

from sinterbot import algorithms as algo

# TODO enable/disable logging
log = logging.getLogger(__name__)


class ParseError(Exception):
    """Used for exceptions raised during parsing"""

    def __init__(self, lineno: int):
        self.line = lineno


class ValidateError(Exception):
    """Used for exceptions during validation"""

    def __init__(self, msg: str = ""):
        self.msg = msg

    def __str__(self) -> str:
        return self.msg


Blacklist_T = List[Tuple[str, str]]


def assignment_filename(name: str) -> str:
    """
    Returns a safe filename (based on a santa's name) for use in the
    assignments output directory.
    """
    safe = re.sub(r"[^\w .()-]+", "_", name).strip()
    if not safe:
        safe = "santa"
    return safe + ".txt"


class Blacklist:
    def __init__(self) -> None:
        self.list: Blacklist_T = []
        self._iterindex = 0

    def __len__(self) -> int:
        return len(self.list)

    def __getitem__(self, key: int) -> Tuple[str, str]:
        return self.list[key]

    def __iter__(self) -> "Blacklist":
        return self

    def __next__(self) -> Tuple[str, str]:
        try:
            result = self.list[self._iterindex]
        except IndexError:
            raise StopIteration
        self._iterindex += 1
        return result

    def __repr__(self) -> str:
        s = "%s: {" % self.__class__.__name__
        for i, pair in enumerate(self.list):
            if i > 0:
                s += ", "
            s += "(" + ", ".join(pair) + ")"
        s += "}"
        return s

    def add_pair(self, pair: Tuple[str, str]) -> None:
        self.list.append(pair)


class Santa:
    def __init__(self, name: str) -> None:
        self.name = name

    def __repr__(self) -> str:
        return "%s %s" % (self.__class__.__name__, self.name)

    def __str__(self) -> str:
        return self.name


class SantaList:
    def __init__(self, santas: Optional[List[Santa]] = None):
        if santas is None:
            santas = []
        self.santas = santas

    def __len__(self) -> int:
        return len(self.santas)

    def __contains__(self, name: str) -> bool:
        return name in self.names()

    def __getitem__(self, key: int) -> Santa:
        return self.santas[key]

    def __iter__(self) -> Iterator[Santa]:
        return iter(self.santas)

    def names(self) -> List[str]:
        """Return list of all santa names"""
        return [santa.name for santa in self.santas]

    def add(self, santa: Santa) -> None:
        self.santas.append(santa)


class SinterConf:
    """
    Should use the parse_and_validate() factory method instead of initializing directly
    """

    def __init__(self, path: str) -> None:
        self.path = path

        # Set defaults
        self.derangement: Optional[algo.Permutation] = None
        self.mincycle = 2  # minimum cycle length constraint
        self.santas = SantaList()
        self.bl = Blacklist()

    @staticmethod
    def parse_and_validate(path: str) -> "SinterConf":
        """Factory which parses and validates the config file at path"""
        c = SinterConf(path)
        c.parse()
        c.validate()
        return c

    def bl_to_numeric(self) -> algo.Blacklist:
        """
        Returns blacklist (list of tuple of santa names) as a
        algorithms.Blacklist (list of tuple of integers)
        """
        names = self.santas.names()
        numeric: algo.Blacklist = []
        for pair in self.bl.list:
            numeric.append((names.index(pair[0]), names.index(pair[1])))
        return numeric

    def derange(self) -> Optional[algo.Permutation]:
        """
        Creates a derangement of santas and stores it in the derangement
        instance variable. You must call parse() and should call validate() (or
        parse_and_validate()) before creating the derangement.
        """
        n = len(self.santas)
        if n < 2:
            return None
        bl = self.bl_to_numeric()
        try:
            self.derangement = algo.constrained(n, self.mincycle, bl)
        except algo.NoDerangementError:
            raise ValidateError(
                "No valid assignment could be found. The constraints "
                "(mincycle=%d, %d blacklist pair(s)) may be unsatisfiable "
                "for %d santas. Try lowering mincycle or removing blacklist "
                "entries." % (self.mincycle, len(self.bl), n)
            )
        return self.derangement

    def get_assignments(self) -> Dict[Santa, Santa]:
        """
        Returns a dict of secret santa assignments based on the value of
        self.derangement. If self.derangement is empty, get_assignments will
        first call derange() to populate it.
        """
        if self.derangement is None:
            self.derange()
        assert self.derangement is not None  # make mypy happy
        assignment = {}
        for santa, recipient in enumerate(self.derangement):
            assignment[self.santas[santa]] = self.santas[recipient]
        return assignment

    def validate(self) -> None:
        """
        Raises an exception of type ValidateError (with informative __str__) if
        this ConfFile fails its consistency checks.
        """
        n = len(self.santas)
        if n < 2:
            raise ValidateError("Config file must list at least two santas")

        if self.mincycle < 2:
            log.error("mincycle set to %d. Using default value of 2." % self.mincycle)
            self.mincycle = 2

        if self.mincycle > n:
            raise ValidateError(
                "mincycle (%d) is greater than number of santas (%d)."
                % (self.mincycle, n)
            )

        # make sure all santas have unique names
        names = [name.casefold() for name in self.santas.names()]
        if len(names) != len(set(names)):
            raise ValidateError("All santa names must be unique")

        # make sure the black list contains only names listed as santas
        all_names = [name.casefold() for name in self.santas.names()]
        for pair in self.bl.list:
            for name in pair:
                if name.casefold() not in all_names:
                    raise ValidateError(
                        "Black list contains name not listed in santas: %s" % name
                    )

        # validate derangement against constraints
        if self.derangement:
            if len(self.derangement) != n:
                raise ValidateError(
                    "Derangement length does not match length of santa list"
                )

            try:
                valid = algo.check_constraints(
                    self.derangement, self.mincycle, self.bl_to_numeric()
                )
            except ValueError:
                # something wrong with derangement values
                raise ValidateError(
                    "Derangement fails validation: %s" % repr(self.derangement)
                )
            if not valid:
                raise ValidateError(
                    "Derangement fails validation: %s" % repr(self.derangement)
                )

    def parse(self) -> None:
        """Parses the file at self.path and populates instance variables.

        The config file is a list of santa names, one per line. Blank lines
        and lines starting with '#' are ignored. Two optional directives are
        supported:

            mincycle:N        minimum cycle length constraint (default 2)
            !:name1,name2     blacklist constraint (santas not assigned to
                              each other)

        Does not validate settings (for that see `validate()`)
        """

        with pathlib.Path(self.path).expanduser().open(mode="r") as f:
            for lineno, line in enumerate(f, start=1):
                line = line.strip()
                if not line or line.startswith("#"):
                    continue

                prefix, sep, val = line.partition(":")
                prefix = prefix.casefold()

                if not sep:
                    # plain line: a santa name
                    self.santas.add(Santa(line))
                elif prefix == "mincycle":
                    try:
                        self.mincycle = int(val.strip())
                    except ValueError:
                        log.error(
                            "Parse error on line %d: invalid mincycle value: %s"
                            % (lineno, val)
                        )
                        raise ParseError(lineno)
                elif prefix == "!":
                    # blacklists are given as comma separated pairs with
                    # optional space after comma: "name1,name2"
                    parts = val.split(",", 1)
                    if len(parts) != 2:
                        log.error(
                            "Parse error on line %d: blacklist must be a comma separated pair"
                            % lineno
                        )
                        raise ParseError(lineno)
                    self.bl.add_pair((parts[0].strip(), parts[1].strip()))
                else:
                    log.error(
                        "Parse error on line %d: unrecognized directive: %s"
                        % (lineno, prefix)
                    )
                    raise ParseError(lineno)

