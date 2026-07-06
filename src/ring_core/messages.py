"""
Module contents standard ring messages.
"""


BAD_COUNT = 'Указано неверное количество файлов (должно быть >= 0)!'
BAD_AGE = 'Указан неверный возраст файлов (должен быть >= 0)!'
BAD_SPACE = 'Указан неверный совокупный объем файлов (должен быть >= 0)!'
ERROR_DELETING_FILE = 'Ошибка при удалении файла {}! ({})'
ERROR_ZIP_CRC = 'zip-файл поврежден ({})!'
ERROR_ZIP_FORMAT = 'Ошибка формата zip-файла!'
ERROR_ZIP_TESTING = 'Ошибка тестирования zip-архива!'
ERROR_BACKUP_CREATING = 'Ошибка создания backup-файла! ({})'
FILE_NOT_EXIST = 'Файл не найден (index = {})!'
ZIP_TEST_COMPLETED = 'Тест архива успешно пройден.'

DELETING_FILE = 'Удаляется файл '
TESTING_FILE = 'Тестируется файл '

CREATING_BACKUP_FILE = 'Создается backup-файл '
NEW_BACKUP_TOTAL = 'ИТОГО: '
NEW_BACKUP_TOTAL_FILES = '{} файлов | '
NEW_BACKUP_TOTAL_RATIO = '{}%'
NEW_BACKUP_ADDED = 'Добавлен: '

BACKUP_EMPTY_AND_DELETING = 'Backup не содержит файлов и будет удален.'
FILE_NOT_FOUND_ON_DISK = 'Файл не найден'
CRITICAL_ERROR = 'Критическая ошибка'
