"""
Boreas processed point cloud loader
"""

import numpy as np
from typing import Tuple, Optional
from .base_loader import BaseLoader


class BoreasProcessedLoader(BaseLoader):
    """Boreas processed point cloud loader
    
    Handles binary files from Boreas dataset preprocessing pipeline.
    Common formats:
    - 3 floats per point (x, y, z) - float32
    - 4 floats per point (x, y, z, intensity) - float32
    - 6 floats per point (x, y, z, nx, ny, nz) - float32
    """
    
    def can_load(self, file_path: str) -> bool:
        """Check if this is a Boreas processed format file"""
        try:
            file_info = self.get_file_info(file_path)
            
            # Check file extension
            if file_info['extension'] != '.bin':
                return False
            
            # Check if file size matches standard MinkLoc3D format first
            size = file_info['size']
            expected_4096_f64 = 4096 * 3 * 8  # Standard MinkLoc3D format: 98304 bytes
            
            # Only match if it's exactly the MinkLoc3D processed size
            if size != expected_4096_f64:
                return False
            
            # Then check path hints for processed boreas patterns
            path_lower = file_path.lower()
            # Only match if path has specific MinkLoc3D processing indicators
            if 'minkloc3d' in path_lower or ('oxford' in path_lower and 'test_' in path_lower):
                return True
            # Or if explicitly marked as processed
            if 'boreas_processed' in path_lower or 'processed/boreas' in path_lower:
                return True

            # Check if file size is divisible by common point formats
            if size % (3 * 8) == 0 or size % (4 * 8) == 0 or size % (3 * 4) == 0 or size % (4 * 4) == 0:
                # Try to load a small sample to verify format
                try:
                    # First try float64 (more common in MinkLoc3D processed data)
                    if size % (3 * 8) == 0:
                        points = np.fromfile(file_path, dtype=np.float64, count=30)  # 10 points * 3
                        if len(points) >= 3:
                            xyz = points.reshape(-1, 3)[:10]
                            if self.validate_coordinates(xyz, max_range=1000.0):
                                return True

                    if size % (4 * 8) == 0:
                        points = np.fromfile(file_path, dtype=np.float64, count=40)  # 10 points * 4
                        if len(points) >= 4:
                            xyz = points.reshape(-1, 4)[:10, :3]
                            if self.validate_coordinates(xyz, max_range=1000.0):
                                return True

                    # Fallback to float32
                    if size % (3 * 4) == 0:
                        points = np.fromfile(file_path, dtype=np.float32, count=30)  # 10 points * 3
                        if len(points) >= 3:
                            xyz = points.reshape(-1, 3)[:10]
                            if self.validate_coordinates(xyz, max_range=1000.0):
                                return True

                    if size % (4 * 4) == 0:
                        points = np.fromfile(file_path, dtype=np.float32, count=40)  # 10 points * 4
                        if len(points) >= 4:
                            xyz = points.reshape(-1, 4)[:10, :3]
                            if self.validate_coordinates(xyz, max_range=1000.0):
                                return True
                except:
                    pass

            return False
            
        except Exception:
            return False
    
    def load(self, file_path: str) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """Load Boreas processed format point cloud"""
        try:
            file_info = self.get_file_info(file_path)
            size = file_info['size']
            
            # Auto-detect data type based on file size patterns
            # Standard MinkLoc3D format: 4096 points × 3 coordinates
            expected_4096_f64 = 4096 * 3 * 8  # 98304 bytes
            expected_4096_f32 = 4096 * 3 * 4  # 49152 bytes
            
            if size == expected_4096_f64:
                # Standard MinkLoc3D format: 4096 points, 3 coordinates, float64
                points = np.fromfile(file_path, dtype=np.float64)
                points = points.reshape(-1, 3)
                xyz = points
                intensity = None
                
            elif size == expected_4096_f32:
                # Alternative format: 4096 points, 3 coordinates, float32
                points = np.fromfile(file_path, dtype=np.float32)
                points = points.reshape(-1, 3)
                xyz = points
                intensity = None
                
            # Legacy format detection (fallback)
            elif size % (3 * 8) == 0:
                # 3 doubles per point (x, y, z) - float64
                points = np.fromfile(file_path, dtype=np.float64)
                points = points.reshape(-1, 3)
                xyz = points
                intensity = None
                
            elif size % (4 * 8) == 0:
                # 4 doubles per point (x, y, z, intensity) - float64
                points = np.fromfile(file_path, dtype=np.float64)
                points = points.reshape(-1, 4)
                xyz = points[:, :3]
                intensity = points[:, 3]
                
            elif size % (3 * 4) == 0:
                # 3 floats per point (x, y, z) - float32
                points = np.fromfile(file_path, dtype=np.float32)
                points = points.reshape(-1, 3)
                xyz = points
                intensity = None
                
            elif size % (4 * 4) == 0:
                # 4 floats per point (x, y, z, intensity) - float32
                points = np.fromfile(file_path, dtype=np.float32)
                points = points.reshape(-1, 4)
                xyz = points[:, :3]
                intensity = points[:, 3]
                
            else:
                # Try to auto-detect by attempting different data types
                try:
                    # First try float64
                    points = np.fromfile(file_path, dtype=np.float64)
                    if len(points) % 3 == 0:
                        points = points.reshape(-1, 3)
                        xyz = points
                        intensity = None
                    elif len(points) % 4 == 0:
                        points = points.reshape(-1, 4)
                        xyz = points[:, :3]
                        intensity = points[:, 3]
                    else:
                        raise ValueError("Cannot determine point format for float64")
                except:
                    # Fallback to float32
                    points = np.fromfile(file_path, dtype=np.float32)
                    if len(points) % 3 == 0:
                        points = points.reshape(-1, 3)
                        xyz = points
                        intensity = None
                    elif len(points) % 4 == 0:
                        points = points.reshape(-1, 4)
                        xyz = points[:, :3]
                        intensity = points[:, 3]
                    else:
                        raise ValueError(f"Cannot determine point format from {len(points)} floats")
            
            # Validate coordinates
            if not self.validate_coordinates(xyz, max_range=1000.0):
                raise ValueError("Invalid coordinates detected")
            
            print(f"Loaded {len(xyz)} points from {file_info['name']}")
            if intensity is not None:
                print(f"Intensity range: [{np.min(intensity):.3f}, {np.max(intensity):.3f}]")
            
            return xyz, intensity
            
        except Exception as e:
            raise ValueError(f"Failed to load Boreas processed format: {str(e)}")