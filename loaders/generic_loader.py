"""
Generic point cloud format loaders
"""

import numpy as np
from typing import Tuple, Optional
from .base_loader import BaseLoader


class XyzFloat32Loader(BaseLoader):
    """Generic XYZ format loader (float32)
    
    Format: binary file with float32 values
    Each point consists of: x, y, z coordinates (3 float32 values)
    """
    
    def can_load(self, file_path: str) -> bool:
        """Check if this is a XYZ float32 format file"""
        try:
            file_info = self.get_file_info(file_path)
            
            # Check file extension
            if file_info['extension'] != '.bin':
                return False
            
            # Check if file size is divisible by 12 (3 floats * 4 bytes each)
            if file_info['size'] % 12 != 0:
                return False
            
            # Try to load a small sample to verify format
            try:
                xyz = np.fromfile(file_path, dtype=np.float32, count=12).reshape(-1, 3)  # Read first 4 points
                if self.validate_coordinates(xyz):
                    return True
            except:
                pass
                
            return False
            
        except Exception:
            return False
    
    def load(self, file_path: str) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """Load XYZ float32 format point cloud"""
        try:
            xyz = np.fromfile(file_path, dtype=np.float32).reshape(-1, 3)
            
            # Validate coordinates
            if not self.validate_coordinates(xyz):
                raise ValueError("Invalid XYZ float32 coordinates detected")
            
            return xyz, None
            
        except Exception as e:
            raise ValueError(f"Failed to load XYZ float32 format: {str(e)}")


class XyzFloat64Loader(BaseLoader):
    """Generic XYZ format loader (float64)
    
    Format: binary file with float64 values
    Each point consists of: x, y, z coordinates (3 float64 values)
    """
    
    def can_load(self, file_path: str) -> bool:
        """Check if this is a XYZ float64 format file"""
        try:
            file_info = self.get_file_info(file_path)
            
            # Check file extension
            if file_info['extension'] != '.bin':
                return False
            
            # Check if file size is divisible by 24 (3 doubles * 8 bytes each)
            if file_info['size'] % 24 != 0:
                return False
            
            # Try to load a small sample to verify format
            try:
                xyz = np.fromfile(file_path, dtype=np.float64, count=12).reshape(-1, 3)  # Read first 4 points
                if self.validate_coordinates(xyz):
                    return True
            except:
                pass
                
            return False
            
        except Exception:
            return False
    
    def load(self, file_path: str) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """Load XYZ float64 format point cloud"""
        try:
            xyz = np.fromfile(file_path, dtype=np.float64).reshape(-1, 3)
            
            # Validate coordinates
            if not self.validate_coordinates(xyz):
                raise ValueError("Invalid XYZ float64 coordinates detected")
            
            return xyz, None
            
        except Exception as e:
            raise ValueError(f"Failed to load XYZ float64 format: {str(e)}")


class XyziFloat32Loader(BaseLoader):
    """Generic XYZI format loader (float32)
    
    Format: binary file with float32 values
    Each point consists of: x, y, z, intensity (4 float32 values)
    """
    
    def can_load(self, file_path: str) -> bool:
        """Check if this is a XYZI float32 format file"""
        try:
            file_info = self.get_file_info(file_path)
            
            # Check file extension
            if file_info['extension'] != '.bin':
                return False
            
            # Check if file size is divisible by 16 (4 floats * 4 bytes each)
            if file_info['size'] % 16 != 0:
                return False
            
            # Try to load a small sample to verify format
            try:
                points = np.fromfile(file_path, dtype=np.float32, count=16).reshape(-1, 4)  # Read first 4 points
                xyz = points[:, :3]
                if self.validate_coordinates(xyz):
                    return True
            except:
                pass
                
            return False
            
        except Exception:
            return False
    
    def load(self, file_path: str) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """Load XYZI float32 format point cloud"""
        try:
            points = np.fromfile(file_path, dtype=np.float32).reshape(-1, 4)
            xyz = points[:, :3]
            intensity = points[:, 3]
            
            # Validate coordinates
            if not self.validate_coordinates(xyz):
                raise ValueError("Invalid XYZI float32 coordinates detected")
            
            return xyz, intensity
            
        except Exception as e:
            raise ValueError(f"Failed to load XYZI float32 format: {str(e)}")