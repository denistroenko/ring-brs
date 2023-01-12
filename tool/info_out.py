'''
Module contents defs for info formatted out in terminal.
'''
from console import Console

# Global
console = Console()     # console object


def info_out(info: dict) -> None:
    '''
    def for formatted out in terminal.
    '''
    if not isinstance(info, dict):
        return

    # list keys for purple color out
    purple_words = ['folder',
                    ]
    # list keys for green color out
    green_words = ['file compression',
                    ]

    # formatted out in terminal (use console.print)
    for key in info:
        # purple words
        if key in purple_words:
            console.print(
                    info[key], color='purple', sep='', end=' ', flush=True)
        # green words
        elif key in green_words:
            console.print(
                    info[key], color='green', sep='', end=' ', flush=True)
        # white words
        else:
            console.print(
                    info[key], color='white', sep='', end=' ', flush=True)
    console.print()
