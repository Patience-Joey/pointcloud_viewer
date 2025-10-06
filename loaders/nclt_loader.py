"""
NCLT dataset point cloud loader
"""

import struct
import os
import numpy as np
from typing import Tuple, Optional
from .base_loader import BaseLoader


class NcltLoader(BaseLoader):
    """NCLT dataset point cloud loader
    
    NCLT format: Complex binary structure with packets
    Each packet contains:
    - Magic header (8 bytes)
    - Number of hits (4 bytes)
    - Timestamp (8 bytes)
    - Padding (4 bytes)
    - Points data (8 bytes per point: x, y, z as uint16, intensity and laser_id as uint8)
    """
    
    def can_load(self, file_path: str) -> bool:
        """Check if this is an NCLT format file"""
        try:
            # Check path hints first
            path_lower = file_path.lower()
            if 'nclt' in path_lower:
                return True
            
            # Try to parse a small portion to verify format
            try:
                with open(file_path, 'rb') as f:
                    # Try to read first packet structure
                    magic = f.read(8)
                    if len(magic) < 8:
                        return False
                    
                    num_hits_data = f.read(4)
                    if len(num_hits_data) < 4:
                        return False
                        
                    num_hits = struct.unpack('<I', num_hits_data)[0]
                    
                    # Reasonable number of hits check
                    if 0 < num_hits < 100000:
                        return True
                        
            except:
                pass
                
            return False
            
        except Exception:
            return False
    
    def load(self, file_path: str) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """Load NCLT format point cloud"""
        try:
            points_data = []
            
            with open(file_path, 'rb') as f_bin:
                while True:
                    # Read magic header (8 bytes)
                    magic = f_bin.read(8)
                    if magic == b'':  # EOF
                        break
                    
                    # Verify magic number
                    if len(magic) < 8:
                        break
                        
                    # Read number of hits and timestamp
                    num_hits_data = f_bin.read(4)
                    utime_data = f_bin.read(8)
                    padding = f_bin.read(4)
                    
                    if len(num_hits_data) < 4 or len(utime_data) < 8:
                        break
                        
                    num_hits = struct.unpack('<I', num_hits_data)[0]
                    utime = struct.unpack('<Q', utime_data)[0]
                    
                    # Sanity check for number of hits
                    if num_hits > 100000:  # Skip unreasonable packets
                        continue
                    
                    # Read points for this packet
                    for i in range(num_hits):
                        try:
                            # Read x, y, z as 2-byte unsigned integers
                            x_data = f_bin.read(2)
                            y_data = f_bin.read(2)  
                            z_data = f_bin.read(2)
                            i_data = f_bin.read(1)  # intensity
                            l_data = f_bin.read(1)  # laser_id
                            
                            if len(x_data) < 2 or len(y_data) < 2 or len(z_data) < 2 or len(i_data) < 1 or len(l_data) < 1:
                                break
                                
                            x_raw = struct.unpack('<H', x_data)[0]
                            y_raw = struct.unpack('<H', y_data)[0]
                            z_raw = struct.unpack('<H', z_data)[0]
                            intensity = struct.unpack('B', i_data)[0]
                            laser_id = struct.unpack('B', l_data)[0]
                            
                            # Convert coordinates (from NCLT conversion function)
                            scaling = 0.005  # 5 mm
                            offset = -100.0
                            x = x_raw * scaling + offset
                            y = y_raw * scaling + offset
                            z = z_raw * scaling + offset
                            
                            points_data.append([x, y, z, intensity])
                            
                        except Exception:
                            break
            
            if not points_data:
                # Fallback: try to load as simple float array
                return self._load_fallback(file_path)
                
            points = np.array(points_data)
            xyz = points[:, :3]
            intensity = points[:, 3]
            
            # Validate coordinates
            if not self.validate_coordinates(xyz, max_range=1000.0):
                return self._load_fallback(file_path)
            
            return xyz, intensity
            
        except Exception as e:
            # Try fallback method
            return self._load_fallback(file_path)
    
    def _load_fallback(self, file_path: str) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """Fallback loading method for NCLT files - handle raw 8-byte point format"""
        try:
            # Try loading as raw 8-byte points (x,y,z as uint16 + intensity,laser_id as uint8)
            file_size = os.path.getsize(file_path)
            if file_size % 8 == 0:  # Each point is 8 bytes
                points_data = []
                with open(file_path, 'rb') as f:
                    while True:
                        data = f.read(8)
                        if len(data) < 8:
                            break
                        
                        # Unpack: x, y, z as uint16, intensity and laser_id as uint8
                        x_raw, y_raw, z_raw, intensity, laser_id = struct.unpack('<HHHBB', data)
                        
                        # Apply NCLT coordinate scaling
                        scaling = 0.005  # 5 mm resolution
                        offset = -100.0
                        x = x_raw * scaling + offset
                        y = y_raw * scaling + offset  
                        z = z_raw * scaling + offset
                        
                        points_data.append([x, y, z, intensity])
                
                if points_data:
                    points = np.array(points_data)
                    xyz = points[:, :3]
                    intensity = points[:, 3]
                    
                    if self.validate_coordinates(xyz, max_range=1000.0):
                        return xyz, intensity
            
            # If 8-byte format doesn't work, try float32 format
            points = np.fromfile(file_path, dtype=np.float32)
            if len(points) % 5 == 0:
                points = points.reshape(-1, 5)
                xyz = points[:, :3]
                if self.validate_coordinates(xyz, max_range=1000.0):
                    intensity = points[:, 3]
                    return xyz, intensity
            
            raise ValueError("Fallback method failed")
        except Exception as e:
            raise ValueError(f"Cannot parse NCLT format: {str(e)}")