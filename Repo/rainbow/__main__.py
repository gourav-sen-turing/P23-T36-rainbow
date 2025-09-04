# ----------------------------------------------------------------------
# rainbow, a command line colorizer
# Copyright (C) 2011-2017 Julien Nicoulaud <julien.nicoulaud@gmail.com>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.
# ----------------------------------------------------------------------

import sys
import logging
from logging import Formatter
import traceback

import rainbow
from . import LOGGER, DEFAULT_PATH, ENABLE_STDOUT, ENABLE_STDERR
from .cli import CommandLineParser
from .transformer import DummyTransformerBuilder, TransformerBuilder


def main(args=None):
    # Set up logging format
    formatter = Formatter('rainbow %(levelname)s: %(message)s')
    for handler in LOGGER.handlers:
        handler.setFormatter(formatter)

    # Add handler if none exists
    if not LOGGER.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(formatter)
        LOGGER.addHandler(handler)

    try:
        # Create transformer builders based on TTY/environment
        stdout_builder = TransformerBuilder() if ENABLE_STDOUT else DummyTransformerBuilder()
        stderr_builder = TransformerBuilder() if ENABLE_STDERR else DummyTransformerBuilder()

        errors = []

        def error_handler(error):
            errors.append(error)

        # Parse command line arguments
        parser = CommandLineParser(
            paths=DEFAULT_PATH,
            stdout_builder=stdout_builder,
            stderr_builder=stderr_builder,
            error_handler=error_handler
        )

        command = parser.parse_args(args)

        if command:
            # Handle non-fatal errors (e.g., config not found) as warnings
            for error in errors:
                sys.stderr.write("rainbow warning: " + error + "\n")
            return command.run()
        else:
            # If no command, it means there was a parsing error
            # Format error messages appropriately for main usage
            for error in errors:
                sys.stderr.write("rainbow error: " + error + "\n")
            sys.stderr.write("rainbow: Usage: " + parser.get_usage() + "\n")
            return 1

    except SystemExit as e:
        return e.code if e.code is not None else 0
    except Exception as e:
        # Print stack trace for unexpected errors
        traceback.print_exc()
        return 1
