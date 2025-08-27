#!/usr/bin/env python3
"""
Point Cloud Viewer with Qt GUI and Open3D
Interactive 3D point cloud visualization tool for various binary formats
"""

import sys
import os
import numpy as np
import open3d as o3d
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                            QPushButton, QListWidget, QLabel, QSlider, QComboBox,
                            QWidget, QFileDialog, QTextEdit, QSplitter, QGroupBox,
                            QProgressBar, QCheckBox, QSpinBox, QDoubleSpinBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import threading
import glob

from loaders import LoaderManager


class LoadPointCloudThread(QThread):
    """Asynchronous point cloud loading thread"""
    finished = pyqtSignal(object, object, str)  # xyz, intensity, format_name
    error = pyqtSignal(str)
    progress = pyqtSignal(int)
    
    def __init__(self, file_path, format_type='auto'):
        super().__init__()
        self.file_path = file_path
        self.format_type = format_type
        self.loader_manager = LoaderManager()
    
    def run(self):
        try:
            self.progress.emit(25)
            xyz, intensity, format_name = self.loader_manager.load_pointcloud(self.file_path, self.format_type)
            self.progress.emit(75)
            self.finished.emit(xyz, intensity, format_name)
            self.progress.emit(100)
        except Exception as e:
            self.error.emit(str(e))

class Open3DWidget(QWidget):
    """Open3D visualization widget embedded in Qt"""
    
    def __init__(self):
        super().__init__()
        self.vis = None
        self.pcd = None
        self.coordinate_frame = None
        self.show_axes = False
        self.is_3d_view_open = False  # 添加状态跟踪
        self.auto_open_timer = None  # 添加定时器
        self.setup_ui()
        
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
            self.auto_open_timer.stop()
            self.auto_open_timer = None
    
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
    
    def update_pointcloud(self, xyz, intensity=None, point_size=2.0, color_mode='Height (Z)'):
        """Update point cloud display with enhanced coloring options"""
        try:
            # 如果有新的点云加载，重置3D视图状态
            self.close_3d_view()
            
            # Store current settings
            self.current_point_size = point_size
            self.current_color_mode = color_mode
            
            self.pcd = o3d.geometry.PointCloud()
            self.pcd.points = o3d.utility.Vector3dVector(xyz)
            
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
            self.o3d_placeholder.setText(f"Point cloud loaded: {len(xyz):,} points\nColor mode: {color_mode}\nPoint size: {point_size:.1f}\n\nAuto-opening 3D view...\n\nMouse Controls:\n• Left Mouse: Rotate view\n• Mouse Wheel: Zoom in/out\n• Shift + Left Mouse: Pan\n• Ctrl + Left Mouse: Roll view\n• R: Reset view\n• H: Toggle help")
            
            # 自动打开3D视角 - 只在没有3D窗口打开时才自动打开
            if not self.is_3d_view_open:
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
            
        except Exception as e:
            self.o3d_placeholder.setText(f"Display error: {str(e)}")
    
    def show_interactive_view(self):
        """Show interactive Open3D window with enhanced visualization quality"""
        if self.pcd is not None and not self.is_3d_view_open:
            self.is_3d_view_open = True  # 标记3D视图已打开
            
            try:
                geometries = [self.pcd]
                
                if self.show_axes:
                    geometries.append(self.coordinate_frame)
                
                # Create custom visualizer for better control
                vis = o3d.visualization.Visualizer()
                vis.create_window(
                    window_name="Interactive Point Cloud Viewer - Enhanced Quality",
                    width=1200,
                    height=900,
                    left=50,
                    top=50
                )
                
                # Add geometries
                for geom in geometries:
                    vis.add_geometry(geom)
                
                # Get render option and enhance quality
                render_option = vis.get_render_option()
                
                # Enhance point cloud rendering - use current point size setting
                render_option.point_size = self.current_point_size if hasattr(self, 'current_point_size') else 2.0
                render_option.point_color_option = o3d.visualization.PointColorOption.Default
                render_option.background_color = np.array([0.05, 0.05, 0.05])  # Dark background
                
                # Enable high-quality rendering
                render_option.light_on = True
                render_option.show_coordinate_frame = self.show_axes
                
                # Anti-aliasing and smooth rendering
                try:
                    # These may not be available in all Open3D versions
                    render_option.point_show_normal = False
                    render_option.mesh_show_wireframe = False
                    render_option.mesh_show_back_face = False
                except:
                    pass
                
                # Set camera position for better initial view
                ctr = vis.get_view_control()
                
                # Get point cloud bounds for better camera positioning
                bbox = self.pcd.get_axis_aligned_bounding_box()
                center = bbox.get_center()
                
                # Set initial camera position - view from diagonal top-down
                ctr.set_front([0.4, 0.4, 0.8])  # View from top-front-right, looking down
                ctr.set_lookat(center)
                ctr.set_up([0, 0, 1])  # Z-up
                ctr.set_zoom(0.7)  # Slightly closer view
                
                # Run the visualizer (这会阻塞直到窗口关闭)
                vis.run()
                vis.destroy_window()
                
            except Exception as e:
                print(f"Error in 3D view: {e}")
            finally:
                self.is_3d_view_open = False  # 重置状态
                
        elif self.is_3d_view_open:
            print("3D view is already open, please close it first")
        else:
            print("No point cloud loaded")
    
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
        scatter1 = ax1.scatter(xyz_sub[:, 0], xyz_sub[:, 1], c=color_data, s=1, alpha=0.6, cmap='viridis')
        ax1.set_xlabel('X (meters)')
        ax1.set_ylabel('Y (meters)')
        ax1.set_title('Top View (X-Y)')
        ax1.axis('equal')
        ax1.grid(True, alpha=0.3)
        
        # Side view (X-Z)
        scatter2 = ax2.scatter(xyz_sub[:, 0], xyz_sub[:, 2], c=color_data, s=1, alpha=0.6, cmap='viridis')
        ax2.set_xlabel('X (meters)')
        ax2.set_ylabel('Z (meters)')
        ax2.set_title('Side View (X-Z)')
        ax2.grid(True, alpha=0.3)
        
        # Front view (Y-Z)
        scatter3 = ax3.scatter(xyz_sub[:, 1], xyz_sub[:, 2], c=color_data, s=1, alpha=0.6, cmap='viridis')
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

