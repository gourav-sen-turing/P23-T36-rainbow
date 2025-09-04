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

import os
import sys


class PrintConfigNamesCommand:
    def __init__(self, paths=None):
        self.paths = paths or []

    def run(self):
        # Collect all config names from the paths
        config_names = set()

        for path in self.paths:
            if path is None:
                continue

            # Check if path exists and is a directory
            if os.path.isdir(path):
                try:
                    # List all .cfg files in the directory
                    for filename in os.listdir(path):
                        if filename.endswith('.cfg'):
                            # Remove .cfg extension to get config name
                            config_name = filename[:-4]
                            config_names.add(config_name)
                except OSError:
                    # Directory not accessible, skip it
                    pass

        # Print config names in sorted order
        for name in sorted(config_names):
            sys.stdout.write(name + '\n')

        return 0
