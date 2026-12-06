#!/bin/sh
set -u
mkdir -p /reports
rm -rf /reports/junit /reports/html
rm -rf build/test-results/test build/reports/tests/test
./gradlew test --tests '*NoteReadContractTest' --rerun-tasks --no-daemon
result=$?
if [ -d build/test-results/test ]; then
    cp -R build/test-results/test /reports/junit
fi
if [ -d build/reports/tests/test ]; then
    cp -R build/reports/tests/test /reports/html
fi
report=build/test-results/test/TEST-ru.mtuci.autonotesbackend.modules.notes.api.controller.NoteReadContractTest.xml
if [ ! -f "$report" ]; then
    echo 'T-1/T-2: no JUnit report was produced.'
    exit 1
fi
head -n 2 "$report"
if ! grep -q 'tests="2"' "$report" || ! grep -q 'skipped="0"' "$report"; then
    echo 'T-1 and T-2 must both execute without skips.'
    exit 1
fi
if [ "$result" -eq 0 ]; then
    echo 'T-1/T-2: 2 tests passed.'
else
    echo 'T-1/T-2: tests failed.'
fi
exit "$result"
