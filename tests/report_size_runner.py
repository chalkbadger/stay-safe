from importlib.util import module_from_spec, spec_from_file_location
import os
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tests.support import warm_scan_bytecode


def main():
    script = sys.argv.pop(1)
    spec = spec_from_file_location("report_size", script)
    report_size = module_from_spec(spec)
    spec.loader.exec_module(report_size)
    measure_all = report_size.measure_all

    with TemporaryDirectory(prefix="stay-safe-report-size-") as cache:
        def measure_with_warm_bytecode(checkout, fixtures):
            warm_scan_bytecode(checkout.resolve(), cache)
            return measure_all(checkout, fixtures)

        with patch.dict(os.environ, PYTHONPYCACHEPREFIX=cache, PYTHONDONTWRITEBYTECODE="1"):
            with patch.object(report_size, "measure_all", measure_with_warm_bytecode):
                report_size.main()


if __name__ == "__main__":
    main()
