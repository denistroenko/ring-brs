# letter = HtmlLetter()                                   # letter object
# email_sender = EmailSender()                            # email_sender object


# def configure_sender(sender: object) -> None:
    # """
    # Эта функция начально конфигурирует объект email_sender
    # из настроек глобальной конфигурации
    # """
    # host = config.get('smtp_server', 'hostname')
    # port = int(config.get('smtp_server', 'port'))
    # login = config.get('smtp_server', 'login')
    # password = config.get('smtp_server', 'password')
    # from_addr = config.get('smtp_server', 'from_address')

    # use_ssl = False
    # if config.get('smtp_server', 'use_ssl') == 'yes':
        # use_ssl = True

    # email_sender.configure(smtp_hostname=host,
                           # login=login,
                           # password=password,
                           # from_address=from_addr,
                           # use_ssl=use_ssl,
                           # port=port,
                           # )

# def configure_letter_head():
    # """
    # Изначальное заполнение шапки письма (объект letter). Добавляются в шапку
    # стандартные данные о системе, версии ring и имени файла конфигурации
    # """
    # uname = os.uname()
    # hostname = socket.gethostname()

    # letter.append(text='System',
                  # tag_type='h3',
                  # color='gray',
                  # )

    # letter.append(text=str(uname).replace('#', ''),
                  # color = 'gray',
                  # )

    # letter.append(text='hostname: {}'.format(hostname),
                  # color = 'gray',
                  # )

    # letter.append()

    # letter.append(text='Ring tool',
                  # tag_type='h3',
                  # color = 'gray',
                  # )

    # letter.append(text='Version: {}'.format(__version__),
                  # color = 'gray',
                  # )

    # letter.append(text='Folder: {}'.format(APP_DIR),
                  # color = 'gray',
                  # )

    # letter.append(text='Config file: {}'.format(config.run.config_file),
                  # color = 'gray',
                  # )

    # letter.append()

    # letter.append(text='Report',
                  # tag_type='h3',
                  # )

# def send_emails(subject: str = ''):
    # global config
    # global letter
    # global console

    # # Флаг режим 'period'
    # is_period_mode = False
    # if config.get('run', 'period') == 'yes':
        # is_period_mode = True

    # # Флаг "Отправлять админу"
    # is_send_email_to_admin = False
    # # Ставим флаг "Отправлять админу", если это в настройках
    # # ИЛИ если не пустая переданная "тема письма"
    # if config.get('report', 'send_to_admin') == 'yes':
        # is_send_email_to_admin = True
    # if subject != '':
        # is_send_email_to_admin = True
        # is_period_mode = True  # Здесь ставим принудительно True, чтобы
                               # # логика отработала тоже принудительно в
                               # # части отправления письма админу (строка 347)

    # # Флаг "Отправлять пользователю"
    # is_send_email_to_user = False
    # if config.get('report', 'send_to_user') == 'yes':
        # is_send_email_to_user = True

    # # Если тема не передана, т.е. == "", то заменить на стандартную
    # if subject =='':
        # subject = 'Normal report from "Ring tool"'

    # admin_email_address = config.get('report', 'admin_email')

    # if is_period_mode and is_send_email_to_admin:
        # # Отправляем в Битрикс24
        # if config.get('report', 'create_bitrix24_task').lower() == 'yes':
            # def cleanhtml(raw_html):
                # # cleanr = re.compile('<.*?>')
                # cleanr = re.compile('<.*?>')
                # cleantext = re.sub(cleanr, '', raw_html)
                # return cleantext

            # WEB_HOOK = config.get('bitrix24', 'web_hook')
            # descriprion_bx24 = letter.get_letter()
            # descriprion_bx24 = cleanhtml(descriprion_bx24)
            # try:
                # from bitrix24 import Bitrix24
                # from bitrix24 import BitrixError
                # print()
                # console.print(
                    # 'Ставлю задачу администратору в Битрикс24...',
                    # end =' ',
                    # effect = '6',
                    # flush = True,
                # )
                # bx24 = Bitrix24(WEB_HOOK)
                # bx24.callMethod('tasks.task.add',
                                # fields={'TITLE': subject, 'RESPONSIBLE_ID': 1,
                                        # 'DESCRIPTION': descriprion_bx24})
                # console.print(
                    # 'ok',
                    # color = 'green'
                # )
            # except Exception as message:
                # print_error(
                    # 'Ошибка при работе с Битрикс24: {}.'.format(message),
                    # False,
                # )
                # letter.append('')
                # letter.append('Ошибка постановки задачи в Битрикс24!',
                              # weight = 600, color = 'red')
        # # Отправляем email
        # try:
            # print()
            # console.print(
                # 'Отправляю письмо администратору ({})...'.format(
                # admin_email_address),
                # end = ' ',
                # flush=True,
            # )
            # email_sender.send_email(admin_email_address,
                                # subject, letter.get_letter(), True)
            # console.print('ok', color = 'green')
        # except:
            # print_error('Ошибка! Проверьте ' +\
                        # 'секцию smtp_server в файле конфигурации.',
                        # False)
        # # END TEST
