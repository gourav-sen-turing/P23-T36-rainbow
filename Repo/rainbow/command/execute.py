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

import errno
import os
import pty
import signal
import subprocess
import sys
from select import select

from rainbow.ansi import ANSI_RESET_ALL
from rainbow.transformer import IdentityTransformer


class ExecuteCommand:
    def __init__(self, args, stdout_transformer=IdentityTransformer(), stderr_transformer=IdentityTransformer()):
        self.args = args
        self.stdout_transformer = stdout_transformer
        self.stderr_transformer = stderr_transformer

    def run(self):
        try:
            # Create subprocess
            process = subprocess.Popen(
                self.args,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                stdin=subprocess.PIPE
            )

            # Set up buffers for partial lines
            stdout_buffer = ""
            stderr_buffer = ""

            # Forward stdin data if available
            stdin_data = sys.stdin.read() if not sys.stdin.isatty() else b""
            if isinstance(stdin_data, str):
                stdin_data = stdin_data.encode('utf-8')

            # Send stdin data and close
            if stdin_data:
                process.stdin.write(stdin_data)
            process.stdin.close()

            while True:
                try:
                    # Use select to check which pipes have data
                    ready, _, _ = select([process.stdout, process.stderr], [], [], 0.1)

                    if process.stdout in ready:
                        chunk = os.read(process.stdout.fileno(), 1024)
                        if chunk:
                            try:
                                text = chunk.decode('utf-8', errors='replace')
                                stdout_buffer += text

                                # Process complete lines
                                while '\n' in stdout_buffer:
                                    line, stdout_buffer = stdout_buffer.split('\n', 1)
                                    line += '\n'
                                    transformed = self.stdout_transformer.transform(line)
                                    sys.stdout.write(transformed)
                                    sys.stdout.flush()
                            except UnicodeDecodeError:
                                # Handle encoding issues
                                pass

                    if process.stderr in ready:
                        chunk = os.read(process.stderr.fileno(), 1024)
                        if chunk:
                            try:
                                text = chunk.decode('utf-8', errors='replace')
                                stderr_buffer += text

                                # Process complete lines
                                while '\n' in stderr_buffer:
                                    line, stderr_buffer = stderr_buffer.split('\n', 1)
                                    line += '\n'
                                    transformed = self.stderr_transformer.transform(line)
                                    sys.stderr.write(transformed)
                                    sys.stderr.flush()
                            except UnicodeDecodeError:
                                # Handle encoding issues
                                pass

                    # Check if process is done
                    if process.poll() is not None:
                        break

                except KeyboardInterrupt:
                    # Handle SIGINT
                    process.terminate()
                    try:
                        process.wait(timeout=1.0)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                    return -2

            # Process any remaining data in buffers
            if stdout_buffer:
                if not stdout_buffer.endswith('\n'):
                    stdout_buffer += '\n'
                transformed = self.stdout_transformer.transform(stdout_buffer)
                sys.stdout.write(transformed)
                sys.stdout.flush()

            if stderr_buffer:
                if not stderr_buffer.endswith('\n'):
                    stderr_buffer += '\n'
                transformed = self.stderr_transformer.transform(stderr_buffer)
                sys.stderr.write(transformed)
                sys.stderr.flush()

            # Wait for process to complete
            exit_code = process.wait()

            # Write reset codes
            sys.stdout.write(ANSI_RESET_ALL)
            sys.stderr.write(ANSI_RESET_ALL)

            return exit_code

        except OSError as e:
            # Handle command not found errors
            sys.stderr.write("rainbow error: " + str(e) + "\n")
            sys.stderr.write(ANSI_RESET_ALL)
            return 1
