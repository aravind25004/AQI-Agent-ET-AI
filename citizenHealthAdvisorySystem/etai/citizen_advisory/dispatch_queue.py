from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List


@dataclass
class DispatchQueue:
    _items: List[Dict[str, Any]] = field(default_factory=list)

    def push(self, item: Dict[str, Any]) -> Dict[str, Any]:
        entry = {
            "id": len(self._items) + 1,
            "queued_at_utc": datetime.now(timezone.utc).isoformat(),
            "payload": item,
        }
        self._items.append(entry)
        return entry

    def list(self) -> List[Dict[str, Any]]:
        return list(self._items)

