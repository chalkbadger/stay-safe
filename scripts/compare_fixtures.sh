status=0
python3 -m scripts.fixture_parity || status=1
if ! diff -u linux.md windows.md > /dev/null 2>&1; then
  echo "Markdown reports differ" >&2
  status=1
fi
if ! diff -u linux.json windows.json > /dev/null 2>&1; then
  echo "JSON reports differ" >&2
  status=1
fi
exit "$status"
