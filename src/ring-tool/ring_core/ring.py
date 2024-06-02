"""
Модуль содержит классы для реализации основной абстрактной идеи
ядра ring.
"""


import datetime
import time
import os
import zipfile
import logging
import functools
from copy import deepcopy
from dataclasses import dataclass

from .human_format import format_bytes
from . import messages
from .disk_file import DiskFile


class BackupFile(DiskFile):
    """
    BackupFile - class for each buckup file in the ring directory.
    """
    def __init__(self, path: str) -> None:
        DiskFile.__init__(self, path=path)

        self.__namelist = []            # список файлов в архиве
        self.__calculated = False       # признак вычесленных данных

        self.__files_size = 0           # размер всех файлов без компрессии
        self.__files_compress_size = 0  # размер всех файлов с компрессией
        self.__ratio = 1                # коэффициент сжатия

    # decorator
    def __calculate(func) -> None:
        """
        Декоратор предварительно проверяет загружена ли информация о zip-файле.
        Если нет - загружает, и только затем вызывает сл. функцию.
        """
        @functools.wraps(func)
        def wrapper(self, *args, **kwargs):
            if not self.__calculated:
                self.__load_properties()
            return func(self, *args, **kwargs)
        return wrapper

    def __load_properties(self) -> None:
        """ load and calculate properties from zipfile """
        self.__calculated = True

        if not zipfile.is_zipfile(self.path):
            return

        with zipfile.ZipFile(self.abspath, 'r') as zip_file:
            # Name List of files inside archive
            name_list = zip_file.namelist()

            # список фйлов в архиве
            self.__namelist = list(
                # исключить строки, оканчивающиеся на символ /
                filter(lambda e: len(e) > 0 and e[-1] != '/', name_list))

        # init
        files_size = 0
        files_compress_size = 0

        for element in self.__namelist:
            # get zip-info about curent file (line)
            info = zip_file.getinfo(element)

            # + total files size counter
            files_size += info.file_size

            # + total files compress counter
            files_compress_size += info.compress_size

        # calculate ratio
        if files_size != 0:
            self.__ratio = files_compress_size / files_size

        self.__files_size = files_size
        self.__files_compress_size = files_compress_size

    @property
    @__calculate
    def namelist(self) -> list[str]:
        """ Return deepcopy a list of file names in the archive """
        return deepcopy(self.__namelist)

    @property
    @__calculate
    def files_size(self) -> int:
        """ returns files total size in bytes """
        return self.__files_size

    @property
    @__calculate
    def files_compress_size(self) -> int:
        """ returns files total compress size in bytes """
        return self.__files_compress_size

    @property
    @__calculate
    def ratio(self) -> float:
        """ returns ratio (files_compress_size / files_size) """
        return self.__ratio

    @property
    def files_count(self) -> int:
        """ returns count of files """
        return len(self.__namelist)

    @property
    def is_zipfile(self) -> bool:
        """ returns True if it is a valid ZIP file. Else returns False """
        return zipfile.is_zipfile(self.path)

    @property
    def age(self) -> int:
        """Возвращает "возраст" файла в ПОЛНЫХ в днях."""
        age = (datetime.datetime.now() - self.modification_date).days

        return age

    def test(self) -> None | str:
        """
        Возвращает None если тест архива пройден, либо текст ошибки
        """
        if not zipfile.is_zipfile(self.path):
            return messages.ERROR_ZIP_FORMAT

        with zipfile.ZipFile(self.path, 'r') as zip_file:
            try:
                error_message = zip_file.testzip()
            except Exception:
                return messages.ERROR_ZIP_TESTING

        if error_message:
            return messages.ERROR_ZIP_CRC.format(error_message)

    def update(self) -> None:
        """ reload all object properties (re-read file) """
        super().update()
        self.__load_properties()


