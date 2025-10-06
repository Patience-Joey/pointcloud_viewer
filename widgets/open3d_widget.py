"""
Open3D visualization widget embedded in Qt
"""

import numpy as np
import open3d as o3d
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                            QLabel, QFileDialog, QMessageBox)
from PyQt5.QtCore import Qt, QTimer
import matplotlib.pyplot as plt
from threads import Open3DVisualizationThread


class Open3DWidget(QWidget):
    """Open3D visualization widget embedded in Qt"""
    
    def __init__(self):
        super().__init__()
        self.vis = None
        self.pcd = None
        self.coordinate_frame = None
        self.show_axes = False
        self.is_3d_view_open = False
        self.auto_open_timer = None
        self.visualization_thread = None  # Thread for Open3D visualization
        self.setup_ui()
        
    def __del__(self):
        """Destructor - cleanup Open3D resources"""
        self.cleanup_resources()
        
    def cleanup_resources(self):
        """Clean up all Open3D and Qt resources"""
        try:
            # Stop and cleanup timer
            if self.auto_open_timer is not None:
                if hasattr(self.auto_open_timer, 'stop'):
                    self.auto_open_timer.stop()
                if hasattr(self.auto_open_timer, 'deleteLater'):
                    self.auto_open_timer.deleteLater()
                self.auto_open_timer = None

            # Stop and cleanup visualization thread
            if self.visualization_thread is not None:
                if self.visualization_thread.isRunning():
                    self.visualization_thread.stop_visualization()
                    self.visualization_thread.quit()
                    if not self.visualization_thread.wait(3000):  # Wait up to 3 seconds
                        print("Warning: Visualization thread did not stop gracefully")
                        self.visualization_thread.terminate()
                        self.visualization_thread.wait(1000)
                self.visualization_thread.deleteLater()
                self.visualization_thread = None

            # Clear Open3D objects (these are now managed by the thread)
            if self.vis is not None:
                try:
                    self.vis.destroy_window()
                except:
                    pass
                self.vis = None

            # Clear point cloud data
            self.pcd = None
            self.coordinate_frame = None
            self.is_3d_view_open = False

        except Exception as e:
            print(f"Error in Open3D cleanup: {e}")
        
    def setup_ui(self):
        layout = QVBoxLayout()
        
        # Control buttons
        controls = QHBoxLayout()
        
        self.reset_view_btn = QPushButton("Reset View")
        self.screenshot_btn = QPushButton("Screenshot")
        self.show_axes_btn = QPushButton("Show Axes")
        self.fullscreen_btn = QPushButton("Interactive 3D View")
        
        controls.addWidget(self.reset_view_btn)
        controls.addWidget(self.screenshot_btn)
        controls.addWidget(self.show_axes_btn)
        controls.addWidget(self.fullscreen_btn)
        controls.addStretch()
        
        layout.addLayout(controls)
        
        # Open3D display area placeholder
        self.o3d_placeholder = QLabel("Open3D 3D Point Cloud Display Area\nPlease load a point cloud file")
        self.o3d_placeholder.setAlignment(Qt.AlignCenter)
        self.o3d_placeholder.setStyleSheet("border: 2px dashed #aaa; background-color: #f5f5f5;")
        self.o3d_placeholder.setMinimumHeight(400)
        
        layout.addWidget(self.o3d_placeholder)
        self.setLayout(layout)
        
        # Connect signals
        self.reset_view_btn.clicked.connect(self.reset_view)
        self.screenshot_btn.clicked.connect(self.take_screenshot)
        self.show_axes_btn.clicked.connect(self.toggle_axes)
        self.fullscreen_btn.clicked.connect(self.show_interactive_view)
    
    def close_3d_view(self):
        """强制关闭3D视图状态，为新点云做准备"""
        self.is_3d_view_open = False
        # 取消待执行的自动打开定时器
        if self.auto_open_timer is not None:
            try:
                self.auto_open_timer.stop()
                self.auto_open_timer.deleteLater()
            except:
                pass
            self.auto_open_timer = None

        # Stop and cleanup visualization thread
        if self.visualization_thread is not None:
            if self.visualization_thread.isRunning():
                self.visualization_thread.stop_visualization()
                self.visualization_thread.quit()
                self.visualization_thread.wait(1000)  # Wait up to 1 second
            self.visualization_thread.deleteLater()
            self.visualization_thread = None

        # Clean up visualizer if exists (legacy cleanup)
        if self.vis is not None:
            try:
                self.vis.destroy_window()
            except:
                pass
            self.vis = None
    
    def _safe_show_interactive_view(self):
        """安全的3D视图打开方法，用于定时器回调"""
        try:
            if self.pcd is not None and not self.is_3d_view_open:
                self.show_interactive_view()
        except Exception as e:
            print(f"Error in auto-opening 3D view: {e}")
        finally:
            # 清理定时器引用
            if self.auto_open_timer is not None:
                self.auto_open_timer = None
    
    def update_pointcloud(self, xyz, intensity=None, point_size=2.0, color_mode='Height (Z)', auto_open=False):
        """Update point cloud display with enhanced coloring options"""
        try:
            # 如果有新的点云加载，重置3D视图状态
            self.close_3d_view()
            
            # Clear previous point cloud data to free memory
            if self.pcd is not None:
                del self.pcd
            if self.coordinate_frame is not None:
                del self.coordinate_frame
            
            # Store current settings
            self.current_point_size = point_size
            self.current_color_mode = color_mode
            
            # Validate input data
            if xyz is None or len(xyz) == 0:
                raise ValueError("Empty point cloud data")
            
            # Create new point cloud with memory-safe approach
            self.pcd = o3d.geometry.PointCloud()
            try:
                self.pcd.points = o3d.utility.Vector3dVector(xyz)
            except Exception as e:
                raise ValueError(f"Failed to create point cloud geometry: {e}")
            
            # Apply coloring based on selected mode
            if color_mode == 'Intensity' and intensity is not None:
                # Color by intensity
                intensity_norm = (intensity - intensity.min()) / (intensity.max() - intensity.min() + 1e-8)
                colors = plt.cm.plasma(intensity_norm)[:, :3]  # Use plasma colormap for intensity
            elif color_mode == 'Distance':
                # Color by distance from origin
                distances = np.sqrt(np.sum(xyz**2, axis=1))
                dist_norm = (distances - distances.min()) / (distances.max() - distances.min() + 1e-8)
                colors = plt.cm.jet(dist_norm)[:, :3]  # Use jet colormap for distance
            elif color_mode == 'Uniform':
                # Uniform white color
                colors = np.ones((len(xyz), 3)) * 0.8  # Light gray
            else:  # Default: Height (Z)
                # Color by height (Z coordinate) - enhanced
                z_norm = (xyz[:, 2] - xyz[:, 2].min()) / (xyz[:, 2].max() - xyz[:, 2].min() + 1e-8)
                colors = plt.cm.viridis(z_norm)[:, :3]  # Use viridis for height
            
            self.pcd.colors = o3d.utility.Vector3dVector(colors)
            
            # Estimate normals for better shading (optional, can be slow for large clouds)
            try:
                if len(xyz) < 100000:  # Only for smaller point clouds
                    self.pcd.estimate_normals()
                    self.pcd.normalize_normals()
            except:
                pass
            
            # Create coordinate frame for reference
            bbox = self.pcd.get_axis_aligned_bounding_box()
            bbox_size = bbox.get_extent().max()
            frame_size = bbox_size * 0.1
            self.coordinate_frame = o3d.geometry.TriangleMesh.create_coordinate_frame(size=frame_size)
            
            # Update placeholder text with enhanced info
            if auto_open:
                status_text = "Auto-opening 3D view..."
            else:
                status_text = "Click '3D View' button to open interactive 3D visualization"
            
            self.o3d_placeholder.setText(f"Point cloud loaded: {len(xyz):,} points\nColor mode: {color_mode}\nPoint size: {point_size:.1f}\n\n{status_text}\n\nMouse Controls:\n• Left Mouse: Rotate view\n• Mouse Wheel: Zoom in/out\n• Shift + Left Mouse: Pan\n• Ctrl + Left Mouse: Roll view\n• R: Reset view\n• H: Toggle help")
            
            # 自动打开3D视角 - 只有在设置为auto_open且没有3D窗口打开时才自动打开
            if auto_open and not self.is_3d_view_open:
                # 先取消之前的定时器（如果存在）
                if self.auto_open_timer is not None:
                    self.auto_open_timer.stop()
                    self.auto_open_timer = None
                
                # 使用Qt定时器延迟打开3D视角
                from PyQt5.QtCore import QTimer
                self.auto_open_timer = QTimer()
                self.auto_open_timer.setSingleShot(True)
                self.auto_open_timer.timeout.connect(self._safe_show_interactive_view)
                self.auto_open_timer.start(500)  # 500ms延迟
            elif not auto_open:
                # 如果不需要自动打开，取消任何现有的定时器
                if self.auto_open_timer is not None:
                    self.auto_open_timer.stop()
                    self.auto_open_timer = None
            
        except Exception as e:
            self.o3d_placeholder.setText(f"Display error: {str(e)}")
    
    def show_interactive_view(self):
        """Show interactive Open3D window using non-blocking thread"""
        if self.pcd is not None:
            # Check if there's already a visualization running
            if self.visualization_thread is not None and self.visualization_thread.isRunning():
                QMessageBox.information(
                    self,
                    "3D View",
                    "A 3D view is already open. You can open multiple views if needed."
                )
                # Allow multiple windows, so we continue

            try:
                # Get current settings
                point_size = getattr(self, 'current_point_size', 2.0)

                # Create new visualization thread
                self.visualization_thread = Open3DVisualizationThread(
                    pcd=self.pcd,
                    coordinate_frame=self.coordinate_frame if self.show_axes else None,
                    show_axes=self.show_axes,
                    point_size=point_size
                )

                # Connect signals
                self.visualization_thread.visualization_started.connect(self.on_visualization_started)
                self.visualization_thread.visualization_finished.connect(self.on_visualization_finished)
                self.visualization_thread.error_occurred.connect(self.on_visualization_error)

                # Start the thread (non-blocking)
                self.visualization_thread.start()

                # Update UI immediately
                self.is_3d_view_open = True
                self.o3d_placeholder.setText(
                    f"3D Visualization Active\n\n"
                    f"Points: {len(self.pcd.points):,}\n"
                    f"Point size: {point_size:.1f}\n"
                    f"Show axes: {self.show_axes}\n\n"
                    f"🎯 3D window opened in separate thread\n"
                    f"📱 Main interface remains responsive\n"
                    f"🖱️ You can continue working here while 3D view is open\n\n"
                    f"Mouse Controls in 3D window:\n"
                    f"• Left Mouse: Rotate view\n"
                    f"• Mouse Wheel: Zoom in/out\n"
                    f"• Shift + Left Mouse: Pan\n"
                    f"• Ctrl + Left Mouse: Roll view"
                )

            except Exception as e:
                print(f"Error starting 3D visualization: {e}")
                self.o3d_placeholder.setText(f"3D View Error: {str(e)}\nTry loading the point cloud again.")

        else:
            QMessageBox.warning(self, "No Data", "No point cloud loaded. Please load a point cloud file first.")

    def on_visualization_started(self):
        """Called when visualization thread starts"""
        print("3D visualization started in separate thread")

    def on_visualization_finished(self):
        """Called when visualization thread finishes"""
        print("3D visualization finished")
        self.is_3d_view_open = False

        # Update placeholder text
        if hasattr(self, 'current_point_size'):
            point_size = self.current_point_size
        else:
            point_size = 2.0

        if self.pcd is not None:
            self.o3d_placeholder.setText(
                f"Point cloud loaded: {len(self.pcd.points):,} points\n"
                f"Point size: {point_size:.1f}\n\n"
                f"Click 'Interactive 3D View' to open visualization\n\n"
                f"Mouse Controls:\n"
                f"• Left Mouse: Rotate view\n"
                f"• Mouse Wheel: Zoom in/out\n"
                f"• Shift + Left Mouse: Pan\n"
                f"• Ctrl + Left Mouse: Roll view"
            )

    def on_visualization_error(self, error_message):
        """Called when visualization thread encounters an error"""
        print(f"3D visualization error: {error_message}")
        self.is_3d_view_open = False
        self.o3d_placeholder.setText(f"3D View Error: {error_message}\nTry loading the point cloud again.")
        QMessageBox.critical(self, "3D Visualization Error", f"Error in 3D view:\n{error_message}")
    
    def toggle_axes(self):
        """Toggle coordinate axes display"""
        self.show_axes = not self.show_axes
        if self.show_axes:
            self.show_axes_btn.setText("Hide Axes")
        else:
            self.show_axes_btn.setText("Show Axes")
    
    def reset_view(self):
        """Reset view (placeholder for future implementation)"""
        self.o3d_placeholder.setText(self.o3d_placeholder.text() + "\n\nView reset - reopen Interactive 3D View to see changes")
    
    def take_screenshot(self):
        """Take screenshot"""
        filename, _ = QFileDialog.getSaveFileName(self, "Save Screenshot", "pointcloud_screenshot.png", "PNG files (*.png)")
        if filename:
            self.o3d_placeholder.setText(self.o3d_placeholder.text() + f"\n\nScreenshot will be saved when using Interactive 3D View\nFilename: {filename}")