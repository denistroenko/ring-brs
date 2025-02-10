import functools
import os
import datetime

from .disk_file import DiskFile

# ОБРАБОТАТЬ СИТУАЦИИ ФИЛЬТРАЦИИ

    # if date_now != date_modify:
        # print(' НЕСВЕЖИЙ!')
        # continue


# ОБРАБОТАТЬ ЭТИ ИСКЛЮЧЕНИЯ ПРИ ВЫЗОВЕ ФИЛЬТРА

    # except FileNotFoundError:
        # self.__out(color='yellow',
                        # msg='Файл больше не существует!',
                        # )
    # except Exception:
        # self.__out(color='yellow',
                        # msg='Ошибка...',
                        # )





class FileFilter:
    """
    Фильтр файлов файловой системы.

    При создании экземпляра нужно передать список файлов (list[str]), например:
    file_filter = FileFilter(files_list)

    Далее добавить правило и значение (для правила) фильтрации, например:
    file_filter.add_rule(file_filter.rules.max_size, 4096)

    И получить отфильтрованный список имен файлов, например:
    files_list = file_filter.get_filenames()
    """
    def  __init__(self, filenames: list[str]) -> None:
        filtered_filenames = list(
                filter(
                        lambda filename: os.path.isfile(filename),
                        filenames
                )
        )

        self.__files: list[object] = [
                DiskFile(filename) for filename in filtered_filenames
        ]

    def __get_filenames(self, files: list[object]) -> list[str]:
        """ Возвращает список путей файлов (path) из __files """
        return [f.path for f in files]

    @property
    def rules(self) -> object:
        """
        Возвращает экземпляр Rules.

        Каждый метод экземпляра принимает 2 аргумента:
        1-й file_object - объект файла (экземпляр DiskFile),
        2-й - значение для определения, удовлетворяет ли ему некоторое свойство
        экземпляра DiskFile.
        """
        class Rules:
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
                return bool([basename for basename in basenames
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
                    [
                        f_ext for f_ext in filename_extensions
                        if os.path.splitext(file_object.basename)[1] == f_ext
                    ]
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


        return Rules()

    def add_rule(self, rules_method, value):
        """
        Фильтрует список __files с помощью переданных
        метода экземпляра класса self.rules.<locals>.Rules (rules_method)
        и значению (value).

        Пример вызова метода:
        file_filter = FileFilter(files_list)
        file_filter.add_rule(file_filter.rules.max_size, 1024)

        Ожидаются сл типы value в соответствии с методами:
            .max_size - int
            .min_size - int
            .max_tiledelta - datetime.datetime.timedelta
            .min_timedelta - datetime.datetime.timedelta
            .contains_commonpaths - list[str]
            .exclude_commonpaths - list[str]
            .contains_basenames - list[str]
            .exclude_basenames - list[str]
        """
        self.__files = list(
            filter(
                lambda file_object: rules_method(file_object, value),
                self.__files
            )
        )

    def get_filenames(self) -> list[str]:
        """ Возвращает список путей файлов (path) из __files """
        return self.__get_filenames(self.__files)

    def get_files(self) -> list[object]:
        """ Возвращает список файлов (экземпляров DiskFile) из __files """
        return self.__files
