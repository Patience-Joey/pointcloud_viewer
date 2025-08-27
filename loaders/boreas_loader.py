"""
Boreas dataset point cloud loader
"""

import numpy as np
from typing import Tuple, Optional
from .base_loader import BaseLoader


class BoreasLoader(BaseLoader):
    """Boreas dataset point cloud loader
    
    Boreas format: Similar to KITTI format
    Binary file with float32 values: x, y, z, intensity
    """
    
    def can_load(self, file_path: str) -> bool:
        """Check if this is a Boreas format file"""
        try:
            file_info = self.get_file_info(file_path)
            
            # Check file extension
            if file_info['extension'] != '.bin':
                return False
            
            # Check path hints
            path_lower = file_path.lower()
            if 'boreas' in path_lower:
                return True
            
            # Check if file size is divisible by 16 (4 floats * 4 bytes each)
            if file_info['size'] % 16 != 0:
                return False
            
            # Try to load a small sample to verify format
            try:
                points = np.fromfile(file_path, dtype=np.float32, count=40)  # Read first 10 points
                if len(points) >= 4:
                    points = points.reshape(-1, 4)
                    xyz = points[:, :3]
                    # Boreas typically has larger coordinate ranges than KITTI
                    if self.validate_coordinates(xyz, max_range=1000.0):
                        return True
            except:
                pass
                
            return False
            
        except Exception:
            return False
    
    def load(self, file_path: str) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """Load Boreas format point cloud"""
        try:
            # Load binary file as float32 array and reshape to Nx4
            points = np.fromfile(file_path, dtype=np.float32).reshape(-1, 4)
            
            # Extract coordinates and intensity
            xyz = points[:, :3]  # x, y, z coordinates
            intensity = points[:, 3]  # intensity values
            
            # Validate coordinates
            if not self.validate_coordinates(xyz, max_range=1000.0):
                raise ValueError("Invalid Boreas coordinates detected")
            
            return xyz, intensity
            
        except Exception as e:
            raise ValueError(f"Failed to load Boreas format: {str(e)}")