"""
ring_core package.
Contains Ring, BackupFile, DiskFile, FileFilter

Example:
from ring_core import Ring
"""


__version__ = '0.1.0.1'

from .ring import Ring, BackupFile
from .disk_file import DiskFile
from .file_filter import FileFilter
