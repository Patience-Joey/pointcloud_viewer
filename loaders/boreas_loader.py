"""
Boreas dataset point cloud loader
"""

import numpy as np
from typing import Tuple, Optional
from .base_loader import BaseLoader


class BoreasLoader(BaseLoader):
    """Boreas dataset point cloud loader
    
    Boreas format: 6 float32 values per point
    Binary file format: x, y, z, intensity, ring_id, time_offset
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
            
            # Check if file size is divisible by 24 (6 floats * 4 bytes each)
            if file_info['size'] % 24 != 0:
                return False
            
            # Try to load a small sample to verify format
            try:
                points = np.fromfile(file_path, dtype=np.float32, count=60)  # Read first 10 points (6 values each)
                if len(points) >= 6:
                    points = points.reshape(-1, 6)
                    xyz = points[:, :3]
                    # Boreas typically has larger coordinate ranges than KITTI
                    if self.validate_coordinates(xyz, max_range=1000.0):
                        # Additional validation: check if intensity column looks reasonable
                        intensity = points[:, 3]
                        if 0 <= intensity.min() and intensity.max() <= 255:
                            return True
            except:
                pass
                
            return False
            
        except Exception:
            return False
    
    def load(self, file_path: str) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """Load Boreas format point cloud"""
        try:
            # Load binary file as float32 array and reshape to Nx6
            points = np.fromfile(file_path, dtype=np.float32).reshape(-1, 6)
            
            # Extract coordinates and intensity
            xyz = points[:, :3]  # x, y, z coordinates
            intensity = points[:, 3]  # intensity values (0-255)
            # Note: points[:, 4] is ring_id/return_number
            # Note: points[:, 5] is time_offset or other metadata
            
            # Validate coordinates
            if not self.validate_coordinates(xyz, max_range=1000.0):
                raise ValueError("Invalid Boreas coordinates detected")
            
            return xyz, intensity
            
        except Exception as e:
            raise ValueError(f"Failed to load Boreas format: {str(e)}")