#!/bin/sh

set -e

cd "$(dirname "$0")/.."

echo "Running Java tests..."

for test in DomainTest ValidatorTest PersistenceTest RollbackTest ManagerTest IdGeneratorTest BookingRulesTest
do
    echo "Running $test..."
    java -ea -cp out "hotel.$test"
done

echo "Running CLI smoke test..."
python3 scripts/cli_smoke_test.py

echo "All tests passed successfully."