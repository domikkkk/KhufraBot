from typing import TypeVar, Generic, TypeAlias

T = TypeVar("T")


class Island:
    x: int
    y: int

class Booster:
    d: int
    c: int
    time: float

class Time:
    d: int
    h: int
    m: int
    s: int

class Array(Generic[T]):
    def __len__(self) -> int: ...
    def __getitem__(self, i: int) -> T: ...

cIsland: TypeAlias = Island
IslandArray: TypeAlias = Array[cIsland]
BoosterArray: TypeAlias = Array[Booster]


def distance(a: cIsland, b: cIsland) -> float: ...

def find(a: cIsland, time: float) -> IslandArray: ...

def get_times(a: cIsland, b: cIsland) -> BoosterArray: ...

def get_time(a: cIsland, b: cIsland, d: int | None = None, t: int | None = None, c: int | None = None) -> float: ...

def garrison(a: int, b: int | None = None) -> int: ...

def get_time_from_float(a: float) -> Time: ...
