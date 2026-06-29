from abc import ABC, abstractmethod
from typing import List, Dict, Any

class BaseReader(ABC):
    @abstractmethod
    def read(self, filepath: str) -> List[Dict[str, Any]]:
        """
        Reads candidate data from a file and returns a list of dictionaries,
        each representing raw candidate information.
        Must handle missing files, empty files, and malformed content gracefully
        by returning an empty list instead of raising exceptions.
        """
        pass
