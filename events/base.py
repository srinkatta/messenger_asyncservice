from typing import Dict


class EventQueue:
    def put_event(self, event: Dict[str, any]) -> None:
        raise NotImplementedError
