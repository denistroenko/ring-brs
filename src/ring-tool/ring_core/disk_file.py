import os
import datetime
from pwd import getpwuid


class DiskFile:
    """Abstract file in filesystem."""
    def __init__(self,
                 path: str,
                 path_to_abspath: bool = False,  # convert path to abspath
                 ):
        if not os.path.isfile(path):
            raise FileNotFoundError('"%s" - not a file.' % path)

        # path of file
        self.__path = os.path.abspath(path) if path_to_abspath else path

        self.__load_properties()

    def __load_properties(self):
        # stat from os.stat
        self.__stat = os.stat(self.__path)

        # date point for timedelta
        self.__from_date = datetime.datetime.now()

    def update(self):
        self.__set_properties()

    @property
    def modification_date(self) -> datetime.datetime:
        """Return modification date of file on datetime.datetime object."""
        # modification date on timestamp
        st_mtime = self.__stat.st_mtime

        # return modification date on Datetime
        return datetime.datetime.fromtimestamp(st_mtime)

    @property
    def abspath(self) -> str:
        """Always return abspath of file."""
        return os.path.abspath(self.__path)

    @property
    def path(self) -> str:
        """
        Return abspath (path_to_abspath = True) or path as is
        (path_to_abspath = False) for file.
        """
        return self.__path

    @property
    def basename(self) -> str:
        return os.path.basename(self.__path)

    @property
    def dirname(self) -> str:
        return os.path.dirname(self.__path)

    @property
    def size(self) -> int:
        """Return size of file on bytes."""
        return self.__stat.st_size

    @property
    def permissions(self) -> str:
        """Return permissions of file. For example: '755'."""
        return oct(self.__stat.st_mode)[-3:]

    @property
    def mode(self) -> int:
        """Return file mode as int."""
        return self.__stat.st_mode

    @property
    def owner(self) -> str:
        """Return owner (login) of file."""
        try:
            return getpwuid(self.__stat.st_uid).pw_name
        except KeyError:
            return ''

    @property
    def uid(self) -> int:
        """Return owner uid of file."""
        return self.__stat.st_uid

    @property
    def gid(self) -> int:
        """Return owner gid if file."""
        return self.__stat.st_gid

    def get_timedelta(self,
                      from_date: datetime.datetime = None,
                      ) -> datetime.timedelta:
        """
        Return datetime.timedelta of from_date minus modification date of file.
        """
        from_date = from_date if from_date else self.__from_date

        # Проверка соответствия класса
        if not isinstance(from_date, datetime.datetime):
            raise TypeError('datetime.datetime only.')

        # Преобразование из stat-таймштампа
        modification_date = datetime.datetime.fromtimestamp(
                self.__stat.st_mtime)

        return from_date - modification_date
