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

from rainbow.ansi import ANSI_RESET_ALL
from rainbow.transformer import IdentityTransformer


class STDINCommand:
    def __init__(self,
                 transformer=IdentityTransformer(),
                 input_=raw_input if sys.version_info[0] < 3 else input):  # noqa: F821
        self.transformer = transformer
        self.input_ = input_

    def run(self):
        try:
            # Read from stdin line by line
            while True:
                try:
                    if callable(self.input_):
                        # For test purposes, use custom input function
                        line = self.input_()
                        if line is None:
                            break
                        line += '\n'
                    else:
                        # Read from sys.stdin
                        line = sys.stdin.readline()
                        if not line:  # EOF
                            break

                    # Transform and output the line
                    transformed = self.transformer.transform(line)
                    sys.stdout.write(transformed)
                    sys.stdout.flush()

                except EOFError:
                    break
                except KeyboardInterrupt:
                    # Handle interruption
                    sys.stdout.write(ANSI_RESET_ALL)
                    return 1

        except Exception:
            # Handle other errors
            sys.stdout.write(ANSI_RESET_ALL)
            return 1

        # Write reset code and return success
        sys.stdout.write(ANSI_RESET_ALL)
        return 0
