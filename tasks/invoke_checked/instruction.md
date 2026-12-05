# Extend CliRunner in Click

Add CliRunner.invoke_checked(cli, *args, expected_exit_code=0, contains=None, **kwargs). Forward arguments to invoke unchanged and return its Result when exit_code matches the expectation. Otherwise raise AssertionError containing both expected and actual exit codes, and captured output. Support expected nonzero exits. Do not change invoke.

If supplied, require this literal, case-sensitive substring in result.output in addition to the exit-code check. A missing substring raises AssertionError with the substring and actual output. Never forward contains to invoke.

Work in /app. Preserve existing behavior. Do not modify tests or test configuration.
