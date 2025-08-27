"""
KITTI dataset point cloud loader
"""

import numpy as np
from typing import Tuple, Optional
from .base_loader import BaseLoader


class KittiLoader(BaseLoader):
    """KITTI dataset point cloud loader
    
    KITTI format: binary file with float32 values
    Each point consists of: x, y, z, intensity (4 float32 values)
    """
    
    def can_load(self, file_path: str) -> bool:
        """Check if this is a KITTI format file"""
        try:
            file_info = self.get_file_info(file_path)
            
            # Check file extension
            if file_info['extension'] != '.bin':
                return False
            
            # Check if file size is divisible by 16 (4 floats * 4 bytes each)
            if file_info['size'] % 16 != 0:
                return False
            
            # Check path hints
            path_lower = file_path.lower()
            if 'kitti' in path_lower:
                return True
            
            # Try to load a small sample to verify format
            try:
                points = np.fromfile(file_path, dtype=np.float32, count=40)  # Read first 10 points
                if len(points) >= 4:
                    points = points.reshape(-1, 4)
                    xyz = points[:, :3]
                    if self.validate_coordinates(xyz, max_range=200.0):  # KITTI has smaller range
                        return True
            except:
                pass
                
            return False
            
        except Exception:
            return False
    
    def load(self, file_path: str) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """Load KITTI format point cloud"""
        try:
            # Load binary file as float32 array and reshape to Nx4
            points = np.fromfile(file_path, dtype=np.float32).reshape(-1, 4)
            
            # Extract coordinates and intensity
            xyz = points[:, :3]  # x, y, z coordinates
            intensity = points[:, 3]  # intensity values
            
            # Validate coordinates
            if not self.validate_coordinates(xyz, max_range=200.0):
                raise ValueError("Invalid KITTI coordinates detected")
            
            return xyz, intensity
            
        except Exception as e:
            raise ValueError(f"Failed to load KITTI format: {str(e)}")