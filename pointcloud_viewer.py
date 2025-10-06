#!/usr/bin/env python3
"""
Point Cloud Viewer with Qt GUI and Open3D
Interactive 3D point cloud visualization tool for various binary formats
"""

import sys
import os
import glob
import gc
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                            QPushButton, QListWidget, QLabel, QSlider, QComboBox,
                            QWidget, QFileDialog, QTextEdit, QSplitter, QGroupBox,
                            QProgressBar, QCheckBox, QSpinBox, QDoubleSpinBox, QMessageBox)
from PyQt5.QtCore import Qt, QTimer

from loaders import LoaderManager
from widgets import Open3DWidget, MatplotlibWidget
from threads import LoadPointCloudThread



class PointCloudViewer(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.current_xyz = None
        self.current_intensity = None
        self.current_format = None
        self.bin_files = []
        self.load_thread = None  # Track loading thread
        
        # File navigation variables
        self.current_frame_index = 0
        
        # Enable drag and drop
        self.setAcceptDrops(True)
        self.drag_active = False
        
        # Auto 3D view control
        self.auto_open_3d_view = False  # Controls whether to auto-open 3D view after loading
        
        self.setup_ui()
        self.setup_connections()
        
    def setup_ui(self):
        self.setWindowTitle("Point Cloud Viewer - Qt + Open3D")
        self.setGeometry(100, 100, 1400, 900)
        
        # Create menu bar
        self.create_menu_bar()
        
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
        
        # File navigation controls
        navigation_group = QGroupBox("File Navigation")
        navigation_layout = QVBoxLayout(navigation_group)
        
        # Navigation buttons
        navigation_buttons = QHBoxLayout()
        self.prev_btn = QPushButton("⏮ Previous")
        self.next_btn = QPushButton("⏭ Next")
        
        self.prev_btn.setMaximumWidth(80)
        self.next_btn.setMaximumWidth(80)
        
        navigation_buttons.addWidget(self.prev_btn)
        navigation_buttons.addWidget(self.next_btn)
        navigation_layout.addLayout(navigation_buttons)
        
        # Current file info
        self.frame_info_label = QLabel("File: 0 / 0")
        self.frame_info_label.setStyleSheet("color: #666; font-size: 11px;")
        navigation_layout.addWidget(self.frame_info_label)
        
        layout.addWidget(navigation_group)
        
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
    
    def create_menu_bar(self):
        """Create application menu bar"""
        menubar = self.menuBar()
        
        # File Menu
        file_menu = menubar.addMenu('&File')
        
        # Load actions
        load_file_action = file_menu.addAction('&Open File...')
        load_file_action.setShortcut('Ctrl+O')
        load_file_action.triggered.connect(self.load_single_file)
        
        load_dir_action = file_menu.addAction('Open &Directory...')
        load_dir_action.setShortcut('Ctrl+D')
        load_dir_action.triggered.connect(self.load_directory)
        
        file_menu.addSeparator()
        
        # Exit action
        exit_action = file_menu.addAction('E&xit')
        exit_action.setShortcut('Ctrl+Q')
        exit_action.triggered.connect(self.close)
        
        # Tools Menu
        tools_menu = menubar.addMenu('&Tools')
        # View Menu
        view_menu = menubar.addMenu('&View')
        
        # Display update action
        update_display_action = view_menu.addAction('&Update Display')
        update_display_action.setShortcut('F5')
        update_display_action.triggered.connect(self.update_display)
        
        # Help Menu
        help_menu = menubar.addMenu('&Help')
        
        about_action = help_menu.addAction('&About')
        about_action.triggered.connect(self.show_about)
    
    def setup_connections(self):
        """Setup signal connections"""
        self.load_file_btn.clicked.connect(self.load_single_file)
        self.load_dir_btn.clicked.connect(self.load_directory)
        self.file_list.currentRowChanged.connect(self.on_file_selected)
        self.update_display_btn.clicked.connect(self.update_display)
        
        # File navigation connections
        self.prev_btn.clicked.connect(self.previous_file)
        self.next_btn.clicked.connect(self.next_file)
        
        # Conversion connections
        
        # Auto update
        self.point_size_spin.valueChanged.connect(self.on_display_setting_changed)
        self.subsample_spin.valueChanged.connect(self.on_display_setting_changed)
        self.color_mode_combo.currentTextChanged.connect(self.on_display_setting_changed)
    
    def load_single_file(self):
        """Load single file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Point Cloud File", "", "Binary files (*.bin);;All files (*.*)")
        
        if file_path:
            # Set up single file as a sequence of one
            self.bin_files = [file_path]
            self.current_files = self.bin_files
            self.current_frame_index = 0
            self.current_index = 0
            self.auto_open_3d_view = True  # Auto-open 3D view for single file
            
            # Update file list to show the loaded file
            self.file_list.clear()
            filename = os.path.basename(file_path)
            self.file_list.addItem(filename)
            
            # Temporarily disconnect to avoid triggering on_file_selected
            self.file_list.currentRowChanged.disconnect()
            self.file_list.setCurrentRow(0)
            self.file_list.currentRowChanged.connect(self.on_file_selected)
            
            # Update frame info
            self.update_frame_info()
            
            # Load the file asynchronously
            QTimer.singleShot(100, lambda: self.load_pointcloud_file(file_path))
    
    def load_directory(self):
        """Load directory"""
        dir_path = QFileDialog.getExistingDirectory(self, "Select Directory with Point Cloud Files")
        
        if dir_path:
            # Search for bin files
            self.bin_files = glob.glob(os.path.join(dir_path, "**", "*.bin"), recursive=True)
            self.bin_files.sort()
            self.current_files = self.bin_files  # For conversion compatibility
            self.auto_open_3d_view = False  # Don't auto-open 3D view for directory (multiple files)
            
            # Update file list
            self.file_list.clear()
            for file_path in self.bin_files[:100]:  # Limit display to first 100 files
                rel_path = os.path.relpath(file_path, dir_path)
                self.file_list.addItem(rel_path)
            
            if len(self.bin_files) > 100:
                self.file_list.addItem(f"... and {len(self.bin_files) - 100} more files")
            
            # Reset frame index and update frame info
            self.current_frame_index = 0
            self.current_index = 0  # For conversion compatibility
            self.update_frame_info()
            
            # Highlight first item and load first file asynchronously
            if len(self.bin_files) > 0:
                # Temporarily disconnect to avoid triggering on_file_selected
                self.file_list.currentRowChanged.disconnect()
                self.file_list.setCurrentRow(0)
                self.file_list.currentRowChanged.connect(self.on_file_selected)
                
                QTimer.singleShot(100, lambda: self.load_pointcloud_file(self.bin_files[0]))
            
            self.statusBar().showMessage(f"Loaded {len(self.bin_files)} bin files - ready for navigation")
    
    def on_file_selected(self, index):
        """File list selection event"""
        print(f"DEBUG: on_file_selected called with index={index}, bin_files count={len(self.bin_files)}")
        if 0 <= index < len(self.bin_files):
            # Update current frame index and load the file
            self.current_frame_index = index
            self.current_index = index  # For conversion compatibility
            self.update_frame_info()
            
            # Don't auto-open 3D view when manually selecting from list
            # (user is likely browsing through multiple files)
            self.auto_open_3d_view = False
            print(f"DEBUG: on_file_selected - set auto_open_3d_view = False")
            self.load_pointcloud_file(self.bin_files[index])
    
    def load_pointcloud_file(self, file_path):
        """Load point cloud file"""
        # 关闭之前的3D视图相关状态
        self.open3d_widget.close_3d_view()
        
        self.statusBar().showMessage(f"Loading: {os.path.basename(file_path)}")
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        
        # Clean up previous thread if exists
        if self.load_thread is not None and self.load_thread.isRunning():
            self.load_thread.quit()
            self.load_thread.wait()
        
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
            
            print(f"DEBUG: update_display - auto_open_3d_view = {self.auto_open_3d_view}")
            # Update Open3D display (with auto-open control)
            self.open3d_widget.update_pointcloud(self.current_xyz, self.current_intensity, point_size, color_mode, auto_open=self.auto_open_3d_view)
            
            # Update Matplotlib display
            self.matplotlib_widget.update_pointcloud(self.current_xyz, self.current_intensity, subsample)
            
            self.statusBar().showMessage("Display updated")
    
    def on_display_setting_changed(self):
        """Display settings changed"""
        if self.auto_update_check.isChecked():
            self.update_display()
    
    def dragEnterEvent(self, event):
        """Handle drag enter event"""
        # Note: With threaded 3D view, we can now load new point clouds even when 3D view is open
        # The old 3D view will be automatically closed when loading new data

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
                self.statusBar().showMessage("Drop files/folders to load point clouds (3D views will be updated)")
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
            
            print(f"DEBUG: dropEvent received {len(urls)} URLs")
            
            for i, url in enumerate(urls):
                print(f"DEBUG: Processing URL[{i}]: {url.toString()}")
                if url.isLocalFile():
                    file_path = url.toLocalFile()
                    print(f"DEBUG: Local file path: {file_path}")
                    if file_path.lower().endswith('.bin'):
                        bin_files.append(file_path)
                        print(f"DEBUG: Added .bin file: {os.path.basename(file_path)}")
                    elif os.path.isdir(file_path):
                        print(f"DEBUG: Directory detected, searching for .bin files...")
                        # If a directory is dropped, find all .bin files in it
                        import glob
                        dir_bins = glob.glob(os.path.join(file_path, "**", "*.bin"), recursive=True)
                        bin_files.extend(dir_bins)
                        print(f"DEBUG: Found {len(dir_bins)} .bin files in directory")
                    else:
                        print(f"DEBUG: Skipped (not .bin file or directory): {file_path}")
                else:
                    print(f"DEBUG: Skipped (not local file): {url.toString()}")
            
            print(f"DEBUG: Total bin_files collected: {len(bin_files)}")
            
            if bin_files:
                # Always sort files and set up the lists
                self.bin_files = sorted(bin_files)
                self.current_files = self.bin_files  # For conversion compatibility
                
                # Set auto 3D view based on file count
                self.auto_open_3d_view = (len(self.bin_files) == 1)
                print(f"DEBUG: dropEvent - {len(self.bin_files)} files, auto_open_3d_view = {self.auto_open_3d_view}")
                
                # Clear and update file list - always show ALL files up to 100
                self.file_list.clear()
                print(f"DEBUG: file_list cleared")
                
                for i, file_path in enumerate(self.bin_files[:100]):  # Show first 100
                    filename = os.path.basename(file_path)
                    self.file_list.addItem(filename)
                    print(f"DEBUG: Added to file_list[{i}]: {filename}")
                
                if len(self.bin_files) > 100:
                    self.file_list.addItem(f"... and {len(self.bin_files) - 100} more files")
                    print(f"DEBUG: Added summary item")
                
                print(f"DEBUG: file_list.count() = {self.file_list.count()}")
                
                # Reset frame index and update frame info
                self.current_frame_index = 0
                self.current_index = 0  # For conversion compatibility
                self.update_frame_info()
                
                # Temporarily disconnect file list signal to avoid triggering on_file_selected
                self.file_list.currentRowChanged.disconnect()
                
                # Highlight first item in the list
                self.file_list.setCurrentRow(0)
                
                # Reconnect the signal
                self.file_list.currentRowChanged.connect(self.on_file_selected)
                
                # Load the first file asynchronously (after UI is updated)
                QTimer.singleShot(100, lambda: self.load_pointcloud_file(self.bin_files[0]))
                
                # Status message based on file count
                if len(self.bin_files) == 1:
                    self.statusBar().showMessage(f"Loaded: {os.path.basename(self.bin_files[0])}")
                else:
                    self.statusBar().showMessage(f"Loaded {len(self.bin_files)} .bin files - ready for navigation")
                
                event.acceptProposedAction()
            else:
                self.statusBar().showMessage("No .bin files found in dropped items")
                event.ignore()
        else:
            event.ignore()
        
        # Reset drag styling
        self.drag_active = False
        self.setStyleSheet("")
    
    # ========== File Navigation Methods ==========
    
    def update_frame_info(self):
        """Update file information display"""
        total_files = len(self.bin_files)
        current_file = self.current_frame_index + 1 if total_files > 0 else 0
        self.frame_info_label.setText(f"File: {current_file} / {total_files}")
    
    def previous_file(self):
        """Go to previous file"""
        if not self.bin_files:
            return
        
        self.current_frame_index -= 1
        if self.current_frame_index < 0:
            self.current_frame_index = 0
            return
        
        self.load_frame(self.current_frame_index)
    
    def next_file(self):
        """Go to next file"""
        if not self.bin_files:
            return
        
        self.current_frame_index += 1
        if self.current_frame_index >= len(self.bin_files):
            self.current_frame_index = len(self.bin_files) - 1
            return
        
        self.load_frame(self.current_frame_index)
    
    def load_frame(self, frame_index):
        """Load specific file by index"""
        if 0 <= frame_index < len(self.bin_files):
            self.current_frame_index = frame_index
            self.current_index = frame_index  # For conversion compatibility
            file_path = self.bin_files[frame_index]
            
            # Update UI
            self.update_frame_info()
            
            # Temporarily disconnect to avoid triggering on_file_selected
            self.file_list.currentRowChanged.disconnect()
            self.file_list.setCurrentRow(frame_index)
            self.file_list.currentRowChanged.connect(self.on_file_selected)
            
            # Don't auto-open 3D view during file navigation
            self.auto_open_3d_view = False
            
            # Load the point cloud
            self.load_pointcloud_file(file_path)
            
            # Update status
            filename = os.path.basename(file_path)
            self.statusBar().showMessage(f"File {frame_index + 1}: {filename}")
    
    def keyPressEvent(self, event):
        """Handle keyboard shortcuts for file navigation"""
        key = event.key()
        
        if key == Qt.Key_Left:  # Left arrow: Previous file
            self.previous_file()
        elif key == Qt.Key_Right:  # Right arrow: Next file
            self.next_file()
        elif key == Qt.Key_Home:  # Home: Go to first file
            if self.bin_files:
                self.load_frame(0)
        elif key == Qt.Key_End:  # End: Go to last file
            if self.bin_files:
                self.load_frame(len(self.bin_files) - 1)
        else:
            super().keyPressEvent(event)
    
    def show_about(self):
        """Show about dialog"""
        about_text = """
<h3>Point Cloud Viewer</h3>
<p><b>Version:</b> 1.0</p>
<p><b>Description:</b> Interactive 3D point cloud visualization tool</p>

<p><b>Features:</b></p>
<ul>
<li>Multi-format point cloud loading (KITTI, NCLT, Oxford, Boreas, etc.)</li>
<li>3D visualization with Open3D</li>
<li>2D scatter plots with Matplotlib</li>
<li>File navigation controls</li>
<li>Drag & drop file loading</li>
<li>Format validation and analysis</li>
</ul>

<p><b>Shortcuts:</b></p>
<ul>
<li>Ctrl+O: Open File</li>
<li>Ctrl+D: Open Directory</li>
<li>F5: Update Display</li>
<li>Space: Play/Pause Sequence</li>
<li>Esc: Stop Sequence</li>
</ul>

<p><b>Supported Formats:</b> KITTI, NCLT, Oxford RobotCar, Boreas, and various binary formats</p>
        """

        QMessageBox.about(self, "About Point Cloud Viewer", about_text)

    def closeEvent(self, event):
        """Handle application closing with comprehensive cleanup"""
        try:
            print("Closing application, cleaning up resources...")
            
            # Stop playback first
            if hasattr(self, 'is_playing') and self.is_playing:
                self.playback_timer.stop()
                self.is_playing = False
            
            # Clean up all timers
            if hasattr(self, 'playback_timer') and self.playback_timer is not None:
                self.playback_timer.stop()
                self.playback_timer.deleteLater()
                self.playback_timer = None
            
            # Clean up loading thread with timeout
            if hasattr(self, 'load_thread') and self.load_thread is not None:
                if self.load_thread.isRunning():
                    self.load_thread.quit()
                    if not self.load_thread.wait(3000):  # Wait up to 3 seconds
                        print("Warning: Loading thread did not stop gracefully")
                        self.load_thread.terminate()
                        self.load_thread.wait(1000)
                self.load_thread.deleteLater()
                self.load_thread = None
            
            # Comprehensive Open3D cleanup
            if hasattr(self, 'open3d_widget') and self.open3d_widget is not None:
                try:
                    print("Cleaning up Open3D widget and threads...")

                    # First close any open 3D views
                    self.open3d_widget.close_3d_view()

                    # Then cleanup all resources including threads
                    self.open3d_widget.cleanup_resources()

                except Exception as e:
                    print(f"Error cleaning up Open3D widget: {e}")
            
            # Force garbage collection to help with memory cleanup
            gc.collect()
            
        except Exception as e:
            print(f"Error during application cleanup: {e}")
        finally:
            # Always accept the event to ensure the application closes
            event.accept()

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