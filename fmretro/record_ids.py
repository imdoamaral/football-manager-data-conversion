"""
record_ids.py
The db_random_id of the records we write. Drawn from a seeded generator, so that the same code and data give the same
file, byte for byte; each country has its own sequence. The ids still follow the order the records are made in: a new
record moves the ids after it, which is why fmretro.compare_builds ignores them.

    record_ids.restart("italy")      once, at the start of a build
    record_ids.new_record_id()       for each record
"""
import random

_generator = random.Random("fmretro")


def restart(name):
    """Start the sequence of one build (name: its country)."""
    _generator.seed(name)


def new_record_id():
    return _generator.randint(1, 999_999_999)
