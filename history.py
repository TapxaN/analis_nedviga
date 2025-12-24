from dataclasses import dataclass
from typing import List, Optional


@dataclass
class SearchQuery:
    min_price: Optional[float]
    max_price: Optional[float]
    min_area: Optional[float]
    max_area: Optional[float]
    rooms: Optional[int]
    max_to_metro: Optional[int]
    region: str


_HISTORY: List[SearchQuery] = []


def add_query(q: SearchQuery) -> None:
    _HISTORY.append(q)


def get_history() -> List[SearchQuery]:
    return list(_HISTORY)