class FilesFilter:
    """
    Фильтр файлов фаловой системы.

    При создании экземпляра нужно передать список файлов (list), например:
    files_filter = FilesFilter(files_list)

    Далее добавить правило и значение (для правила) фильтрации, например:
    files_filter.add_rule(files_filter.rules.max_size, 4096)

    И получить отфильтрованный список имен файлов, например:
    files_list = files_filter.get_filenames()
    """
    def  __init__(self, filenames: list[str]) -> None:
        self.__files: list[object] = [
            DiskFile(filename)
            for filename in filenames
        ]

    def __get_filenames(self, files: list[object]) -> list[str]:
        """ Возвращает список путей файлов (path) из __files """
        return [f.path for f in files]

    @property
    def rules(self) -> object:
        """
        Возвращает экземпляр Rules.

        Каждый метод экземпляра принимает:
        f - объект файла (экземпляр DiskFile),
        v - значение для определения, удовлетворяет ли ему некоторое свойство
        экземплара DiskFile.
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
            def max_timedelta (self, file_object, value: datetime.timedelta
                    ) -> bool:
                """ Вернет булево условия: timedelta объекта файла не более,
                чем чем timedelta в value. """
                return file_object.get_timedelta() <= value

            @__check_type
            def min_timedelta (self, file_object, value: datetime.timedelta
                    ) -> bool:

                """ Вернет булево условия: timedelta объекта файла не менее,
                    чем timedelta в value. """
                return file_object.get_timedelta() >= value

            @__check_type
            def max_size(self, file_object, value: int) -> bool:
                """ Вернет булево условия: размер файла в байтах
                    не более, чем значение value. """
                return file_object.size <= value

            @__check_type
            def min_size(self, file_object, value: int) -> bool:
                """ Вернет булево условия: размер файла в байтах
                    не менее, чем значение value """
                return file_object.size >= value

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
                return not bool(
                        [dir_name for dir_name in dirs
                         if self._is_path_prefix(file_object.path, dir_name)]
                )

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

            def exclude_basenames(self, file_object,
                    basenames: list[str]) -> bool:
                """
                Вернет булево условия: имя и расширение файла (свойство
                .basename объекта файла) не совпадает ни с одним из тех,
                что указаны в списке basenames.
                """
                return not bool([basename for basename in basenames
                                 if file_object.basename == basename]
                )

           #  def contains_filename_extensions(self, file_object,
                    # value: list[str]) -> bool:
                # pass

            # def max_modification_date(self, file_object,
                    # value: datetime.datetime) -> bool:
                # pass




        return Rules()

    def add_rule(self, rules_method, value):
        """
        Фильтрует список __files с помощью переданных
        метода экземпляра класса self.rules.<locals>.Rules (rules_method)
        и значению (value).

        Пример вызова метода:
        files_filter = FilesFilter(files_list)
        files_filter.add_rule(files_filter.rules.max_size, 1024)

        Ожидается тип value в соответствии с методами:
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


