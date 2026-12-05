from pathlib import Path

import pytest
from coverage.cmdline import main as coverage_main


def main() -> int:
    financial_sources = sorted(Path("src/alessa/domain/finance").rglob("*.py"))
    if not financial_sources and not Path("tests").is_dir():
        print("El proyecto aún no tiene un directorio de pruebas.")
        return 0

    result = pytest.main(["--cov", "--cov-report=term-missing"])
    if result != pytest.ExitCode.OK or not financial_sources:
        return int(result)

    return coverage_main(["report", "--fail-under=100", *(str(path) for path in financial_sources)]) or 0


if __name__ == "__main__":
    raise SystemExit(main())
