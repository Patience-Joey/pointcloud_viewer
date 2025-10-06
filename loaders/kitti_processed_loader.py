"""
KITTI processed dataset point cloud loader
Handles processed KITTI point cloud files with double precision coordinates
"""

import numpy as np
from typing import Tuple, Optional
from .base_loader import BaseLoader


class KittiProcessedLoader(BaseLoader):
    """KITTI processed dataset point cloud loader
    
    Format: binary file with float64 values
    Each point consists of: x, y, z (3 float64 values, 24 bytes per point)
    This format is used for processed/filtered KITTI datasets
    """
    
    def can_load(self, file_path: str) -> bool:
        """Check if this is a processed KITTI format file"""
        try:
            file_info = self.get_file_info(file_path)
            
            # Check file extension
            if file_info['extension'] != '.bin':
                return False
            
            # Check if file size is divisible by 24 (3 double * 8 bytes each)
            if file_info['size'] % 24 != 0:
                return False
            
            # Check path hints for processed KITTI data
            path_lower = file_path.lower()
            kitti_indicators = ['kitti', 'seq_', 'pointcloud_', 'overlap']
            if any(indicator in path_lower for indicator in kitti_indicators):
                # Try to load a small sample to verify format
                try:
                    points = np.fromfile(file_path, dtype=np.float64, count=15)  # Read first 5 points
                    if len(points) >= 3:
                        points = points.reshape(-1, 3)
                        xyz = points[:, :3]
                        # Processed KITTI data typically has smaller coordinate ranges
                        if self.validate_coordinates(xyz, max_range=10.0):
                            # Additional check: coordinates should be reasonable for LiDAR data
                            ranges = np.ptp(xyz, axis=0)  # range in each dimension
                            if np.all(ranges > 0.01):  # Should have some variation in all dimensions
                                return True
                except:
                    pass
            
            # Fallback: try to detect format by data characteristics
            try:
                # Sample more data for better detection
                sample_size = min(file_info['size'] // 24, 100)  # Sample up to 100 points
                if sample_size >= 3:
                    points = np.fromfile(file_path, dtype=np.float64, count=sample_size * 3)
                    points = points.reshape(-1, 3)
                    
                    # Check if data looks like processed point cloud
                    if self.validate_coordinates(points, max_range=10.0):
                        # Check data distribution - should have reasonable spread
                        std_devs = np.std(points, axis=0)
                        if np.all(std_devs > 0.01) and np.all(std_devs < 5.0):
                            return True
            except:
                pass
                
            return False
            
        except Exception:
            return False
    
    def load(self, file_path: str) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """Load processed KITTI format point cloud"""
        try:
            # Load binary file as float64 array and reshape to Nx3
            points = np.fromfile(file_path, dtype=np.float64).reshape(-1, 3)
            
            # Extract coordinates (no intensity data in this format)
            xyz = points[:, :3]  # x, y, z coordinates
            
            # Validate coordinates
            if not self.validate_coordinates(xyz, max_range=10.0):
                raise ValueError("Invalid processed KITTI coordinates detected")
            
            # No intensity data available in this format
            return xyz, None
            
        except Exception as e:
            raise ValueError(f"Failed to load processed KITTI format: {str(e)}")