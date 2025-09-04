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

import rainbow
from . import LOGGER, DEFAULT_PATH
from .cli import CommandLineParser
from .transformer import DummyTransformerBuilder


def main(args=None):
    # Set up logging format
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(Formatter('rainbow %(levelname)s: %(message)s'))
    LOGGER.addHandler(handler)
    LOGGER.setLevel(logging.WARNING)

    # Track errors and warnings
    errors = []
    warnings = []
    parser = None

    def error_handler(msg):
        if "Could not resolve config" in msg:
            # This is a warning, not an error
            warnings.append(msg)
            sys.stderr.write("rainbow warning: " + msg + "\n")
        else:
            errors.append(msg)
            sys.stderr.write("rainbow error: " + msg + "\n")
            if parser:
                # Print usage after error
                sys.stderr.write("rainbow: ")
                parser.print_usage(sys.stderr)

    try:
        # Parse command line arguments
        parser = CommandLineParser(
            paths=DEFAULT_PATH,
            error_handler=error_handler
        )

        # Load config from command line if present
        if args:
            parser.config_loader.load_config_from_command_line(
                args,
                parser.stdout_builder,
                parser.stderr_builder,
                error_handler
            )

        command = parser.parse_args(args)

        # Run the command
        if command:
            return command.run()
        else:
            # Error occurred during parsing
            parser.print_usage(sys.stderr)
            return 1

    except SystemExit as e:
        # Handle --print-path and --print-config-names which call sys.exit
        if parser and hasattr(parser, 'command') and parser.command:
            return parser.command.run()
        # Check if this was from an error
        if e.code == 1:
            return 1
        return e.code if e.code is not None else 0
    except Exception as e:
        # Handle unexpected errors
        import traceback
        traceback.print_exc()
        return 1
