from abc import ABC, abstractmethod

class SourceAdapter(ABC):
    name = "Base source"
    @abstractmethod
    async def search(self, query: str) -> list[dict]:
        raise NotImplementedError
