"""
Matplotlib 2D visualization widget for Point Cloud Viewer
"""

import numpy as np
from PyQt5.QtWidgets import QWidget, QVBoxLayout
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


class MatplotlibWidget(QWidget):
    """Matplotlib 2D visualization widget"""
    
    def __init__(self):
        super().__init__()
        self.setup_ui()
    
    def setup_ui(self):
        layout = QVBoxLayout()
        
        self.figure = Figure(figsize=(12, 8))
        self.canvas = FigureCanvas(self.figure)
        
        layout.addWidget(self.canvas)
        self.setLayout(layout)
    
    def update_pointcloud(self, xyz, intensity=None, subsample=5000):
        """Update 2D point cloud display"""
        self.figure.clear()
        
        # Subsample for performance
        if len(xyz) > subsample:
            indices = np.random.choice(len(xyz), subsample, replace=False)
            xyz_sub = xyz[indices]
            intensity_sub = intensity[indices] if intensity is not None else None
        else:
            xyz_sub = xyz
            intensity_sub = intensity
        
        # Create subplots
        ax1 = self.figure.add_subplot(2, 2, 1)
        ax2 = self.figure.add_subplot(2, 2, 2)
        ax3 = self.figure.add_subplot(2, 2, 3)
        ax4 = self.figure.add_subplot(2, 2, 4)
        
        color_data = intensity_sub if intensity_sub is not None else xyz_sub[:, 2]
        
        # Top view (X-Y)
        ax1.scatter(xyz_sub[:, 0], xyz_sub[:, 1], c=color_data, s=1, alpha=0.6, cmap='viridis')
        ax1.set_xlabel('X (meters)')
        ax1.set_ylabel('Y (meters)')
        ax1.set_title('Top View (X-Y)')
        ax1.axis('equal')
        ax1.grid(True, alpha=0.3)
        
        # Side view (X-Z)
        ax2.scatter(xyz_sub[:, 0], xyz_sub[:, 2], c=color_data, s=1, alpha=0.6, cmap='viridis')
        ax2.set_xlabel('X (meters)')
        ax2.set_ylabel('Z (meters)')
        ax2.set_title('Side View (X-Z)')
        ax2.grid(True, alpha=0.3)
        
        # Front view (Y-Z)
        ax3.scatter(xyz_sub[:, 1], xyz_sub[:, 2], c=color_data, s=1, alpha=0.6, cmap='viridis')
        ax3.set_xlabel('Y (meters)')
        ax3.set_ylabel('Z (meters)')
        ax3.set_title('Front View (Y-Z)')
        ax3.grid(True, alpha=0.3)
        
        # Height distribution
        ax4.hist(xyz_sub[:, 2], bins=50, alpha=0.7, color='skyblue', edgecolor='black')
        ax4.set_xlabel('Z Coordinate (meters)')
        ax4.set_ylabel('Point Count')
        ax4.set_title('Height Distribution')
        ax4.grid(True, alpha=0.3)
        
        self.figure.tight_layout()
        self.canvas.draw()