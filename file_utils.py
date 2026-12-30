import os
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def atomic_writer(destination):
    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=destination.parent, suffix=".tmp", delete=False
        ) as temp_file:
            temp_path = Path(temp_file.name)

            yield temp_file

            temp_file.flush()
            os.fsync(temp_file.fileno())

        os.link(temp_path, destination)

    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def atomic_copy(source, destination):
    with (
        source.open("rb") as source_file,
        atomic_writer(destination) as destination_file,
    ):
        shutil.copyfileobj(source_file, destination_file)
