#!/usr/bin/env python3
"""Run unittest names in parallel, each test in its own forked process.

Class fixtures load once in the parent, so workers share a loaded ROM instead of reading it again, and no
test can see another test's changes.
"""
import argparse
import gc
import inspect
import multiprocessing
import sys
import time
import unittest
from multiprocessing.connection import wait
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.workspace import default_jobs


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


def run_one(test, pipe):
    result = unittest.TestResult()
    result.buffer = True
    start = time.monotonic()
    test.run(result)
    problems = [(str(case), text) for case, text in result.failures + result.errors]
    problems += [(str(case), 'unexpected success') for case in result.unexpectedSuccesses]
    pipe.send((time.monotonic() - start, problems, [reason for _, reason in result.skipped]))


def run_all(tests, jobs):
    """Yield (test, seconds, problems, skips) as tests finish.

    A multiprocessing pool forks from a helper thread, which can deadlock the child. This forks from the
    only thread there is.
    """
    context = multiprocessing.get_context('fork')
    waiting, running = list(reversed(tests)), {}
    while waiting or running:
        while waiting and len(running) < jobs:
            test = waiting.pop()
            reader, writer = context.Pipe(duplex=False)
            process = context.Process(target=run_one, args=(test, writer))
            process.start()
            writer.close()
            running[reader] = test, process
        for reader in wait(list(running)):
            test, process = running.pop(reader)
            try:
                outcome = reader.recv()
            except EOFError:
                outcome = None
            process.join()
            reader.close()
            yield test, *(outcome or (0, [(str(test), f'worker died with exit code {process.exitcode}')], []))


def source_length(test):
    return len(inspect.getsource(getattr(test, test._testMethodName))) if hasattr(test, test._testMethodName) else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('names', nargs='+', help='unittest modules, classes or methods')
    parser.add_argument('-j', '--jobs', type=int, default=default_jobs(),
                        help='parallel workers (defaults to BW2_MAX_JOBS or the workspace CPU budget)')
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')

    tests = list(flatten(unittest.defaultTestLoader.loadTestsFromNames(args.names)))
    if not tests:
        sys.exit('No tests found')
    # Long tests are the slow ones. Starting them first keeps one from running alone at the end.
    tests.sort(key=source_length, reverse=True)
    start = time.monotonic()
    classes = list(dict.fromkeys(type(test) for test in tests))
    for cls in classes:
        cls.setUpClass()
    gc.collect()
    gc.freeze()

    failed, skipped, times = [], 0, []
    for test, seconds, problems, skips in run_all(tests, args.jobs):
        status = 'FAIL' if problems else f'skipped: {skips[0]}' if skips else 'ok'
        print(f'{test} ... {status} ({seconds:.1f}s)', flush=True)
        failed += problems
        skipped += bool(skips)
        times.append((seconds, str(test)))
    for cls in classes:
        cls.tearDownClass()
        cls.doClassCleanups()

    for name, text in failed:
        print(f'\n{"=" * 70}\nFAIL: {name}\n{text}')
    print('\nSlowest:')
    for seconds, name in sorted(times, reverse=True)[:5]:
        print(f'  {seconds:6.1f}s {name}')
    print(f'\nRan {len(tests)} tests in {time.monotonic() - start:.1f}s with {args.jobs} jobs')
    print(f'FAILED ({len(failed)} problems)' if failed else f'OK (skipped={skipped})')
    sys.exit(bool(failed))


if __name__ == '__main__':
    main()
