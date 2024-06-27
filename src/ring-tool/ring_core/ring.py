"""
Модуль содержит классы для реализации основной абстрактной идеи
ядра ring.
"""


import os
import zipfile
import functools
import datetime
from copy import deepcopy
from dataclasses import dataclass
import logging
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


class Ring:
    """
    Abstract archive folder 'ring'. Analyze and manage of backup files.
    """
    def __init__(self,
                 path: str,                       # path or abspath
                 prefix: str = '',                # prefix for file names
                 out: object | None = None,  # callback для вывода статуса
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
        self.__out = out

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

    def _out(self, *args: tuple[str, str]) -> None:
        """
        Отправляет колбэку, указанному при создании экземпляра Ring
        информацию о статусе длительных заданий.

        Принимает кортежи (msg: str, type: str = None).
        Итерирует принятые кортежи; первый элемент - текст сообщения,
        второй - тип сообщения.
        """
        # если был указан коллбэк при создании экземпляра Ring, он будет
        # вызван, и ему будет передан аргумент типа кортеж. В кортеже
        # 1-й элемент - cообщение, второй - тип сообщения.

        # выйти, если нет self.__out
        if not self.__out:
            return

        for arg in *args:
            # если переданный кортеж не имеет второго элемента
            if len(arg) == 1:
                arg: tuple = (arg[0], self.InfoKeys.MESSAGE)

            self.__out(arg)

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

    def __auto_delete_file(self, index: int) -> None | str:
        """
        Автоматически удаляет файлы по правилам.

        Возвращает None если нет ошибок, или текст ошибки.
        """
        # Если ноль файлов внутри
        if self.__files[index].files_count == 0:
            self._out(messages.BACKUP_EMPTY_AND_DELETING, self.InfoKeys.WARNING)
            return self.__delete_file(index)

    def __delete_file(self, index: int) -> None | str:
        """
            Удаляет файл средствами ОС физически. Исключает из списка __files
            Возвращает None если нет ошибок, или текст ошибки.
        """
        backup_file = self.__get_file(index)
        if type(backup_file) is str:
            return backup_file  # вернет текст ошибки

        # отправить сообщения о статусе в коллбэк
        self._out(
                (messages.DELETING_FILE),
                (backup_file.basename, self.InfoKeys.FILENAME),
                ('', self.InfoKeys.WORKING),
        )

        try:
            # удалить файл
            os.remove(backup_file.abspath)
        except Exception as e:
            self._out(('', self.InfoKeys.ERROR))
            return messages.ERROR_DELETING_FILE.format(
                    backup_file.abspath, f'{e} {type(e)}')

        self.__files.pop(index)

        self._out(('', self.InfoKeys.OK))

    @property
    def InfoKeys(self):
        """
        Возвращает класс InfoKeysDefaults со свойствами класса (все
        свойства - константы :str).
        """
        class InfoKeys:
            MESSAGE = 'message'
            WARNING = 'warning'
            ERROR = 'error'

            WORKING = 'working'
            OK = 'ok'

            FILENAME = 'filename'
            NUMBER = 'number'
            BYTES = 'bytes'
            TO = 'to'
            TOTAL = 'total'
            RATIO = 'ratio'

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

        self._out(
                (messages.TESTING_FILE),
                (backup_file.basename, self.InfoKeys.FILENAME),
                ('', self.InfoKeys.WORKING),
        )

        error_message = backup_file.test()

        if error_message:
            self._out(('', self.InfoKeys.ERROR))
            return error_message

        self._out(('', self.InfoKeys.OK))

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
        # если это файл с индексом 0, вернуть None, поскольку у него нет
        # прироста
        if index == 0:
            return None

        backup_file = self.__get_file(index)
        if type(backup_file) is str:
            return backup_file  # вернет текст ошибки

        previous_backup_file = self.__get_file(index - 1)
        if type(backup_file) is str:
            return backup_file  # вернет текст ошибки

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
            basename: str, # Имя создаваемого архива без префикса
                           # (он будет добавлен автоматически)
            compression_level: int,         # степень сжатия 0-9
            filenames: list[str],           # имена архивируемых файлов
            omit_filenames_path: str = '',  # опустить этот путь в arcname
            ) -> None | str:
        """
        Создает новый backup-файл в ring-папке.

        Возвращает None в случае успеха или текст ошибки.
        """
        def zip_write(zip_file: object, number: int, filename: str) -> None:
            """ добавляет файл в архив """
            # Задаем архивное имя файла (опускаем omit_filenames_path)
            arcname = filename[len(omit_filenames_path):] \
                    if omit_filenames_path and omit_filenames_path == \
                    os.path.commonpath((omit_filenames_path, filename)) \
                    else filename

            # Вывести номер файла, имя файла
            self._out(
                    (number, self.InfoKeys.NUMBER),
                    (filename, self.InfoKeys.FILENAME),
                    ('', self.InfoKeys.WORKING),
            )

            # Записываем файл в архив
            try:
                zip_file.write(filename, arcname=arcname,               )
            except FileNotFoundError:
                self._out(
                    (messages.FILE_NOT_FOUND_ON_DISK, self.InfoKeys.ERROR)
                )
            except Exception as exception:
                self._out(
                    (messages.FILE_NOT_FOUND_ON_DISK, self.InfoKeys.ERROR)
                )
            else:
                # Информация о последнем записанном файле в архив
                file_info = zip_file.infolist()[-1]

                self._out(
                        (file_info.file_size, self.InfoKeys.BYTES),
                        ('', self.InfoKeys.TO),
                        (file_info.compression_size, self.InfoKeys.BYTES),
                    )

        def out_total_info(new_backup_file: object) -> None:
            """ выводит в колбэк информацию об итогах создания backup """
            # Вывод итога с количеством файлов и объемом
            self._out(
                # TOTAL
                (messages.NEW_BACKUP_TOTAL, self.InfoKeys.TOTAL),
                # files count
                (messages.NEW_BACKUP_TOTAL_FILES.format(
                    new_backup_file.files_count
                )),
                # ratio
                (messages.NEW_BACKUP_TOTAL_RATIO.format(
                    str(int(new_backup_file.ratio * 100))
                ), self.InfoKeys.RATIO),
                # files size
                (new_backup_file.files_size, self.InfoKeys.BYTES),
                # to
                ('', self.InfoKeys.TO),
                # compress size
                (new_backup_file.files_compress_size, self.InfoKeys.BYTES),
            )

        # Поправляем опускаемый путь
        omit_filenames_path = os.path.normpath(omit_filenames_path)

        # Добавить префикс к имени backup-файла
        basename = f'{self.__prefix}{basename}'

        # Абсолютный путь к архиву (полный, т.е. путь к ring + basename)
        abspath = os.path.join(self.abspath, basename)

        # Определяем: сжатый архив или не сжатый
        zip_compression = zipfile.ZIP_STORED \
                if compression_level == 0 else zipfile.ZIP_DEFLATED

        self._out(
                (messages.CREATING_BACKUP_FILE),
                (abspath, self.InfoKeys.FILENAME),
                ('', self.InfoKeys.WORKING),
        )

        try:
            # Создание backup (zip)
            with zipfile.ZipFile(abspath,
                                 mode='w',
                                 compression=zip_compression,
                                 allowZip64=True,
                                 compresslevel=compression_level,
                                 ) as zip_file:

                # Перечисляем переданные имена файлов
                for number, filename in enumerate(filenames):
                    zip_write(zip_file=zipfile, nubmer=number,
                              filename=filename)

        except Exception as e:
            return messages.ERROR_BACKUP_CREATING.format(f'{e} {type(e)}')

        new_backup_file = BackupFile(path=abspath)

        # вывести информацию об итогах
        out_total_info(new_backup_file)

        # добавить backup к списку self.__files
        self.files.append(new_backup_file)

        # запустить проверку на удаление нового backup
        return self.__auto_delete_file(-1)






    def restore_backup(self, dir_name, file_index: int=-1) -> (bool, str):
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
