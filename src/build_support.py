"""Bundle the authoritative frozen association inputs when building a wheel."""

from pathlib import Path

from setuptools.command.build_py import build_py

ASSOCIATION_INPUTS = (
    "published/data/association_registration.json",
    "published/association-study/cohort-20261104/sample.json",
    "published/association-study/cohort-20261104/protocol.json",
)


class BuildPy(build_py):
    def run(self):
        super().run()
        root = Path(__file__).resolve().parents[1]
        for relative in ASSOCIATION_INPUTS:
            destination = Path(self.build_lib) / "zoo_index" / "_association_data" / relative
            self.mkpath(str(destination.parent))
            self.copy_file(str(root / relative), str(destination))
