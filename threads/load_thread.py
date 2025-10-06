"""
Asynchronous point cloud loading thread for Point Cloud Viewer
"""

from PyQt5.QtCore import QThread, pyqtSignal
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