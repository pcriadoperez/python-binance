#!/bin/sh
# usage: run.sh <checkout> <test file> [pytest args]: copies the test in, runs it without the proxy
# FUTURES_TESTNET=1 points every client at testnet.binancefuture.com
set -e
here=$(cd "$(dirname "$0")" && pwd); tree=$(cd "$1" && pwd); file=$2; shift 2
cp "$here/$file" "$tree/tests/"
cd "$tree" && git checkout -q tests/conftest.py
sed -i.bak 's/^proxy = .*/proxy = None/' tests/conftest.py
if [ -n "$FUTURES_TESTNET" ]; then python "$here/testnet_conftest.py" tests/conftest.py; fi
python -m pytest "tests/$file" -p no:cacheprovider --timeout=120 -q --tb=line "$@" 2>&1 | grep -vE "INFO|^$" | tail -60
