"""
Default settings module for ring tool
"""
import parser as args_parser

# !!! разделить на settings core|tool
# Default config settings
config_defaults = [
    # Ring (folder of buckup files)
    ('ring', 'name', 'Ring archive folder'),
    ('ring', 'dir', '/mnt/ring/'),
    ('ring', 'prefix', ''),
    ('ring', 'count', '30'),
    ('ring', 'age', '180'),
    ('ring', 'space', '200'),
    ('ring', 'type', 'count'),
    ('ring', 'show_excluded', 'no'),

    ('report', 'send_to_admin', 'no'),
    ('report', 'create_bitrix24_task', 'no'),
    ('report', 'admin_email', ''),
    ('report', 'send_to_user', 'no'),
    ('report', 'user_email', ''),
    ('report', 'logging', 'no'),
    ('report', 'log-file', 'ring.log'),

    ('bitrix24', 'web_hook', ''),

    ('smtp_server', 'hostname', ''),
    ('smtp_server', 'port', '465'),
    ('smtp_server', 'use_ssl', 'yes'),
    ('smtp_server', 'login', ''),
    ('smtp_server', 'password', ''),
    ('smtp_server', 'from_address', ''),

    ('show', 'show_last', '15'),
    ('show', 'green_min', '-5'),
    ('show', 'green_max', '5'),
    ('show', 'red_min', '-20'),
    ('show', 'red_max', '20'),
    ('show', 'green_age', '7'),

    ('remote_source', 'type', 'none'),
    ('remote_source', 'net_path', ''),
    ('remote_source', 'user', ''),
    ('remote_source', 'password', ''),
    ('remote_source', 'smb_version', '2.0'),

    # ('remote_ring', 'type', 'none'),
    # ('remote_ring', 'net_path', ''),
    # ('remote_ring', 'user', ''),
    # ('remote_ring', 'password', ''),
    # ('remote_ring', 'smb_version', '2.0'),

    ('archive', 'exclude_file_names', ''),
    ('archive', 'deflated', 'yes'),
    ('archive', 'compression_level', '9'),
    ('archive', 'date_format', 'YYYY-MM-DD_WW_hh:mm:ss'),

    ('source', 'dir', ''),
    #('source', 'mode', 'copy'),
    ('source', 'only_today_files', 'no'),
]


