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

from .human_format import format_bytes
from . import messages
from .disk_file import DiskFile


def to_dict(func, key: str = ''):
    """ декоратор для преобразования в словарь с одним ключем:значением """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        func_result = func(*args, **kwargs)
        return {key: func_result}
    return wrapper


def log(func, logger: logging.Logger) -> None:
    """ декоратор для логирования """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        # original result
        func_result = func()

        # logging
        logger.log(logger.level,
                   'run func %s, result: %s' % (func.__name__, func_result),
                   *args,
                   **kwargs)

        # returns original result
        return func_result

    return wrapper


class logger_wrapper:
    """
    Wrapper for logger.
    """
    def __init__(self, logger: object = None) -> None:
        # defaults
        self.__enable_logging = False   # enabled logging (default disabled)
        self.__logger = None            # logger object (logging.Logger)
                                        # or None (default None)
        # check and set logger
        if isinstance(logger, logging.Logger):
            self.__logger = logger
            self.__enable_logging = True
        else:
            raise TypeError('logging.logger only.')

    def debug(self, *args, **kwargs):
        if self.__enable_logging:
            self.__logger.debug(*args, **kwargs)

    def info(self, *args, **kwargs):
        if self.__enable_logging:
            self.__logger.info(*args, **kwargs)

    def error(self, *args, **kwargs):
        if self.__enable_logging:
            self.__logger.error(*args, **kwargs)

    def log(self, *args, **kwargs):
        if self.__enable_logging:
            self.__logger.log(*args, **kwargs)


class BackupFile(DiskFile):
    """
    BackupFile - class for each buckup file in the ring directory.
    """
    def __init__(self, path: str) -> None:
        DiskFile.__init__(self, path=path)

        self.__files_list = []          # список файлов в архиве
        self.__calculated = False       # признак вычесленных ленивых данных

        self.__files_size = 0           # размер всех файлов без компрессии
        self.__files_compress_size = 0  # размер всех файлов с компрессией
        self.__ratio = 1                # коэффициент сжатия

    # decorator
    def __calculate(func):
        """
        Декоратор предварительно проверяет загружена ли информация о zip-файле.
        Если нет - загружает, и только затем вызывает сл. функцию.
        """
        def wrapper(self):
            if not self.__calculated:
                self.__load_properties()
            return func(self)
        return wrapper

    def __load_properties(self) -> None:
        """ load and calculate properties from zipfile """
        self.__calculated = True

        if not zipfile.is_zipfile(self.path):
            return

        with zipfile.ZipFile(self.path, 'r') as zip_file:
            # Name List of files inside archive
            name_list = zip_file.namelist()

        # список фйлов в архиве
        self.__files_list = list(
            # исключить строки, оканчивающиеся на символ /
            filter(lambda e: len(e) > 0 and e[-1] != '/', name_list)
        )

        # init
        files_size = 0
        files_compress_size = 0

        for element in self.__files_list:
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
    def files_list(self) -> list:
        """ returns files list """
        return self.__files_list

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
        return len(self.__files_list)

    @property
    def is_zipfile(self):
        """ returns True if it is a valid ZIP file. Else returns False """
        return zipfile.is_zipfile(self.path)

    @property
    def age(self, date_now: datetime.datetime = datetime.datetime.now()) -> int:
        """Возвращает "возраст" файла в ПОЛНЫХ в днях."""
        age = (date_now - self.modification_date).days

        return age

    def test(self) -> None | str:
        """
        Возвращает результат тестирования архива либо текст ошибки
        """
        if not zipfile.is_zipfile(self.path):
            return messages.ERROR_ZIP_FORMAT

        with zipfile.ZipFile(self.path, 'r') as zip_file:
            try:
                result = zip_file.testzip()
            except Exception:
                return messages.ERROR_ZIP_TESTING

        if result:
            result = messages.ERROR_ZIP_CRC

        return result

    def update(self) -> None:
        super().update()
        self.__load_properties()


