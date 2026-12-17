import csv
import os
from typing import Any, Iterable, List


class CSVWriter:
    def __init__(self, path: str):
        self.__path = path

    @property
    def path(self) -> str:
        return self.__path

    def write(self, row: Iterable[Any]):
        with open(self.path, "a", newline="") as file:
            csv.writer(file).writerow(row)

    def delete_file(self) -> None:
        """Deletes the file to which this writer would write"""
        if os.path.exists(self.path):
            os.remove(self.path)


class CSVReader:
    def __init__(self, path: str):
        self.__path = path

    @property
    def path(self) -> str:
        return self.__path

    def read(self) -> List[Any]:
        with open(self.path, "r", newline="") as file:
            return list(csv.reader(file))
