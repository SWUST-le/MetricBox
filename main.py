"""MetricBox desktop entry point."""

import multiprocessing
import sys


if __name__ == "__main__":
    multiprocessing.freeze_support()
    if len(sys.argv) > 1 and sys.argv[1] == "--metricbox-run-script":
        from metricbox.worker import run_script
        raise SystemExit(run_script(sys.argv[2:]))
    else:
        from metricbox.app import main
        main()