# !!! вынести из этого модуля
def set_config(config: object) -> None:
    parser = args_parser.parser

    def load_default_settings():
        """
        load defaults settings
        """
        fill_defaults(config)

        additional_settings = [
            # [run] section
            ('run', 'period', 'no'),              # OLD. Режим period: yes|no
            ('run', 'mode', 'none'),              # Run mode
            ('run', 'file_number', '0'),          # Номер файла (аргумент режимов)
            # !!! эти умолчания вынести в отдельный файл, а может и выже по
            # строкам умолчания - тоже...
            ('run', 'config_file', '/etc/ring-brs/tool/default'),    # файл конфигурации по-умолчанию
            ('run', 'export_config_file', '/etc/ring-brs/tool/exp_default'),  # файл экспорта конфигурации
            ('run', 'print_all_settings', 'no'),  # Флаг "Печатать все настройки"
        ]
        for section, setting, value in additional_settings:
            config.set(section, setting, value)

    def load_settings_from_file():
        """
        load settings from config file
        """
        config_file = config.run.config_file
        if  parser.parse_args().config_file:
            config_file = parser.parse_args().config_file

        if config.load_file(config_file) == False:
           exit()

    def load_settings_from_args():
        """
        load settings from parsed args
        """
        # set test mode and file number if use in command line
        test_file_number = getattr(parser.parse_args(), 'test_file_number', None)
        if test_file_number != None:
            config.set('run', 'mode', 'test')
            config.set('run', 'file_number', test_file_number)

        # set show mode and count of show last files if use in command line
        show_last = getattr(parser.parse_args(), 'show_last', None)
        if show_last != None:
            config.set('run', 'mode', 'show')
            if show_last != 0:  # if exist argument after 'show' in command line
                config.set('show', 'show_last', show_last)

        # set kill mode and file number if use in command line
        kill_file_number = getattr(parser.parse_args(), 'kill_file_number', None)
        if kill_file_number != None:
            config.set('run', 'mode', 'kill')
            config.set('run', 'file_number', kill_file_number)

        # set content mode and file number if use in command line
        restore_file_number = getattr(parser.parse_args(), 'restore_file_number',
                                      None)
        if restore_file_number != None:
            config.set('run', 'mode', 'restore')
            config.set('run', 'file_number', restore_file_number)

        # set content mode and file number if use in command line
        content_file_number = getattr(parser.parse_args(), 'content_file_number',
                                      None)
        if content_file_number != None:
            config.set('run', 'mode', 'content')
            config.set('run', 'file_number', content_file_number)

        # set period mode and start file number if use in command line
        period_file_number = getattr(parser.parse_args(), 'period_file_number',
                                    None)
        if period_file_number != None:
            config.set('run', 'mode', 'period')
            config.set('run', 'file_number', period_file_number)

        # set archive mode and start file number if use in command line
        archive_file_number = getattr(parser.parse_args(), 'archive_file_number',
                                    None)
        if archive_file_number != None:
            config.set('run', 'mode', 'archive')
            config.set('run', 'file_number', archive_file_number)

        # set cut mode and start file number if use in command line
        cut_file_number = getattr(parser.parse_args(), 'cut_file_number',
                                    None)
        if cut_file_number != None:
            config.set('run', 'mode', 'cut')
            config.set('run', 'file_number', cut_file_number)

        # set cut-bad mode and start file number if use in command line
        cutbad_file_number = getattr(parser.parse_args(), 'cutbad_file_number',
                                    None)
        if cutbad_file_number != None:
            config.set('run', 'mode', 'cut-bad')
            config.set('run', 'file_number', cutbad_file_number)

        # set 'print_all_settings'
        if parser.parse_args().settings:
            config.set('run', 'print_all_settings', 'yes')

        # Set 'config_file'
        config_file = parser.parse_args().config_file
        if config_file != '':
            config.set('run', 'config_file', config_file)

        # Set 'export_config_file'
        export_config_file = parser.parse_args().export_config_file
        if export_config_file != '':
            config.set('run', 'export_config_file', export_config_file)

    load_default_settings()
    load_settings_from_file()
    load_settings_from_args()


# !!! вынести из этого модуля
def fill_defaults(config: object) -> None:
    for section, parameter, value in config_defaults:
        config.set(section, parameter, value)


# !!! вынести из этого модуля
def fix_config(config: object, out :object=print) -> None:
    # Фиксим: последний символ в пути к папке, должен быть '/'
    ring_dir = config.get('ring', 'dir')
    if ring_dir[-1] != '/' and ring_dir != '':
        ring_dir = ring_dir + '/'
        config.set('ring', 'dir', ring_dir)

    # Фиксим: последний символ в пути к папке, должен быть '/'
    source_dir = config.get('source', 'dir')
    if source_dir != '':
        if source_dir[-1] != '/':
            source_dir = source_dir + '/'
            config.set('source', 'dir', source_dir)

    # Фиксим "показывать последние ... файлов": число должно быть положительным
    show_last = int(config.get('show', 'show_last'))
    if show_last < 0:
        show_last = 10
        config.set('show', 'show_last', show_last)

    # делаем нижний регистр принудительно
    config.set('ring', 'show_excluded',
               config.get('ring', 'show_excluded').lower())

    # Если есть список source_dirs, но нет параметра [source] dir
    try:
        source_dirs_dict = {}
        source_dirs_dict = config.get_section_dict('source_dirs')
        source_dir = config.get('source', 'dir')
        if source_dirs_dict != {} and \
                source_dir == '':
            msg = ('Указан список source_dirs, но не указан параметр dir ' +
                   'в секции source. Это может привести к неверным именам ' +
                   'внутри архива. Продолжение работы невозможно!')
            out(msg, True)
    except:
        # except может быть, если нет параметров в секции source_dirs
        pass