class Ring:
    """
    Abstract archive folder 'ring'. Analyze and manage of backup files.
    """
    def __init__(self,
                 path: str,                       # path or abspath
                 prefix: str = '',                # prefix for file names
                 out_func: object | None = None,  # callback для вывода статуса
                 logger: logging.Logger | None = None,  # logger
                 ) -> None:

        # Свойство хранит абсолютный путь к ring-директории
        self.__abspath: str = os.path.abspath(path)

        # Backup-файлы, не соответствующие префиксу, будут помещены в свойство
        # __excluded_files, и при всех операциях будут проигнорированы.
        # При префиксе '' (пустая строка) никакие файлы не исключаются.
        self.__prefix: str = prefix

        # Хранит экземпляры BackupFile. Свойство .path у экземпляров содержит
        # абсолютный путь. Файлы, подходящие для управления ring-папкой.
        self.__files :list[object] = []

        # Хранит экземпляры BackupFile. Свойство .path у экземпляров содержит
        # абсолютный путь. Исключенный файлы, ими ring-папка не управляет.
        self.__excluded_files: list[object] = []  # Excluded files by prefix

        # Колл-бэк, который вызывается для информирования о статусе текущих
        # длительных операций. В колл-бэк передается аргумент. Его описание
        # см. в методе _out.
        self.__out_func = out_func

        # check and set logger
        self.__logger = None
        if logger:
            if isinstance(logger, logging.Logger):
                self.__logger = logger
            else:
                raise TypeError('logging.logger only')

        self.__load()

    @property
    def _Growth(self):
        """
        Возвращает датакласс Growth.

        Свойства класса: bytes: int, percentages: float, multiplier: float.
        """
        @dataclass
        class Growth:
            bytes: int
            percentages: float
            multiplier: float

        return Growth

    def _out(self, msg: str, key: str = None) -> None:
        """ отправляет колбэку, указанному при создании экземпляра Ring
        информацию о статусе длительных заданий """
        # если был указан коллбэк при создании экземпляра Ring, он будет
        # вызван, и ему будет передан аргумент типа кортеж. В кортеже
        # 1-й элемент - тип сообщения, второй - сообщение
        if not key:
            key = self.InfoKeys.MESSAGE
        info = key, msg
        if self.__out_func:
            self.__out_func(info)

    def __sort(self) -> None:
        """ Sort lists __files and __excluded_files by date modify """
        self.__files = sorted(self.__files,
                             key=lambda f: f.modification_date)

        self.__excluded_files = sorted(self.__excluded_files,
                             key=lambda f: f.modification_date)

    def __load(self) -> None:
        """
        Загружает список файлов в __files и исключенных файлов в
        __excluded_files.
        Сортирует от старого к новому backup-файлу
        эти списки.
        """

        # Функция определяет, соответствует ли имя файла префиксу
        def prefix_match(file_name: str, prefix: str) -> bool:
            return file_name[:len(self.__prefix)] == self.__prefix

        # Общий список файлов в директории (попадут и папки и ссылки)
        dir_list: list[str] = os.listdir(self.__abspath)

        # Оставить только файлы
        file_list: list[str] = [
                element for element in dir_list
                if os.path.isfile(os.path.join(self.__abspath, element))
        ]

        # в списке __files сохранить объекты файлов, соответствующие префиксу
        self.__files: list[object] = [
                BackupFile(os.path.join(self.__abspath, f))  # abspath
                for f in file_list if prefix_match(f, self.__prefix)
        ]

        # в списке __excluded_files сохранить объекты файлов, не
        # соответствующие префиксу
        self.__excluded_files: list[object] = [
                BackupFile(os.path.join(self.__abspath, f))  # abspath
                for f in file_list if not prefix_match(f, self.__prefix)
        ]

        self.__sort()

    def __get_file(self, index: int) -> object | str:
        """
        Получить файл из __files с заданным индексом.

        Возвращает объект файла или str в случае ошибки
        """
        try:
            backup_file = self.__files[index]
        except IndexError:
            return messages.FILE_NOT_EXIST.format(index)

        return backup_file


    def __delete_file(self, index: int) -> None | str:
        """
            Удаляет файл средствами ОС физически. Исключает из списка __files
            Возвращает None если нет ошибок, или текст ошибки
        """
        backup_file = self.__get_file(index)
        if type(backup_file) is str:
            return backup_file  # вернет текст ошибки

        # отправить сообщения о статусе в коллбэк
        self._out(messages.DELETING_FILE)
        self._out(backup_file.basename, self.InfoKeys.FILENAME)
        self._out('', self.InfoKeys.WORKING)

        try:
            # удалить файл
            os.remove(backup_file.abspath)
        except Exception as e:
            self._out('', self.InfoKeys.ERROR)
            return messages.ERROR_DELETING_FILE.format(
                    backup_file.abspath, f'{e} {type(e)}')

        self.__files.pop(index)

        self._out('', self.InfoKeys.OK)

    @property
    def InfoKeys(self):
        """
        Возвращает класс InfoKeysDefaults со свойствами класса (все
        свойства - константы :str).
        """
        class InfoKeys:
            MESSAGE = 'message'
            FILENAME = 'filename'
            WORKING = 'working'
            OK = 'ok'
            ERROR = 'error'

        return InfoKeys

    @property
    def abspath(self) -> str:
        """ Возвращает абсолютный путь к папке ring :str """
        return self.__abspath

    @property
    def files_count(self) -> int:
        """ returns total files count """
        return len(self.__files)

    @property
    def files_size(self) -> int:
        """ returns total files size in bytes """
        return sum([f.size for f in self.__files])

    @property
    def excluded_files_count(self) -> int:
        """ returns total excluded files count """
        return len(self.__excluded_files)

    @property
    def excluded_files_size(self) -> int:
        """ returns total excluded files size in bytes """
        return sum([f.size for f in self.__excluded_files])

    def cut_count(self, count: int) -> None | str:
        """
        Обрезает кольцо архивов в ring-папке по количеству файлов
        (лишние файлы удаляются с диска от старых к новым).

        Возвращает None в случае успеха или текст ошибки.
        count - количество файлов.
        """
        if count < 0:
            return messages.BAD_COUNT

        while len(self.__files) > count:
            error_message = self.__delete_file(index=0)
            if error_message:
                return error_message

    def cut_age(self, age: int) -> None | str:
        """
        Обрезает кольцо архивов в ring-папке по возрасту файлов
        (файлы, старше указанного возраста в днях, удаляются с диска).

        Возвращает None в случае успеха или текст ошибки.
        age - возраст в днях.
        """
        if age < 0:
            return messages.BAD_AGE

        while len(self.__files) > 0 and self.__files[0].age > age:
            error_message = self.__delete_file(index=0)
            if error_message:
                return error_message

    def cut_space(self, space: int) -> None | str:
        """
        Обрезает кольцо архивов в ring-папке по объему
        (файлы удаляются с диска до тех пор, пока их совокупный
        объем не будет меньше или равен переданному).

        Возвращает None в случае успеха или текст ошибки.
        space - совокупный объем в гигабайтах.
        """
        if space < 0:
            return messages.BAD_SPACE

        while self.files_size > space * 1024**3:
            error_message = self.__delete_file(index=0)
            if error_message:
                return error_message

    def delete_file(self, index: int) -> None | str:
        """
        Физически удаляет файл с диска.

        Возвращает None в случае успеха или текст ошибки.
        index - индекс файла.
        """
        return self.__delete_file(index=index)

    def get_files(self) -> list[object]:
        """
        возвращает список файлов ring-папки (объектов
        backupfile, точнее - их глубокую копию).
        """

        return deepcopy(self.__files)

    def get_excluded_files(self) -> list[object]:
        """
        возвращает список исключенных из ring-папки файлов (объектов
        backupfile, точнее - их глубокую копию).
        """

        return deepcopy(self.__excluded_files)

    def update(self) -> None:
        """
        заново читает ring-папку и заполняет __files, __excluded_files.
        """
        self.__files = []
        self.__excluded_files = []
        self.__load()

    def test_file(self, index: int) -> None | str:
        """
        Тестирует файл с указанным индексом на предмет ошибок zip-формата.

        Возвращает None или текст ошибки.
        """
        backup_file = self.__get_file(index)
        if type(backup_file) is str:
            return backup_file  # вернет текст ошибки

        self._out(messages.TESTING_FILE)
        self._out(backup_file.basename, self.InfoKeys.FILENAME)
        self._out('', self.InfoKeys.WORKING)

        error_message = backup_file.test()

        if error_message:
            self._out('', self.InfoKeys.ERROR)
            return error_message

        self._out('', self.InfoKeys.OK)

    def get_file_content(self, index: int) -> list | str:
        """
        Возвращает namelist (список имен содержащихся файлов) backup-файла.

        В случае ошибки вернет строку.
        """
        backup_file = self.__get_file(index)
        if type(backup_file) is str:
            return backup_file  # вернет текст ошибки

        return backup_file.namelist

    def get_file_growth(self, index: int) -> object | None | str:
        """
        возвращает объект с информацией о приросте объема указанного
        backup-файла по сравнению с предыдущим.

        Свойства: bytes - прирост в байтах (int), percentages - прирост в
        процентах (float), multiplier мультипликатор (float).

        В случае ошибки возвращает строку с текстом ошибки.
        В случае index=0 возвращает None.
        """
        backup_file = self.__get_file(index)
        if type(backup_file) is str:
            return backup_file  # вернет текст ошибки

        previous_backup_file = self.__get_file(index - 1)
        if type(backup_file) is str:
            return backup_file  # вернет текст ошибки

        # если это файл с индексом 0, вернуть None, поскольку у него нет
        # прироста
        if index == 0:
            return None

        size = backup_file.size             # размер в байтах текущего архива
        p_size = previous_backup_file.size  # размер в байтах предыдущ. архива

        # если пред. размер = 0, то, чтобы избежать деления на 0,
        # вернуть умолчание (размер файла, бесконечность, бесконечность)
        if p_size == 0:
            return self._Growth(bytes=size, percentages=float('inf'),
                    multiplier=float('inf'))

        growth_bytes: int = size - p_size
        growth_percentages: float = growth_bytes / p_size * 100
        growth_multiplier: float = size / p_size

        return self._Growth(bytes=growth_bytes, percentages=growth_percentages,
                multiplier=growth_multiplier)






    def create_backup(
            self,
            basename: str,        # Имя создаваемого архива
            compression_level: int,    # степень сжатия
            filenames_list: list[str]

            ):
        """
        """
        ok = True

        zip_compression = zipfile.ZIP_STORED
        if deflated:
            zip_compression = zipfile.ZIP_DEFLATED

        full_path = '{}{}'.format(self.__path, zip_file_name)  # полный путь к
                                                               # архиву

        # Если будем забирать только сегодняшние файлы, то сразу сохранить дату
        if only_today_files:
            date_now = '{:04d}-{:02d}-{:02d}'.format(
                    datetime.datetime.now().year,
                    datetime.datetime.now().month,
                    datetime.datetime.now().day,
                    )

        with zipfile.ZipFile(full_path,
                             mode='w',
                             compression=zip_compression,
                             allowZip64=True,
                             compresslevel=compression_level,
                             ) as zip_file:
            # init
            total_file_sizes = 0
            total_file_compress_sizes = 0
            total_files = 0

            print('Создаю:', full_path)

            # Перечисляем 'source_dirs', т.е имена папок в корне архива,
            # которые задаются словарем objects (ключ)
            for folder in objects:
                self.__out({'folder': folder})

                # Перечисляем Список файлов (значение)
                for file in objects[folder]:

                    # Пропускаем итерацию, если это папка
                    if os.path.isdir(file):
                        continue

                    # Отбрасываем пути и сохраняем в переменной чистое
                    # ИМЯ ФАЙЛА
                    file_name = str(file.split('/')[-1])

                    # Пропускаем итерацию, если имя файла в списке исключенных
                    if file_name in exclude_file_names:
                        print(' ИСКЛЮЧЕН!')
                        continue

                    # Получаем обрезанное имя файла (послед. 50 сим.)
                    file_print = file[-50:]
                    # Если обрезанное имя не совпадает с полным, то добавляем
                    # [...] к началу обрезанного имени
                    if file_print != file:
                        file_print = '[..]{}'.format(file_print)
                    # Иначе - заполняем пробелами
                    else:
                        file_print += f'{" " * (54 - len(file_print))}'

                    # Печатаем имя файла
                    try:
                        print('+ {}'.format(file_print),
                              end=' ',
                              flush=True,
                              )
                    except UnicodeEncodeError:
                        print('ОШИБКА КОДИРОВКИ',
                              end=' ',
                              flush=True,
                              )

                    ### ТРЕБУЕТ ИСПРАВЛЕНИЯ SOURCE_DIRS ### !!! !!! !!!
                    # Имя файла внутри zip-архива такое:
                    if file[:len(source_dir_name)] == source_dir_name:
                        arcname = folder + file[len(source_dir_name)-1:]
                    else:
                        arcname = folder + '/absolute_path/'+ file

                    # Исключение двойной косой //
                    arcname = arcname.replace('//', '/')

                    # Если только сегодняшние
                    if only_today_files:
                        try:
                            # Получаем дату изм. файла средствами ОС
                            date_modify = os.path.getmtime(file)
                            # Преобразуем в локальное время (будет строка)
                            date_modify = time.ctime(date_modify)
                            # Преобразуем в datetime.datetime
                            date_modify = datetime.datetime.strptime(
                                    date_modify, "%a %b %d %H:%M:%S %Y")
                            date_modify = str(date_modify)[:10]
                        except FileNotFoundError:
                            self.__out(color='yellow',
                                          msg='Файл больше не существует!',
                                          )
                        except Exception:
                            self.__out(color='yellow',
                                          msg='Ошибка...',
                                          )
                        # Если не сегодняшний - пропустить итерацию
                        if date_now != date_modify:
                            print(' НЕСВЕЖИЙ!')
                            continue

                    # Записываем файл в архив
                    try:
                        zip_file.write(file, arcname)

                    except FileNotFoundError:
                        self.__out(color='yellow', msg='Файл больше не существует!')
                        continue

                    except Exception as exception:
                        self.__out(color='red', msg='Критическая ошибка (%s)' % exception)
                        continue

                    # Получаем сжатый размер файла в архиве
                    compress_size = (
                            zip_file.infolist()[-1].compress_size)

                    # Нарастить счетчик совокупного объема файлов в сжатом виде
                    total_file_compress_sizes += compress_size

                    # Получаем исходный размер файла в архиве
                    file_size = (
                        zip_file.infolist()[-1].file_size)

                    # Нарастить счетчик совокупного объема файлов в исход. виде
                    total_file_sizes += file_size

                    # Вывод на экран инф. о степени компрессии добавленного
                    # в архив файла
                    if file_size > 0: # Проверка, что больше 0,
                                      # предотвращение деления на 0
                        # Вычислить степень сжатия
                        file_compression = '{:3d}% '.format(
                            int(compress_size / file_size * 100))

                    # Вывод на экран  инф. о компрессии
                    if file_size != 0:
                        self.__out({'file compression': file_compression})

                        self.__out({
                                'msg': format_bytes(file_size),
                        })
                        self.__out({
                                'color': 'green',
                                'msg': ' >>> ',
                        })
                        self.__out({
                                'msg': format_bytes(compress_size),
                        })
                    # или знака = , если это папка?
                    else:
                        self.__out({
                                'color': 'green',
                                'msg': '   =',
                        })

                    # Нарастить счетчик файлов
                    total_files += 1

        # Вычислить присвоить общую компрессию
        total_file_compression = ' '
        if total_file_sizes > 0:
            percents = int(total_file_compress_sizes
                           / total_file_sizes * 100)
            total_file_compression = f'{percents}% '

        # Вывод на экран итога с количеством файлов и объемом
        print('-' * 56)
        self.__out(color='purple', msg='ИТОГО: ', end='')
        print(f'{total_files} файлов | ', end='')
        self.__out(color='green', msg=total_file_compression, end='')
        print(format_bytes(total_file_compress_sizes))

        # Если файлы есть в архиве.......
        if total_file_sizes > 0:
            total_file_compression_result = \
                str(int(total_file_compress_sizes /
                        total_file_sizes * 100)) + '%, '

            result = f'Добавлен:\n{zip_file_name}\n' +\
                total_file_compression_result +\
                f'{format_bytes(total_file_sizes)} >>> ' +\
                f'{format_bytes(total_file_compress_sizes)}, ' +\
                f'{total_files} файлов\n'
        # Если нет - удаляем архив и ......
        else:
            total_file_compression_result = ''
            ok = False

            os.remove(full_path)
            print('Пустой архив. Удален!')

            result = ''
        return ok, result

    def extract_archive(self, dir_name, file_index: int=-1) -> (bool, str):
        """
        Извлекает содержимое архивного файлав в указанную директорию
        """
        ok = True
        result = 'Успешно.'

        # Добавить в конец пути извлечения папку
        dir_name =  dir_name + '_RING_RESTORED/'

        try:
            file = self.__files[file_index]  # Получить объект (файл)
        except IndexError:  # Обработка исключения, если неверно передан индекс
            ok = False
            result = 'Нет файла с номером {}!'.format(file_index + 1)
            return ok, result

        print('Извлекается', file.get_file_name(), 'в', dir_name)

        # Открывается файл архива и все его файлы извлекаются в цикле с выводом
        # информации о номере файла и его размере
        with zipfile.ZipFile(file.get_full_path(), 'r') as zip_file:

            zip_names_list = zip_file.namelist()
            total_files = len(zip_names_list)

            curent_number = 0
            for name in zip_names_list:
                curent_number += 1
                self.__out(msg=f'- ({curent_number}/{total_files}) ', end='')
                self.__out(
                        msg=format_bytes(zip_file.infolist()[zip_names_list.index(name)].compress_size),
                        end=' ',
                        )
                self.__out(msg='{}...'.format(name), end='', flush=True)
                try:
                    zip_file.extract(name, dir_name)
                except OSError:  # Обработка исключения: в папку нет прав писать
                    ok = False
                    result = 'Запись в ' + dir_name + 'невозможна!'
                    return ok, result

                self.__out(msg='ok', color='green')
        return ok, result













    # decorator
