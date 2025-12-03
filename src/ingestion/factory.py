"""Factory for creating data loaders."""

from typing import List, Type
from .base import DataLoader
from .sbb_loader import SBBLoader
from .reka_loader import RekaLoader


class LoaderFactory:
    """Factory to create appropriate data loaders for files."""
    
    def __init__(self):
        """Initialize factory with available loaders."""
        self._loaders: List[Type[DataLoader]] = [
            SBBLoader,
            RekaLoader,
        ]
    
    def register_loader(self, loader_class: Type[DataLoader]):
        """Register a new loader class."""
        if loader_class not in self._loaders:
            self._loaders.append(loader_class)
    
    def get_loader(self, file_path: str) -> DataLoader:
        """
        Get appropriate loader for a file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            DataLoader instance
            
        Raises:
            ValueError: If no loader can handle the file
        """
        for loader_class in self._loaders:
            loader = loader_class()
            if loader.can_load(file_path):
                return loader
        
        raise ValueError(f"No loader found for file: {file_path}")
    
    def can_load(self, file_path: str) -> bool:
        """Check if any loader can handle the file."""
        for loader_class in self._loaders:
            loader = loader_class()
            if loader.can_load(file_path):
                return True
        return False

