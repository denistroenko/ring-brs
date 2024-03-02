import datetime


class BackupFile:
    """
    BackupFile - base file object for each buckup file in the ring directory.
    """
    def __init__(self,
                 file_name: str,    # file name in filesystem
                 full_path: str,    # full path from without name of file
                 size: int,         # file size in bytes
                 date_modify: datetime.datetime,    # date modify in
                                                    # datetime.datetime format
                 ):

        self.__name = str(file_name)        # file name
        self.__full_path = str(full_path)   # full path without file name
        self.__size = int(size)             # file size in bytes
        self.__date_modify = date_modify    # date modify in datetime.datetime
                                            # format

    def __str__(self) -> str:
        """
        Возвращает имя файла
        """
        return self.__name

    def get_file_name(self) -> str:
        """
        Возвращает имя файла
        """
        return self.__name

    def get_full_path(self) -> str:
        """
        Возвращает полный путь к файлу
        """
        return self.__full_path

    def get_date_modify(self) -> datetime.datetime:
        """
        Возвращает дату изменения файла
        """
        return self.__date_modify

    def get_size(self) -> int:
        """
        Возвращает размер файла
        """
        return self.__size

    def get_age(self) -> int:
        """
        Возвращает "возраст" файла в ПОЛНЫХ в днях,
        т.е., если файлу 3 дня и 23 часа, то все равно полных дней вернется 3
        """
        date_now = datetime.datetime.now()
        date_modify = self.__date_modify

        age_seconds = (date_now - date_modify).total_seconds()
        age = int(age_seconds / 60 / 60 / 24)

        return age

    def get_content(self) -> (bool, str):
        """
        Возвращает содержимое архива и итог по числу файлов и объему
        """
        try:
            zip_file = zipfile.ZipFile(self.__full_path, 'r')
        except zipfile.BadZipfile:
            return False, 'Ошибка формата zip-файла!'

        # Name List of files inside archive
        name_list = zip_file.namelist()

        # Counters
        files_count = 0
        files_size = 0
        files_compress_size = 0

        # Create new Name List (w/o folders)
        names = []

        for line in name_list:
            # if it is file
            if len(line) > 0 and line[-1] != '/':
                # append line to Name List
                names.append(line)

                # + files counter
                files_count += 1

                # get zip-info about curent file (line)
                info = zip_file.getinfo(line)

                # + total files size counter
                files_size += info.file_size

                # + total files compress counter
                files_compress_size += info.compress_size

        # init result
        result = ''

        # creating result
        if names == None:
            return False, result

        for name in names:
            result += name + '\n'

        # for draw line
        result += '-' * 55 + '\n'

        # for total files count
        result += '\33[35mИТОГО:\33[37m Файлов в архиве - '
        result += str(files_count) + ' | '

        # for total size
        result += format_bytes(files_size)
        result += ' >>> '
        result += format_bytes(files_compress_size) + ' '

        # for compress percents
        if files_size > 0:
            result += '\33[32m'
            result += str(int(files_compress_size / files_size * 100))
            result += '%' + '\33[37m'

        return True, result

    def zip_test(self) -> (bool, str):
        """
        Возвращает результат тестирования архива
        """
        ok = True
        result = ''

        try:
            zip_file = zipfile.ZipFile(self.__full_path, 'r')
        except zipfile.BadZipfile:
            ok = False
            result = 'Это не zip-файл!'
            return ok, result

        try:
            result = zip_file.testzip()
        except Exception:
            print('Ошибка выполнения тестирования архива. Аварийный выход.')
            ok = False

        if result == None:
            result = '\33[32mок!\33[37mТест успешно пройден.'
        else:
            ok = False

        return ok, result

    def delete_from_disk(self) -> (bool, str):
        """
        Удаляет файл с диска средствами ОС,
        пишет об этом сообщение в консоль
        """
        try:
            os.remove(self.__full_path)
            print('Файл удален: {}'.format(self.__name))
        except Exception:
            self.__out('Ошибка при удалении файла {}'.format(self.__name),
                          color='red')
