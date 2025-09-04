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
from optparse import OptionParser, OptionGroup, BadOptionError, AmbiguousOptionError

from . import LOGGER, VERSION, DEFAULT_PATH
from .config import ConfigLoader
from .filter import FILTER_GROUPS, FILTERS_BY_LONG_OPTION
from .transformer import TransformerBuilder, IdentityTransformer
from .command.stdin import STDINCommand
from .command.execute import ExecuteCommand
from .command.print_path import PrintPathCommand
from .command.print_config_names import PrintConfigNamesCommand


class CommandLineParser(OptionParser):
    def __init__(self,
                 paths=None,
                 stdout_builder=None,
                 stderr_builder=None,
                 error_handler=lambda error: None):
        OptionParser.__init__(self, usage='%prog [options] -- command [args...] ',
                              version='%prog ' + VERSION,
                              description='Colorize command output using patterns.')
        self.disable_interspersed_args()
        self.formatter.max_help_position = 50
        self.formatter.width = 150
        self.command = None
        self.config_loader = ConfigLoader(paths)
        self.stdout_builder = stdout_builder or TransformerBuilder()
        self.stderr_builder = stderr_builder or TransformerBuilder()
        self.error_handler = error_handler
        self.add_option('-f',
                        '--config',
                        action='callback',
                        callback=self.handle_config_option,
                        type='string',
                        help='Load a config file defining patterns. '
                             'This option can be called several times.')
        self.add_option('-v',
                        '--verbose',
                        action='callback',
                        callback=self.handle_verbosity_option,
                        help='Turn on verbose mode. '
                             'This option can be called several times to increase the verbosity level.')
        self.add_option('--print-path',
                        action='callback',
                        callback=self.handle_print_path_option,
                        help='Print config paths.')
        self.add_option('--print-config-names',
                        action='callback',
                        callback=self.handle_print_config_names_option,
                        help='Print config names.')
        self.add_option('--disable-stderr-filtering',
                        action='store_false',
                        dest='enable_stderr_filtering',
                        default=True,
                        help='Disable STDERR filtering, which can have unexpected effects on command directly '
                             'using tty.')

        for group in FILTER_GROUPS:
            option_group = OptionGroup(self, group.name, group.help)
            for f in group.filters:
                if f.short_option:
                    option_group.add_option('-' + f.short_option,
                                            '--' + f.long_option,
                                            action='callback',
                                            callback=self.handle_pattern_option,
                                            type='string',
                                            help=f.help)
                else:
                    option_group.add_option('--' + f.long_option,
                                            action='callback',
                                            callback=self.handle_pattern_option,
                                            type='string',
                                            help=f.help)
            self.add_option_group(option_group)

    def parse_args(self, args=None, values=None):
        # Use default sys.argv if no args provided
        if args is None:
            args = sys.argv[1:]

        self._had_error = False

        try:
            # Parse arguments
            (options, remaining_args) = OptionParser.parse_args(self, args, values)
        except SystemExit:
            # If parsing failed, return None
            if self._had_error:
                return None
            raise

        # If command was set during option parsing (e.g., --print-path), return it
        if self.command:
            return self.command

        # If no remaining args, create STDIN command
        if not remaining_args:
            return STDINCommand(self.stdout_builder.build())

        # Otherwise, create execute command
        return ExecuteCommand(
            remaining_args,
            self.stdout_builder.build(),
            self.stderr_builder.build()
        )

    def _process_args(self, largs, rargs, values):
        while rargs:
            remaining = len(rargs)
            try:
                OptionParser._process_args(self, largs, rargs, values)
                if remaining == len(rargs):
                    break
            except (BadOptionError, AmbiguousOptionError) as e:
                largs.append(e.opt_str)

    def exit(self, status=0, msg=None):
        if msg:
            self.error_handler(msg)
            self._had_error = True
        sys.exit(status)

    def error(self, msg):
        self.exit(1, msg)

    def handle_config_option(self, option, opt, value, parser):
        config_file = self.config_loader.resolve_config_file(value)
        if config_file:
            self.config_loader.load_config_file(config_file, self.stdout_builder, self.stderr_builder, self.error_handler)
        else:
            self.error_handler("Could not resolve config \"" + value + "\"")

    def handle_pattern_option(self, option, opt, value, parser):
        filter_name = option.get_opt_string().lstrip('-')
        if filter_name in FILTERS_BY_LONG_OPTION:
            filter_obj = FILTERS_BY_LONG_OPTION[filter_name]
            self.stdout_builder.add_mapping(value, filter_obj)
            self.stderr_builder.add_mapping(value, filter_obj)

    @staticmethod
    def handle_verbosity_option(option, opt, value, parser):
        LOGGER.setLevel(LOGGER.level - 10)

    def handle_print_path_option(self, option, opt, value, parser):
        self.command = PrintPathCommand(DEFAULT_PATH)

    def handle_print_config_names_option(self, option, opt, value, parser):
        self.command = PrintConfigNamesCommand(DEFAULT_PATH)
