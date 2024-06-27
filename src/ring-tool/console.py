'''
Module content classes for console.
'''
import sys

# ОБРАБОТАТЬ ТАКОЕ ИСКЛЮЧЕНИЕ
# try:
    # print('+ {}'.format(file_print),
            # end=' ',
            # flush=True,
            # )
# except UnicodeEncodeError:
    # print('ОШИБКА КОДИРОВКИ',
            # end=' ',
            # flush=True,
            # )


class Console:
    '''
    Class Console - abstract terminal console.
    '''
    def __init__(self):
        self.__args_list = sys.argv[1:]  # all args from command lite

    def get_args(self, original_sys_argv: bool=False) -> list:
        # return original argv list
        if original_sys_argv:
            return self.__args_list

        result = []
        for arg in self.__args_list:
            # append -- args
            if arg[0:2] == '--':
                result.append('--{}'.format(arg[2:]))
            # append - args
            elif arg[0:1] == '-':
                for liter in arg[1:]:
                    result.append('-{}'.format(liter))
            # append other args
            else:
                result.append(arg)

        return result

### ### ### ring-br-system REFACTORED ### ### ###

    def print_title(self,
                    title: list,
                    border_symbol: str="#",
                    width: int=40,
                    space_before: bool=True,
                    space_after: bool=True,
                    ) -> None:

        if type(title) != list:
            title = [str(title), ]

        if len(border_symbol) * (width // len(border_symbol)) != width:
            width = len(border_symbol) * (width // len(border_symbol))

        if space_before:
            print()

        print(border_symbol * (width // len(border_symbol)))
        for string in title:
            half1 = width // 2 - len(string) // 2 - len(border_symbol)
            half2 = width - (half1 + len(string)) - len(border_symbol) * 2
            print(border_symbol +
                ' ' * half1 +
                string +
                ' ' * half2 +
                border_symbol)
        print(border_symbol * (width // len(border_symbol)))

        if space_after:
            print()

    def clear_screen(self):
        os.system('clear')

    def print(self,
              msg: str = '',
              color: str = 'white',
              bg_color: str = 'black',
              effect: str = '0',
              sep=' ',
              end: str = '\n',
              flush: bool = False,
              ):

        colors = {'black': '\033[30m',
                  'red': '\033[31m',
                  'green': '\033[32m',
                  'yellow': '\033[33m',
                  'blue': '\033[34m',
                  'purple': '\033[35m',
                  'turquoise': '\033[36m',
                  'white': '\033[37m',
                  '0': '\033[30m',
                  '1': '\033[31m',
                  '2': '\033[32m',
                  '3': '\033[33m',
                  '4': '\033[34m',
                  '5': '\033[35m',
                  '6': '\033[36m',
                  '7': '\033[37m',
                  }

        bg_colors = {'black': '\033[40m',
                     'red': '\033[41m',
                     'green': '\033[42m',
                     'yellow': '\033[43m',
                     'blue': '\033[44m',
                     'purple': '\033[45m',
                     'turquoise': '\033[46m',
                     'white': '\033[47m',
                     '0': '\033[40m',
                     '1': '\033[41m',
                     '2': '\033[42m',
                     '3': '\033[43m',
                     '4': '\033[44m',
                     '5': '\033[45m',
                     '6': '\033[46m',
                     '7': '\033[47m',
                     }

        effects = {'0': '\033[0m',
                   '1': '\033[1m',
                   '2': '\033[2m',
                   '3': '\033[3m',
                   '4': '\033[4m',
                   '5': '\033[5m',
                   '6': '\033[6m',
                   '7': '\033[7m',
                   }

        default_colors = '\033[0m\033[37m\033[40m'

        if not color in colors:
            color = 'white'
        if not bg_color in colors:
            bg_color = 'black'
        if not effect in effects:
            effect = '0'

        print(f'{effects[effect]}{colors[color]}{bg_colors[bg_color]}{msg}{default_colors}',
              flush=flush,
              sep=sep,
              end=end,
              )

    def print_progress_bar(self,
                           percents: int,
                           width: int=50,
                           fill_symbol: str='*',
                           msg: str='',
                           used_color: str='white',
                           used_bg_color: str='red',
                           avaiable_color: str='white',
                           avaiable_bg_color: str='green',
                           ):
        used = int(width * (percents / 100))
        avaiable = width - used

        symbols_line = msg[:width + 1]
        symbols_line = symbols_line + fill_symbol * (width - len(symbols_line))


        used_symbols_line = symbols_line[:used + 1]
        avaiable_symbols_line = symbols_line[used + 1:]

        for symbol in used_symbols_line:
            self.print(msg=symbol,
                        color=used_color,
                        bg_color=used_bg_color,
                        end='',
                        effect='1',
                        )
        for symbol in avaiable_symbols_line:
            self.print(msg=symbol,
                        color=avaiable_color,
                        bg_color=avaiable_bg_color,
                        end='',
                        effect='1',
                        )
