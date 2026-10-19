"""Fixed worker entrypoint. Its pytest diagnostics are not an attestation."""
import json
import runpy
import sys


def main():
    mode = sys.argv[1]
    if mode == 'verify':
        verifier = sys.argv[2]
        sys.argv = [verifier, 'response.txt']
        runpy.run_path('/input/' + verifier, run_name='__main__')
        return 0
    if mode != 'pytest':
        return 2
    import pytest  # import trusted dependency before adding candidate inputs

    class Observer:
        def __init__(self):
            self.inventory = []
            self.phases = {}
        def pytest_collection_finish(self, session):
            self.inventory = [item.nodeid for item in session.items]
        def pytest_runtest_logreport(self, report):
            self.phases.setdefault(report.nodeid, []).append([report.when, report.outcome])
    observer = Observer()
    sys.path.insert(0, '/input')
    code = int(pytest.main(['-q', '--no-header', '-p', 'no:cacheprovider',
                            '--basetemp=/tmp/pytest'], plugins=[observer]))
    print('FABRIC_TEST_REPORT=' + json.dumps({'inventory': observer.inventory,
                                             'phases': observer.phases, 'exit_code': code}, sort_keys=True))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
