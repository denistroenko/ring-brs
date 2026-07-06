import os
import datetime
from pwd import getpwuid


class DiskFile:
    """Abstract file in filesystem.
    parameters: path - path to file (dirname+basename), path_to_abspath -
    convert relavive path to absolute path in <obj>.path property.
    """
    def __init__(self,
                 path: str,  # Path to file (dirname+basename),
                             # it can be relative or absolute.
                 path_to_abspath: bool = False,
                             # convert relative to absolute.
                 ):
        if not os.path.isfile(path):
            raise FileNotFoundError('"%s" - not a file' % path)

        # path of file
        self.__path = os.path.abspath(path) if path_to_abspath else path

        self.__load_properties()

    def __load_properties(self):
        """
        Load object properties
        """
        # stat from os.stat
        self.__stat = os.stat(self.__path)

        # curent date point for timedelta
        self.__from_date = datetime.datetime.now()

    def update(self):
        """Update files properties (reread from disk)"""
        self.__load_properties()

    @property
    def modification_date(self) -> datetime.datetime:
        """Returns modification date of file on datetime.datetime object."""
        # modification date on timestamp
        st_mtime = self.__stat.st_mtime

        # Returns modification date on Datetime
        return datetime.datetime.fromtimestamp(st_mtime)

    @property
    def abspath(self) -> str:
        """Always returns abspath of file."""
        return os.path.abspath(self.__path)

    @property
    def path(self) -> str:
        """
        Returns abspath (path_to_abspath = True) or path as is
        (path_to_abspath = False) for file.
        """
        return self.__path

    @property
    def basename(self) -> str:
        """Returns basename of file (w/o dirname)"""
        return os.path.basename(self.__path)

    @property
    def dirname(self) -> str:
        """
        Returns the name of the directory containing the file.
        It can also be an empty string if the file is in the current folder
        """
        return os.path.dirname(self.__path)

    @property
    def size(self) -> int:
        """Returns size of file on bytes."""
        return self.__stat.st_size

    @property
    def permissions(self) -> str:
        """Returns permissions of file. For example: '755'."""
        return oct(self.__stat.st_mode)[-3:]

    @property
    def mode(self) -> int:
        """Returns file mode as int."""
        return self.__stat.st_mode

    @property
    def owner(self) -> str:
        """Returns owner (login) of file. Returns empty str if error."""
        try:
            return getpwuid(self.__stat.st_uid).pw_name
        except KeyError:
            return ''

    @property
    def uid(self) -> int:
        """Returns owner uid of file."""
        return self.__stat.st_uid

    @property
    def gid(self) -> int:
        """Returns owner gid if file."""
        return self.__stat.st_gid

    def get_timedelta(self,
                      from_date: datetime.datetime = None,
                      ) -> datetime.timedelta:
        """
        Returns datetime.timedelta of from_date minus modification date of
        file. Use self.__from_date if from_date == None.

        """
        from_date = from_date if from_date else self.__from_date

        # check class
        if not isinstance(from_date, datetime.datetime):
            raise TypeError('datetime.datetime only.')

        # convert stat datastamp to datetime.datetime
        modification_date = datetime.datetime.fromtimestamp(
                self.__stat.st_mtime)

        return from_date - modification_date
