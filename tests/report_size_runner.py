import argparse
from importlib.util import module_from_spec, spec_from_file_location
import sys
from unittest.mock import patch


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("script")
    parser.add_argument("fixtures", nargs="+")
    parser.add_argument("--base")
    args = parser.parse_args()
    script = args.script
    spec = spec_from_file_location("report_size", script)
    report_size = module_from_spec(spec)
    spec.loader.exec_module(report_size)
    measure_all = report_size.measure_all

    def measure_selected_fixtures(checkout, fixtures):
        fixtures_by_name = {fixture.name: fixture for fixture in fixtures}
        return measure_all(checkout, [fixtures_by_name[name] for name in args.fixtures])

    argv = [script, "--base", args.base] if args.base else [script]
    with patch.object(sys, "argv", argv):
        with patch.object(report_size, "measure_all", measure_selected_fixtures):
            report_size.main()


if __name__ == "__main__":
    main()
