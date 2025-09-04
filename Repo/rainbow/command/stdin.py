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
from rainbow import ENABLE_STDOUT


class STDINCommand:
    def __init__(self,
                 transformer=IdentityTransformer(),
                 input_=raw_input if sys.version_info[0] < 3 else input):  # noqa: F821
        self.transformer = transformer
        self.input_ = input_

    def run(self):
        try:
            # Check if we should use custom input function (for testing)
            if self.input_ != (raw_input if sys.version_info[0] < 3 else input):  # noqa: F821
                # Use the custom input function
                while True:
                    try:
                        line = self.input_()

                        # Apply transformation if enabled
                        if ENABLE_STDOUT and self.transformer:
                            line = self.transformer.transform(line)

                        # Write to stdout
                        sys.stdout.write(line + '\n')
                        sys.stdout.flush()
                    except EOFError:
                        break
            else:
                # Read lines from stdin
                for line in sys.stdin:
                    # Remove trailing newline
                    line = line.rstrip('\n\r')

                    # Apply transformation if enabled
                    if ENABLE_STDOUT and self.transformer:
                        line = self.transformer.transform(line)

                    # Write to stdout
                    sys.stdout.write(line + '\n')
                    sys.stdout.flush()

        except KeyboardInterrupt:
            # User interrupted
            sys.stdout.write(ANSI_RESET_ALL)
            return 1
        except Exception:
            # Other errors
            sys.stdout.write(ANSI_RESET_ALL)
            return 1

        # Always write reset code at the end
        sys.stdout.write(ANSI_RESET_ALL)
        sys.stdout.flush()

        return 0