class PointCloudViewer(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.current_xyz = None
        self.current_intensity = None
        self.current_format = None
        self.bin_files = []
        
        # Enable drag and drop
        self.setAcceptDrops(True)
        self.drag_active = False
        
        self.setup_ui()
        self.setup_connections()
        
    def setup_ui(self):
        self.setWindowTitle("Point Cloud Viewer - Qt + Open3D")
        self.setGeometry(100, 100, 1400, 900)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QHBoxLayout(central_widget)
        
        # Left control panel
        left_panel = self.create_control_panel()
        main_layout.addWidget(left_panel, 0)
        
        # Right display area
        right_panel = self.create_display_panel()
        main_layout.addWidget(right_panel, 1)
        
        # Status bar
        self.statusBar().showMessage("Ready - Drag & drop .bin files or directories to load point clouds")
        
    def create_control_panel(self):
        """Create control panel"""
        panel = QWidget()
        panel.setMaximumWidth(300)
        layout = QVBoxLayout(panel)
        
        # File operations group
        file_group = QGroupBox("File Operations")
        file_layout = QVBoxLayout(file_group)
        
        self.load_file_btn = QPushButton("Load Single File")
        self.load_dir_btn = QPushButton("Load Directory")
        
        file_layout.addWidget(self.load_file_btn)
        file_layout.addWidget(self.load_dir_btn)
        
        # Add drag & drop hint
        drag_hint = QLabel("💡 Tip: Drag & drop .bin files or folders here")
        drag_hint.setStyleSheet("color: #666; font-style: italic; padding: 5px;")
        drag_hint.setWordWrap(True)
        file_layout.addWidget(drag_hint)
        
        layout.addWidget(file_group)
        
        # File list
        list_group = QGroupBox("File List")
        list_layout = QVBoxLayout(list_group)
        
        self.file_list = QListWidget()
        self.file_list.setMaximumHeight(200)
        
        list_layout.addWidget(self.file_list)
        layout.addWidget(list_group)
        
        # Format selection
        format_group = QGroupBox("Format Settings")
        format_layout = QVBoxLayout(format_group)
        
        format_layout.addWidget(QLabel("File Format:"))
        self.format_combo = QComboBox()
        # Get available formats from LoaderManager
        loader_manager = LoaderManager()
        available_formats = loader_manager.get_available_formats()
        self.format_combo.addItems(available_formats)
        format_layout.addWidget(self.format_combo)
        
        layout.addWidget(format_group)
        
        # Display settings
        display_group = QGroupBox("Display Settings")
        display_layout = QVBoxLayout(display_group)
        
        display_layout.addWidget(QLabel("3D Point Size:"))
        self.point_size_spin = QDoubleSpinBox()
        self.point_size_spin.setRange(0.5, 10.0)
        self.point_size_spin.setValue(1.0)
        self.point_size_spin.setSingleStep(0.5)
        display_layout.addWidget(self.point_size_spin)
        
        display_layout.addWidget(QLabel("Color Mode:"))
        self.color_mode_combo = QComboBox()
        self.color_mode_combo.addItems(['Height (Z)', 'Intensity', 'Distance', 'Uniform'])
        display_layout.addWidget(self.color_mode_combo)
        
        display_layout.addWidget(QLabel("2D Subsample Count:"))
        self.subsample_spin = QSpinBox()
        self.subsample_spin.setRange(100, 50000)
        self.subsample_spin.setValue(10000)
        self.subsample_spin.setSingleStep(1000)
        display_layout.addWidget(self.subsample_spin)
        
        self.auto_update_check = QCheckBox("Auto Update Display")
        self.auto_update_check.setChecked(True)
        display_layout.addWidget(self.auto_update_check)
        
        self.update_display_btn = QPushButton("Update Display")
        display_layout.addWidget(self.update_display_btn)
        
        layout.addWidget(display_group)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Info display
        info_group = QGroupBox("Point Cloud Information")
        info_layout = QVBoxLayout(info_group)
        
        self.info_text = QTextEdit()
        self.info_text.setMaximumHeight(150)
        self.info_text.setReadOnly(True)
        info_layout.addWidget(self.info_text)
        
        layout.addWidget(info_group)
        
        layout.addStretch()
        return panel
    
    def create_display_panel(self):
        """Create display panel"""
        splitter = QSplitter(Qt.Horizontal)
        
        # Open3D 3D display
        self.open3d_widget = Open3DWidget()
        splitter.addWidget(self.open3d_widget)
        
        # Matplotlib 2D display
        self.matplotlib_widget = MatplotlibWidget()
        splitter.addWidget(self.matplotlib_widget)
        
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        
        return splitter
    
    def setup_connections(self):
        """Setup signal connections"""
        self.load_file_btn.clicked.connect(self.load_single_file)
        self.load_dir_btn.clicked.connect(self.load_directory)
        self.file_list.currentRowChanged.connect(self.on_file_selected)
        self.update_display_btn.clicked.connect(self.update_display)
        
        # Auto update
        self.point_size_spin.valueChanged.connect(self.on_display_setting_changed)
        self.subsample_spin.valueChanged.connect(self.on_display_setting_changed)
        self.color_mode_combo.currentTextChanged.connect(self.on_display_setting_changed)
    
    def load_single_file(self):
        """Load single file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Point Cloud File", "", "Binary files (*.bin);;All files (*.*)")
        
        if file_path:
            self.load_pointcloud_file(file_path)
    
    def load_directory(self):
        """Load directory"""
        dir_path = QFileDialog.getExistingDirectory(self, "Select Directory with Point Cloud Files")
        
        if dir_path:
            # Search for bin files
            self.bin_files = glob.glob(os.path.join(dir_path, "**", "*.bin"), recursive=True)
            self.bin_files.sort()
            
            # Update file list
            self.file_list.clear()
            for file_path in self.bin_files[:100]:  # Limit display to first 100 files
                rel_path = os.path.relpath(file_path, dir_path)
                self.file_list.addItem(rel_path)
            
            if len(self.bin_files) > 100:
                self.file_list.addItem(f"... and {len(self.bin_files) - 100} more files")
            
            self.statusBar().showMessage(f"Found {len(self.bin_files)} bin files")
    
    def on_file_selected(self, index):
        """File list selection event"""
        if 0 <= index < len(self.bin_files):
            self.load_pointcloud_file(self.bin_files[index])
    
    def load_pointcloud_file(self, file_path):
        """Load point cloud file"""
        # 关闭之前的3D视图相关状态
        self.open3d_widget.close_3d_view()
        
        self.statusBar().showMessage(f"Loading: {os.path.basename(file_path)}")
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        
        # Create loading thread
        format_type = self.format_combo.currentText()
        self.load_thread = LoadPointCloudThread(file_path, format_type)
        self.load_thread.finished.connect(self.on_pointcloud_loaded)
        self.load_thread.error.connect(self.on_load_error)
        self.load_thread.progress.connect(self.progress_bar.setValue)
        self.load_thread.start()
    
    def on_pointcloud_loaded(self, xyz, intensity, format_name):
        """Point cloud loading completed"""
        self.current_xyz = xyz
        self.current_intensity = intensity
        self.current_format = format_name
        
        # Update info display
        info_text = f"Format: {format_name}\n"
        info_text += f"Points: {len(xyz):,}\n"
        info_text += f"X Range: [{xyz[:, 0].min():.3f}, {xyz[:, 0].max():.3f}] m\n"
        info_text += f"Y Range: [{xyz[:, 1].min():.3f}, {xyz[:, 1].max():.3f}] m\n"
        info_text += f"Z Range: [{xyz[:, 2].min():.3f}, {xyz[:, 2].max():.3f}] m\n"
        
        if intensity is not None:
            info_text += f"Intensity Range: [{intensity.min():.3f}, {intensity.max():.3f}]"
        
        self.info_text.setText(info_text)
        
        # Auto update display
        if self.auto_update_check.isChecked():
            self.update_display()
        
        self.progress_bar.setVisible(False)
        self.statusBar().showMessage("Loading completed")
    
    def on_load_error(self, error_msg):
        """Handle loading error"""
        self.info_text.setText(f"Loading Error:\n{error_msg}")
        self.progress_bar.setVisible(False)
        self.statusBar().showMessage("Loading failed")
    
    def update_display(self):
        """Update display"""
        if self.current_xyz is not None:
            point_size = self.point_size_spin.value()
            subsample = self.subsample_spin.value()
            color_mode = self.color_mode_combo.currentText()
            
            # Update Open3D display
            self.open3d_widget.update_pointcloud(self.current_xyz, self.current_intensity, point_size, color_mode)
            
            # Update Matplotlib display
            self.matplotlib_widget.update_pointcloud(self.current_xyz, self.current_intensity, subsample)
            
            self.statusBar().showMessage("Display updated")
    
    def on_display_setting_changed(self):
        """Display settings changed"""
        if self.auto_update_check.isChecked():
            self.update_display()
    
    def dragEnterEvent(self, event):
        """Handle drag enter event"""
        # 检查是否有3D窗口打开
        if self.open3d_widget.is_3d_view_open:
            self.statusBar().showMessage("⚠️ Please close the 3D view window first to load new point clouds")
            event.ignore()
            return
            
        if event.mimeData().hasUrls():
            # Check if any of the dragged files are .bin files or directories
            urls = event.mimeData().urls()
            has_bin_or_dir = False
            
            for url in urls:
                if url.isLocalFile():
                    file_path = url.toLocalFile()
                    if file_path.lower().endswith('.bin') or os.path.isdir(file_path):
                        has_bin_or_dir = True
                        break
            
            if has_bin_or_dir:
                event.acceptProposedAction()
                self.drag_active = True
                self.setStyleSheet("QMainWindow { background-color: #e8f4fd; border: 2px dashed #4a90e2; }")
                self.statusBar().showMessage("Drop files/folders to load point clouds")
                return
        
        event.ignore()
        
    def dragMoveEvent(self, event):
        """Handle drag move event"""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()
            
    def dragLeaveEvent(self, event):
        """Handle drag leave event"""
        self.drag_active = False
        self.setStyleSheet("")  # Reset stylesheet
        self.statusBar().showMessage("Ready - Drag & drop .bin files or directories to load point clouds")
        
    def dropEvent(self, event):
        """Handle drop event"""
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            bin_files = []
            
            for url in urls:
                if url.isLocalFile():
                    file_path = url.toLocalFile()
                    if file_path.lower().endswith('.bin'):
                        bin_files.append(file_path)
                    elif os.path.isdir(file_path):
                        # If a directory is dropped, find all .bin files in it
                        import glob
                        dir_bins = glob.glob(os.path.join(file_path, "**", "*.bin"), recursive=True)
                        bin_files.extend(dir_bins)
            
            if bin_files:
                if len(bin_files) == 1:
                    # Single file - load directly
                    self.load_pointcloud_file(bin_files[0])
                    self.statusBar().showMessage(f"Loaded: {os.path.basename(bin_files[0])}")
                else:
                    # Multiple files - update file list and load first one
                    self.bin_files = sorted(bin_files)
                    self.file_list.clear()
                    
                    for i, file_path in enumerate(self.bin_files[:100]):  # Show first 100
                        filename = os.path.basename(file_path)
                        self.file_list.addItem(f"{filename}")
                    
                    if len(self.bin_files) > 100:
                        self.file_list.addItem(f"... and {len(self.bin_files) - 100} more files")
                    
                    # Load the first file
                    if self.bin_files:
                        self.load_pointcloud_file(self.bin_files[0])
                        self.file_list.setCurrentRow(0)  # Highlight first item
                    
                    self.statusBar().showMessage(f"Loaded {len(bin_files)} .bin files, displaying first file")
                
                event.acceptProposedAction()
            else:
                self.statusBar().showMessage("No .bin files found in dropped items")
                event.ignore()
        else:
            event.ignore()
        
        # Reset drag styling
        self.drag_active = False
        self.setStyleSheet("")

def main():
    # Suppress Qt file system watcher errors
    import os
    os.environ['QT_LOGGING_RULES'] = '*.debug=false;qt.qpa.*=false'
    
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # Modern style
    
    # Set application info
    app.setApplicationName("Point Cloud Viewer")
    app.setApplicationVersion("1.0")
    app.setOrganizationName("Point Cloud Tools")
    
    viewer = PointCloudViewer()
    viewer.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()