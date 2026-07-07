import os
import functools
import datetime

from .disk_file import DiskFile


class FileFilter:
    """
    Фильтр файлов файловой системы по определенным правилам.

    Использование:
    ff = FileFilter()
    ff.add_rules(**kwargs)
    ff.get_filtered(filenames)

    get_objects: Если true - возвратит список экземпляров Diskfile,
    если False - список строк с именами файлов (os.path.abspath).

    """
    def __init__(self):
        self.__rules: [tuple] = [] # список кортежей [(rule_method, value),]
                                   # rule_method - метод экземпляра Rules
        self.__files: [object] = []

    def get_filtered(self, filenames: list[str], get_objects: bool=False
            ) -> list[str] | list[object]:
        """
        Возвращает список имен файлов (абсолютных путей), отфильтрованный по
        установленным правилам.
        """
        # оставить только проверенные имена файлов (являются файлами)
        checked_filenames = list(filter(
            lambda filename: os.path.isfile(filename), filenames
        ))

        self.__files: list[object] = [
                DiskFile(filename) for filename in checked_filenames
        ]

        for rule_method, value in self.__rules:
            self.__files = list(filter(
                lambda file_object:
                    rule_method(file_object, value), self.__files
            ))

        if get_objects:
            return self.__files

        return [f.path for f in self.__files]

    class __Rules:
        def __check_type(func):
            """ Декоратор для проверки типа первого передаваемого
            аргумента. Он должен быть DiskFile. """
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                if not isinstance(args[1], DiskFile):
                    raise TypeError('ожидался DiskFile')
                return func(*args, **kwargs)
            return wrapper

        def _is_path_prefix(self, path: str, prefix: str) -> bool:
            commonpath = os.path.commonpath((path, prefix))
            return commonpath and commonpath == prefix

        @__check_type
        def max_modification_date(self, file_object,
                modification_date: datetime.datetime) -> bool:
            """ Вернет булево условия: modification_date объекта
            не более, чем modification_date. """
            return file_object.modification_date <= modification_date

        @__check_type
        def min_modification_date(self, file_object,
                modification_date: datetime.datetime) -> bool:
            """ Вернет булево условия: modification_date объекта
            не менее, чем modification_date. """
            return file_object.modification_date >= modification_date

        @__check_type
        def max_timedelta (self, file_object, timedelta: datetime.timedelta
                ) -> bool:
            """ Вернет булево условия: timedelta объекта файла не более,
            чем timedelta. """
            return file_object.get_timedelta() <= timedelta

        @__check_type
        def min_timedelta (self, file_object, timedelta: datetime.timedelta
                ) -> bool:

            """ Вернет булево условия: timedelta объекта файла не менее,
                чем timedelta. """
            return file_object.get_timedelta() >= timedelta

        @__check_type
        def max_size(self, file_object, size: int) -> bool:
            """ Вернет булево условия: размер файла в байтах
                не более, чем значение size"""
            return file_object.size <= size

        @__check_type
        def min_size(self, file_object, size: int) -> bool:
            """ Вернет булево условия: размер файла в байтах
                не менее, чем значение size """
            return file_object.size >= size

        @__check_type
        def contains_commonpaths(self, file_object,
                dirs: list[str]) -> bool:
            """
            Вернет булево условия: путь файла (свойство .path объекта
            файла) начинается хотя бы с одного из путей в списке dirs.
            """
            return bool(
                [dir_name for dir_name in dirs
                if self._is_path_prefix(file_object.path, dir_name)]
            )

        @__check_type
        def exclude_commonpaths(self, file_object,
                dirs: list[str]) -> bool:
            """
            Вернет булево условия: путь файла (свойство .path объекта
            файла) не начинается ни с одного из путей в списке dirs.
            """
            return not self.contains_commonpaths(file_object, dirs)

        @__check_type
        def contains_basenames(self, file_object,
                basenames: list[str]) -> bool:
            """
            Вернет булево условия: имя и расширение файла (свойство
            .basename объекта файла) совпадает хотя бы с одним из тех,
            что указаны в списке basenames.
            """
            return bool(
                [basename for basename in basenames
                if file_object.basename == basename]
            )

        @__check_type
        def exclude_basenames(self, file_object,
                basenames: list[str]) -> bool:
            """
            Вернет булево условия: имя и расширение файла (свойство
            .basename объекта файла) не совпадает ни с одним из тех,
            что указаны в списке basenames.
            """
            return not self.contains_basenames(file_object, basenames)

        @__check_type
        def contains_filename_extensions(self, file_object,
                filename_extensions: list[str]) -> bool:
            """
            Вернет булево условия: расширение файла совпадает хотя бы с
            одним из тех, что указаны в списке filename_extensions.
            """
            return bool(
                [f_ext for f_ext in filename_extensions
                if os.path.splitext(file_object.basename)[1] == f_ext]
            )

        @__check_type
        def exclude_filename_extensions(self, file_object,
                filename_extensions: list[str]) -> bool:
            """
            Вернет булево условия: расширение файла не совпадает ни с
            одним из тех, что указаны в списке filename_extensions.
            """
            return not self.contains_filename_extensions(file_object,
                filename_extensions)

    def add_rules(self,
                  contains_filename_extensions: [str]=None,
                  contains_basenames: [str]=None,
                  contains_commonpaths: [str]=None,
                  exclude_filename_extensions: [str]=None,
                  exclude_basenames: [str]=None,
                  exclude_commonpaths: [str]=None,
                  max_modification_date: datetime.datetime=None,
                  min_modification_date: datetime.datetime=None,
                  max_timedelta: datetime.timedelta=None,
                  min_timedelta: datetime.timedelta=None,
                  max_size: int=None,
                  min_size: int=None,
                 ) -> None:
        """Добавляет список правил для фильтрации файлов."""

        rules = self.__Rules()

        if contains_filename_extensions:
            self.__rules.append(
                (rules.contains_filename_extensions,
                 contains_filename_extensions)
            )

        if contains_basenames:
            self.__rules.append(
                (rules.contains_basenames, contains_basenames)
            )

        if contains_commonpaths:
            self.__rules.append(
                (rules.contains_commonpaths, contains_commonpaths)
            )

        if exclude_filename_extensions:
            self.__rules.append(
                (rules.contains_filename_extensions,
                 contains_filename_extensions)
            )

        if exclude_basenames:
            self.__rules.append(
                (rules.exclude_basenames, exclude_basenames)
            )

        if exclude_commonpaths:
            self.__rules.append(
                (rules.exclude_commonpaths, exclude_commonpaths)
            )

        if max_modification_date:
            self.__rules.append(
                (rules.max_modification_date, max_modification_date)
            )

        if min_modification_date:
            self.__rules.append(
                (rules.min_modification_date, min_modification_date)
            )

        if max_timedelta:
            self.__rules.append(
                (rules.max_timedelta, max_timedelta)
            )

        if min_timedelta:
            self.__rules.append(
                (rules.min_timedelta, min_timedelta)
            )

        if max_size:
            self.__rules.append((rules.max_size, max_size))

        if min_size:
            self.__rules.append((rules.min_size, min_size))
