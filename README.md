# Sinterbot
<img src="https://catswhisker.xyz/log/2020/12/7/deranged_sinterklaas/XmasStory.png" width=500 />

`sinterbot` is a little command line program (Python 3.5+) that helps to manage secret santa assignments. With `sinterbot` you can generate a valid secret santa assignment for a list of people and write each person's assigned gift recipient to a file named after them, without ever revealing to anybody (including the operator of `sinterbot`) the full secret list of assignments.

For some of the theory and motivation behind `sinterbot`, see my weblog post [Deranged Sinterklaas: The Math and Algorithms of Secret Santa](https://catswhisker.xyz/log/2020/12/7/deranged_sinterklaas/)

`sinterbot` allows specifying some extra constraints such as minimum cycle length or a blacklist of people who should not be assigned to each other.

## Installation

Use the package manager [pip](https://pip.pypa.io/en/stable/) to install sinterbot.

```bash
pip install sinterbot
```

## Usage

First create a config file with a list of participants' names, one per line. The config file may also specify constraints for minimum cycle length and a blacklist. See [sample.conf](https://github.com/cristoper/sinterbot/blob/master/sample.conf) for a full example:

```santas.conf
# santas.conf
Santa A
Santa B
Santa C
Santa D
Santa E
```

Santa names must be unique.

Then run `sinterbot derange santas.conf` to compute a valid assignment and write one file per santa to an output directory:

```sh
$ sinterbot derange santas.conf
Wrote assignment for Santa A to santas/Santa A.txt
Wrote assignment for Santa B to santas/Santa B.txt
Wrote assignment for Santa C to santas/Santa C.txt
Wrote assignment for Santa D to santas/Santa D.txt
Wrote assignment for Santa E to santas/Santa E.txt
Assignments written to santas/. Each santa's file contains the name of their secret recipient.
```

The output directory defaults to a directory named after the config file (e.g. `santas.conf` → `santas/`); pass `-o` to choose a different one. Each file is named after a santa and contains the name of their secret recipient — distribute each file to its santa (and try not to read them yourself!).

Running `sinterbot derange` again on the same output directory will refuse to overwrite the existing assignment files; pass `--force` to overwrite them with a fresh random assignment.

If you want, you can also view the secret santa assignments with `sinterbot view santas.conf`. This reads the assignment files from the output directory (the same directory `derange` wrote to, or the one given with `-o`), and displays them in a compact format. (However, if you're a participant that would ruin the suprise for you!)

To get full usage info run `sinterbot --help`. You can also pass `--help` to each subcommand:
```sh
$ sinterbot --help
usage: sinterbot [-h] {derange,view} ...

positional arguments:
  {derange,view}
    derange             Compute a valid assignment and write one file per
                        santa to the output directory.
    view                Show the list of secret santa assignments.

optional arguments:
  -h, --help            show this help message and exit
```

## v1 and email support

The original version of this tool allowed automatically emailing assignments
to secret santas so that the facilitator wouldn't even need to do that. But
email/smtp is not really easy to set up especially with reliable deliverability.

v2 removes the email/smtp feature completely. Instead, it generates all
assignments as files named after the gifter with their assigned recipient in
the file contents. That way a facilitator can simply run:

sinterbot santas.conf

then email the generated files in `assignments/` to each person. They could, of course, script up an
email sender if they want to.

If you do want the version that supports email, use the [smtp](https://github.com/cristoper/sinterbot/tree/smtp) branch.


## Feedback

Please feel free to use the Github [issues](https://github.com/cristoper/sinterbot/issues) to report bugs, ask questions, or make suggestions.

## Hacking

Clone repo:
```sh
$ git clone https://github.com/cristoper/sinterbot.git
$ cd sinterbot/
```

Run tests:
```sh
$ python -m unittest discover
```

Check types:
```sh
mypy sinterbot/*.py bin/*.py
```

## License
[MIT](https://choosealicense.com/licenses/mit/)
