"""
Point cloud loader manager with auto-detection capabilities
"""

import os
import numpy as np
from typing import Tuple, Optional, List
from .base_loader import BaseLoader
from .kitti_loader import KittiLoader
from .nclt_loader import NcltLoader
from .oxford_loader import OxfordLoader
from .boreas_loader import BoreasLoader
from .generic_loader import XyzFloat32Loader, XyzFloat64Loader, XyziFloat32Loader


class LoaderManager:
    """Manager for point cloud loaders with auto-detection"""
    
    def __init__(self):
        # Initialize all available loaders
        # Order matters: more specific loaders first, generic ones last
        self.loaders = [
            KittiLoader(),
            NcltLoader(),
            OxfordLoader(),
            BoreasLoader(),
            XyziFloat32Loader(),
            XyzFloat64Loader(),
            XyzFloat32Loader(),
        ]
        
        # Create a mapping for manual format selection
        self.format_mapping = {
            'auto': self.auto_detect_and_load,
            'kitti': KittiLoader(),
            'nclt': NcltLoader(),
            'oxford': OxfordLoader(),
            'boreas': BoreasLoader(),
            'xyz_float32': XyzFloat32Loader(),
            'xyz_float64': XyzFloat64Loader(),
            'xyzi_float32': XyziFloat32Loader(),
        }
    
    def get_available_formats(self) -> List[str]:
        """Get list of available format types"""
        return list(self.format_mapping.keys())
    
    def auto_detect_and_load(self, file_path: str) -> Tuple[np.ndarray, Optional[np.ndarray], str]:
        """Auto-detect format and load point cloud"""
        for loader in self.loaders:
            try:
                if loader.can_load(file_path):
                    xyz, intensity = loader.load(file_path)
                    return xyz, intensity, loader.name
            except Exception:
                continue
        
        raise ValueError(f"No suitable loader found for file: {file_path}")
    
    def load_pointcloud(self, file_path: str, format_type: str = 'auto') -> Tuple[np.ndarray, Optional[np.ndarray], str]:
        """
        Load point cloud from file
        
        Args:
            file_path: Path to the point cloud file
            format_type: Format type ('auto' for auto-detection or specific format)
            
        Returns:
            Tuple of (xyz_coordinates, intensity_values, detected_format)
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if format_type not in self.format_mapping:
            raise ValueError(f"Unsupported format type: {format_type}")
        
        loader_or_method = self.format_mapping[format_type]
        
        if format_type == 'auto':
            return loader_or_method(file_path)
        else:
            # Use specific loader
            loader = loader_or_method
            xyz, intensity = loader.load(file_path)
            return xyz, intensity, loader.name
    
    def get_loader_info(self) -> dict:
        """Get information about available loaders"""
        info = {}
        for format_name, loader_or_method in self.format_mapping.items():
            if format_name == 'auto':
                info[format_name] = "Auto-detection using all available loaders"
            else:
                info[format_name] = f"{loader_or_method.__class__.__name__}: {loader_or_method.__doc__.split('\n')[1].strip() if loader_or_method.__doc__ else 'No description'}"
        
        return info