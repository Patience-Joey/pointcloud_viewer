"""
Open3D visualization thread for Point Cloud Viewer
Provides non-blocking 3D visualization in a separate thread
"""

import numpy as np
import open3d as o3d
from PyQt5.QtCore import QThread, pyqtSignal


class Open3DVisualizationThread(QThread):
    """Non-blocking Open3D visualization thread"""

    # Signals for communication with main thread
    visualization_started = pyqtSignal()
    visualization_finished = pyqtSignal()
    error_occurred = pyqtSignal(str)

    def __init__(self, pcd, coordinate_frame=None, show_axes=False, point_size=2.0):
        super().__init__()
        self.pcd = pcd
        self.coordinate_frame = coordinate_frame
        self.show_axes = show_axes
        self.point_size = point_size
        self.vis = None
        self._should_stop = False

    def stop_visualization(self):
        """Request the visualization to stop"""
        self._should_stop = True
        if self.vis is not None:
            try:
                # Close the visualizer window
                self.vis.close()
            except:
                pass

    def run(self):
        """Run the Open3D visualization in a separate thread"""
        try:
            self.visualization_started.emit()

            if self.pcd is None:
                raise ValueError("No point cloud data provided")

            # Create visualizer
            self.vis = o3d.visualization.Visualizer()

            # Create window
            success = self.vis.create_window(
                window_name="Interactive Point Cloud Viewer - Independent Window",
                width=1200,
                height=900,
                left=50,
                top=50
            )

            if not success:
                raise Exception("Failed to create Open3D window")

            # Add geometries
            self.vis.add_geometry(self.pcd)

            if self.show_axes and self.coordinate_frame is not None:
                self.vis.add_geometry(self.coordinate_frame)

            # Configure render options
            render_option = self.vis.get_render_option()
            render_option.point_size = self.point_size
            render_option.point_color_option = o3d.visualization.PointColorOption.Default
            render_option.background_color = np.array([0.05, 0.05, 0.05])  # Dark background
            render_option.light_on = True
            render_option.show_coordinate_frame = self.show_axes

            # Set up camera
            try:
                ctr = self.vis.get_view_control()
                bbox = self.pcd.get_axis_aligned_bounding_box()
                center = bbox.get_center()

                # Set initial camera position - view from high diagonal angle
                ctr.set_front([0.2, 0.4, 0.9])
                ctr.set_lookat(center)
                ctr.set_up([0, 0, 1])  # Z-up
                ctr.set_zoom(0.5)
            except Exception as e:
                print(f"Warning: Camera positioning failed: {e}")

            # Run the visualization with polling for stop signal
            while not self._should_stop:
                # Update visualizer (non-blocking)
                if not self.vis.poll_events():
                    break  # Window was closed by user

                self.vis.update_renderer()

                # Small delay to prevent excessive CPU usage
                self.msleep(16)  # ~60 FPS

        except Exception as e:
            self.error_occurred.emit(str(e))
        finally:
            # Cleanup
            try:
                if self.vis is not None:
                    self.vis.destroy_window()
                    self.vis = None
            except Exception as e:
                print(f"Warning: Error during Open3D cleanup: {e}")

            self.visualization_finished.emit()