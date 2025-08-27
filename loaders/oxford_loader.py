"""
Oxford RobotCar dataset point cloud loader
"""

import numpy as np
from typing import Tuple, Optional
from .base_loader import BaseLoader


class OxfordLoader(BaseLoader):
    """Oxford RobotCar dataset point cloud loader
    
    Oxford format: binary file with float64 values
    Each point consists of: x, y, z coordinates (3 float64 values)
    Some variations may include intensity as 4th value
    """
    
    def can_load(self, file_path: str) -> bool:
        """Check if this is an Oxford format file"""
        try:
            file_info = self.get_file_info(file_path)
            
            # Check file extension
            if file_info['extension'] != '.bin':
                return False
            
            # Check path hints
            path_lower = file_path.lower()
            if 'oxford' in path_lower or 'robotcar' in path_lower:
                return True
            
            # Check if file size is divisible by 24 (3 float64 * 8 bytes each)
            # or 32 (4 float64 * 8 bytes each)
            if file_info['size'] % 24 == 0 or file_info['size'] % 32 == 0:
                # Try to load a small sample to verify format
                try:
                    # Try float64 format first
                    points = np.fromfile(file_path, dtype=np.float64, count=12)  # Read first 3-4 points
                    if len(points) >= 3:
                        if len(points) % 3 == 0:
                            xyz = points.reshape(-1, 3)
                        elif len(points) % 4 == 0:
                            xyz = points.reshape(-1, 4)[:, :3]
                        else:
                            return False
                            
                        # Oxford typically has smaller coordinate ranges
                        if self.validate_coordinates(xyz, max_range=1000.0):
                            return True
                except:
                    pass
                    
            return False
            
        except Exception:
            return False
    
    def load(self, file_path: str) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """Load Oxford format point cloud"""
        try:
            file_info = self.get_file_info(file_path)
            
            # Try different formats based on file size
            if file_info['size'] % 32 == 0:
                # 4 values per point (x, y, z, intensity)
                points = np.fromfile(file_path, dtype=np.float64).reshape(-1, 4)
                xyz = points[:, :3]
                intensity = points[:, 3]
            elif file_info['size'] % 24 == 0:
                # 3 values per point (x, y, z only)
                xyz = np.fromfile(file_path, dtype=np.float64).reshape(-1, 3)
                intensity = None
            else:
                raise ValueError("File size doesn't match expected Oxford format")
            
            # Validate coordinates
            if not self.validate_coordinates(xyz, max_range=1000.0):
                raise ValueError("Invalid Oxford coordinates detected")
            
            return xyz, intensity
            
        except Exception as e:
            raise ValueError(f"Failed to load Oxford format: {str(e)}")