class Ring:
    """
    Archive ring. Analyze and manage of backup files.
    """
    def __init__(self,
                 out: object = print,          # callback for info out
                 logger: object = None,        # logger object (logging.Logger)
                 logger_level: str = 'debug',  # logging level
                 ):

        self.__total_files = 0  # Total files in Ring counter
        self.__total_space = 0  # Total Ring space counter
        self.__files = []       # Ring files list
        self.__out = out        # out function for info return

        self.__logger = logger_wrapper(logger)  # logger


    def __calculate(self) -> None:
        """
        Calculate of self.__total_files and self.__total_space
        """
        self.__total_files = int(len(self.__files))
        self.__total_space = 0
        for backup_file in self.__files:
            self.__total_space += backup_file.get_size()

    def __append(self, file_object: object) -> None:
        """
        Append backup file to ring
        """
        self.__files.append(file_object)
        self.__calculate()

    def sort(self) -> None:
        """
        Sort list in self.__files by date modify
        """
        sorted_list = sorted(self.__files,
                key=lambda backup_file: backup_file.get_date_modify())

        self.__files = sorted_list

    def clear(self) -> None:
        """
        Clear files list. The ring becomes empty.
        """
        self.__files = []
        self.__calculate()

    def load(self, path: str, prefix: str, show_excluded: bool=True) -> None:
        """
        Загружает список файлов в атрибут __files и информацию о них
        непосредственно из указанной папки.
        """
        self.__path = path            # Full path to ring dir
        self.__files_prefix = prefix  # Name file prefix for include. '' - all
        self.__show_excluded = show_excluded  # show excluded files (if the
                                              # files doesn't match the prefix)
        # Get file list from OS
        all_files_list = os.listdir(self.__path)

        # init
        excluded_files_count = 0
        excluded_files_size = 0

        for file_name in all_files_list:
            full_path = self.__path + file_name

            # Получаем объем файла средствами ОС
            size = os.path.getsize(full_path)

            # Если файл соотв. префиксу и это файл, а не папка
            if file_name[:len(self.__files_prefix)] == self.__files_prefix \
                    and os.path.isfile(full_path):

                # Получаем дату изм. файла средствами ОС
                date_modify = os.path.getmtime(full_path)

                # Преобразуем в локальное время (будет строка)
                date_modify = time.ctime(date_modify)

                # Преобразуем в datetime.datetime
                date_modify = datetime.datetime.strptime(
                        date_modify, "%a %b %d %H:%M:%S %Y")

                # Создать объект BackupFile
                file = BackupFile(file_name=file_name,
                                full_path=full_path,
                                size=size,
                                date_modify=date_modify)

                # Присоединить файл (вызывается метод)
                self.__append(file)

                continue

            # Иначе показать, что файл исключен, если show_excluded
            if show_excluded:
                print('Исключен по префиксу:', file_name)

            # excluded files count and size counters
            excluded_files_count += 1
            excluded_files_size += size

        # Show excluded files info
        if excluded_files_count > 0:
            excluded_files_size = format_bytes(excluded_files_size)
            print('Исключенные по префиксу файлы в папке:')
            print('Количество:', excluded_files_count, end='; ')
            print('Общий объем:', excluded_files_size)

        self.__calculate()

    def cut_by_count(self, count: int):
        """
        Обрезает кольцо архивов в ring-папке по количеству файлов
        (лишние файлы удаляются физически с диска от старых к новым)
        """
        while len(self.__files) > count:
            self.__files[0].delete_from_disk()
            self.__files.pop(0)

        self.__calculate()

    def cut_by_age(self, max_age: int):
        """
        Обрезает кольцо архивов в ring-папке по возрасту файлов
        (файлы, старше указанного возраста в днях,
        удаляются физически с диска)
        """
        while len(self.__files) > 0 and \
                self.__files[0].get_age() > max_age:
            self.__files[0].delete_from_disk()
            self.__files.pop(0)

        self.__calculate()

    def cut_by_space(self, gigabytes: int):
        """
        Обрезает кольцо архивов в ring-папке по объему
        (файлы удаляются физически с диска до тех пор, пока их совокупный
        объем не будет меньше или равен переданному)
        """
        while self.__total_space > gigabytes * 1024**3:
            self.__files[0].delete_from_disk()
            self.__files.pop(0)
            self.__calculate()

    def kill(self, file_index: int):
        """
        Физически удаляет файл с диска (с указанным индексом)
        """
        ok = True
        result = ''

        try:
            killing_file = self.__files[file_index]
        except IndexError:  # Обработка исключения, если неверно передан индекс
            ok = False
            result = messages.FILE_NUMBER_NOT_EXIST.format(file_index + 1)
            return ok, result

        print('Удаляется', killing_file.get_full_path(),
              'index=', file_index, 'file_number =', file_index+1)

        killing_file.delete_from_disk()

        return ok, result

    def get_files(self) -> [object, ...]:
        """
        Возвращает список объектов BackupFile
        """
        return self.__files

    def get_total_space(self) -> int:
        """
        Возвращает текущий совокупный объем файлов в ring-папке
        """
        return self.__total_space

    def get_total_files(self):
        """
        Возвращает количество файлов в ring-папке
        """
        return self.__total_files

    def new_archive(
            self,
            zip_file_name: str,        # Имя создаваемого архива
            source_dir_name: str,      # Имя папки-источника
            deflated: bool,            # флаг deflated - "сжатый"
            compression_level: int,    # степень сжатия
            only_today_files: bool,    # только сегодняшние файлы
            exclude_file_names: list,  # имена файлов-исключений
                                       # (не включаются в архив)
            objects: dict,  # словарь, заполненный сл. обр.:
                            # {'имя папки в архиве':
                            #  ['полный путь к файлу1',
                            #   'полный путь к файлу2',
                            #   ...
                            #  ],
                            #
                            #  ...
                            # }
            ):
        """
        СОЗДАЕТ АРХИВ И СКЛАДЫВАЕТ ЕГО В ring-ПАПКУ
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

    def get_content(self, file_index: int=-1) -> (bool, str):
        """
        Возвращает содержимое архива (ring-файла в папке ring)
        """
        ok = True

        try:
            file = self.__files[file_index]
        except IndexError:
            ok = False
            result = 'Нет файла с номером {}!'.format(file_index + 1)
            return ok, result

        full_path = file.get_full_path()

        print('Читаю файл {} ...'.format(full_path))
        result = file.get_content()[1]
        return ok, result

    def test_archive(self, file_index: int=-1) -> (bool, str):
        """
        Тестирует архив в ring-папке (с конкретным индексом)
        на предмет ошибок zip-формата
        """
        ok = True

        try:
            file = self.__files[file_index]
        except IndexError:
            ok = False
            result = 'Нет файла с номером {}!'.format(file_index + 1)
            return ok, result

        full_path = file.get_full_path()

        print('Тестирую файл {} ...'.format(full_path))
        ok, result = file.zip_test()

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
