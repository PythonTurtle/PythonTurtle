"""
Various helper functions used by PythonTurtle.
"""
import math
import os
import queue
import sys

try:
    from importlib import resources as importlib_resources
except ImportError:
    importlib_resources = None

import pythonturtle


def deg_to_rad(deg):
    """Convert degrees to radians."""
    return (deg * math.pi) / 180


def rad_to_deg(rad):
    """Convert radians to degrees."""
    return (rad / math.pi) * 180


def dump_queue(my_queue):
    """
    Empties all pending items in a queue and returns them in a list.
    """
    result = []

    while True:
        try:
            thing = my_queue.get(block=False)
            result.append(thing)
        except queue.Empty:
            return result


def resource_filename(filename):
    """
    Absolute path for a file assumed to be in resources folder.
    """
    if importlib_resources is not None and hasattr(
            importlib_resources, 'files'):
        return str(importlib_resources.files(pythonturtle).joinpath(
            'resources', filename))
    return os.path.join(
        os.path.dirname(pythonturtle.__file__), 'resources', filename)


def resource_string(filename):
    """Text from a resource file."""
    if importlib_resources is not None and hasattr(
            importlib_resources, 'files'):
        text = importlib_resources.files(pythonturtle).joinpath(
            'resources', filename).read_bytes()
        return text.decode()
    with open(resource_filename(filename), 'rb') as resource_file:
        return resource_file.read().decode()


def log(message):
    """A very simple logging function"""
    print(message)
    sys.stdout.flush()
