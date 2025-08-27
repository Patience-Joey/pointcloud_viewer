"""
Base class for point cloud dataset loaders
"""

import os
import numpy as np
from abc import ABC, abstractmethod
from typing import Tuple, Optional


class BaseLoader(ABC):
    """Abstract base class for point cloud dataset loaders"""
    
    def __init__(self):
        self.name = self.__class__.__name__.replace('Loader', '')
    
    @abstractmethod
    def load(self, file_path: str) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """
        Load point cloud from file
        
        Args:
            file_path: Path to the point cloud file
            
        Returns:
            Tuple of (xyz_coordinates, intensity_values)
            - xyz_coordinates: Nx3 array of point coordinates
            - intensity_values: N array of intensity values or None
        """
        pass
    
    @abstractmethod
    def can_load(self, file_path: str) -> bool:
        """
        Check if this loader can handle the given file
        
        Args:
            file_path: Path to the point cloud file
            
        Returns:
            True if this loader can handle the file
        """
        pass
    
    def validate_coordinates(self, xyz: np.ndarray, max_range: float = 10000.0) -> bool:
        """
        Validate if coordinates are reasonable
        
        Args:
            xyz: Nx3 array of coordinates
            max_range: Maximum reasonable coordinate value
            
        Returns:
            True if coordinates are valid
        """
        if len(xyz) == 0:
            return False
        
        if not np.all(np.isfinite(xyz)):
            return False
            
        if np.all(np.abs(xyz) > max_range):
            return False
            
        return True
    
    def get_file_info(self, file_path: str) -> dict:
        """
        Get file information
        
        Args:
            file_path: Path to the file
            
        Returns:
            Dictionary with file information
        """
        return {
            'size': os.path.getsize(file_path),
            'name': os.path.basename(file_path),
            'extension': os.path.splitext(file_path)[1].lower()
        }