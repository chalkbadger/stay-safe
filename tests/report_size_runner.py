from importlib.util import module_from_spec, spec_from_file_location
import sys
from unittest.mock import patch


def main():
    script, *fixture_names = sys.argv[1:]
    spec = spec_from_file_location("report_size", script)
    report_size = module_from_spec(spec)
    spec.loader.exec_module(report_size)
    measure_all = report_size.measure_all

    def measure_selected_fixtures(checkout, fixtures):
        fixtures_by_name = {fixture.name: fixture for fixture in fixtures}
        return measure_all(checkout, [fixtures_by_name[name] for name in fixture_names])

    with patch.object(sys, "argv", [script, "--base", "HEAD"]):
        with patch.object(report_size, "measure_all", measure_selected_fixtures):
            report_size.main()


if __name__ == "__main__":
    main()