#    def __log(func)# :
        # """ декоратор логирования для отладки (debug) """
        # @functools.wraps(func)
        # def wrapper(self, *args, **kwargs):
            # if not self.__logger:
                # return func(self, *args, **kwargs)
            # # logging
            # self.__logger.debug(
                    # f'TRACE called instance Ring.{func.__name__}() width {args}, {kwargs}')

            # # original result
            # func_result = func(self, *args, **kwargs)

            # # logging
            # self.__logger.debug(
                    # f'TRACE called instance Ring.{func.__name__}() returned {func_result}')

            # # returns original result
            # return func_result

        # return wrapper


# class logger_wrapper:
    # """
    # Wrapper for logger.
    # """
    # def __init__(self, logger: object = None) -> None:
        # # defaults
        # self.__enable_logging = False   # enabled logging (default disabled)
        # self.__logger = None            # logger object (logging.Logger)
                                        # # or None (default None)
        # # check and set logger
        # if isinstance(logger, logging.Logger):
            # self.__logger = logger
            # self.__enable_logging = True
        # else:
            # raise TypeError('logging.logger only.')

    # def debug(self, *args, **kwargs):
        # if self.__enable_logging:
            # self.__logger.debug(*args, **kwargs)

    # def info(self, *args, **kwargs):
        # if self.__enable_logging:
            # self.__logger.info(*args, **kwargs)

    # def error(self, *args, **kwargs):
        # if self.__enable_logging:
            # self.__logger.error(*args, **kwargs)

    # def log(self, *args, **kwargs):
        # if self.__enable_logging:
            # self.__logger.log(*args, **kwargs)
