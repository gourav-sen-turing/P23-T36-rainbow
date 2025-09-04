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
from threading import Thread
from queue import Queue

from rainbow.ansi import ANSI_RESET_ALL
from rainbow.transformer import IdentityTransformer
from rainbow import ENABLE_STDOUT, ENABLE_STDERR


class ExecuteCommand:
    def __init__(self, args, stdout_transformer=None, stderr_transformer=None):
        self.args = args
        # Default to IdentityTransformer if none provided
        self.stdout_transformer = stdout_transformer if stdout_transformer is not None else IdentityTransformer()
        self.stderr_transformer = stderr_transformer if stderr_transformer is not None else IdentityTransformer()
        # Track whether custom transformers were provided
        self.has_stdout_transformer = stdout_transformer is not None
        self.has_stderr_transformer = stderr_transformer is not None

    def run(self):
        # Use PTY for better terminal interaction
        try:
            # Create master/slave PTY pair
            master_stdout, slave_stdout = pty.openpty()
            master_stderr, slave_stderr = pty.openpty()

            # Start the subprocess
            try:
                process = subprocess.Popen(
                    self.args,
                    stdin=sys.stdin,
                    stdout=slave_stdout,
                    stderr=slave_stderr,
                    close_fds=True
                )
            except OSError as e:
                # Command not found or other execution error
                sys.stderr.write(str(e) + '\n')
                sys.stdout.write(ANSI_RESET_ALL)
                sys.stderr.write(ANSI_RESET_ALL)
                # Close the PTY file descriptors we opened
                os.close(slave_stdout)
                os.close(slave_stderr)
                os.close(master_stdout)
                os.close(master_stderr)
                return 1

            # Close slave ends in parent
            os.close(slave_stdout)
            os.close(slave_stderr)

            # Set up non-blocking IO
            import fcntl
            fcntl.fcntl(master_stdout, fcntl.F_SETFL, os.O_NONBLOCK)
            fcntl.fcntl(master_stderr, fcntl.F_SETFL, os.O_NONBLOCK)

            stdout_buffer = ""
            stderr_buffer = ""

            # Process output
            while True:
                # Check if process has finished
                retcode = process.poll()

                # Select on master file descriptors
                try:
                    readable, _, _ = select([master_stdout, master_stderr], [], [], 0.01)
                except:
                    readable = []

                # Read from stdout
                if master_stdout in readable:
                    try:
                        chunk = os.read(master_stdout, 4096)
                        if chunk:
                            stdout_buffer += chunk.decode('utf-8', errors='replace')
                            # Process complete lines
                            while '\n' in stdout_buffer:
                                line, stdout_buffer = stdout_buffer.split('\n', 1)
                                # Remove carriage return if present (from PTY)
                                line = line.rstrip('\r')
                                # Apply transformer if enabled or explicitly provided
                                if (ENABLE_STDOUT or self.has_stdout_transformer) and self.stdout_transformer:
                                    line = self.stdout_transformer.transform(line)
                                sys.stdout.write(line + '\n')
                                sys.stdout.flush()
                    except (OSError, IOError) as e:
                        if e.errno not in (errno.EAGAIN, errno.EWOULDBLOCK):
                            pass

                # Read from stderr
                if master_stderr in readable:
                    try:
                        chunk = os.read(master_stderr, 4096)
                        if chunk:
                            stderr_buffer += chunk.decode('utf-8', errors='replace')
                            # Process complete lines
                            while '\n' in stderr_buffer:
                                line, stderr_buffer = stderr_buffer.split('\n', 1)
                                # Remove carriage return if present (from PTY)
                                line = line.rstrip('\r')
                                # Apply transformer if enabled or explicitly provided
                                if (ENABLE_STDERR or self.has_stderr_transformer) and self.stderr_transformer:
                                    line = self.stderr_transformer.transform(line)
                                sys.stderr.write(line + '\n')
                                sys.stderr.flush()
                    except (OSError, IOError) as e:
                        if e.errno not in (errno.EAGAIN, errno.EWOULDBLOCK):
                            pass

                # Check if process finished and no more data
                if retcode is not None:
                    # Final read to get any remaining data
                    try:
                        chunk = os.read(master_stdout, 4096)
                        if chunk:
                            stdout_buffer += chunk.decode('utf-8', errors='replace')
                    except:
                        pass

                    try:
                        chunk = os.read(master_stderr, 4096)
                        if chunk:
                            stderr_buffer += chunk.decode('utf-8', errors='replace')
                    except:
                        pass

                    # Flush any remaining buffers
                    if stdout_buffer:
                        # Add newline if output doesn't end with one
                        if not stdout_buffer.endswith('\n'):
                            stdout_buffer += '\n'
                        for line in stdout_buffer.split('\n')[:-1]:
                            # Remove carriage return if present
                            line = line.rstrip('\r')
                            if (ENABLE_STDOUT or self.has_stdout_transformer) and self.stdout_transformer:
                                line = self.stdout_transformer.transform(line)
                            sys.stdout.write(line + '\n')

                    if stderr_buffer:
                        # Add newline if output doesn't end with one
                        if not stderr_buffer.endswith('\n'):
                            stderr_buffer += '\n'
                        for line in stderr_buffer.split('\n')[:-1]:
                            # Remove carriage return if present
                            line = line.rstrip('\r')
                            if (ENABLE_STDERR or self.has_stderr_transformer) and self.stderr_transformer:
                                line = self.stderr_transformer.transform(line)
                            sys.stderr.write(line + '\n')

                    break

            # Cleanup
            os.close(master_stdout)
            os.close(master_stderr)

            # Always write reset codes (even if ENABLE flags are False)
            sys.stdout.write(ANSI_RESET_ALL)
            sys.stdout.flush()
            sys.stderr.write(ANSI_RESET_ALL)
            sys.stderr.flush()

            return retcode if retcode >= 0 else -retcode

        except KeyboardInterrupt:
            # Handle SIGINT
            try:
                process.terminate()
            except:
                pass

            sys.stdout.write(ANSI_RESET_ALL)
            sys.stderr.write(ANSI_RESET_ALL)

            return -2
        except Exception as e:
            # Other errors
            sys.stdout.write(ANSI_RESET_ALL)
            sys.stderr.write(ANSI_RESET_ALL)
            return 1
