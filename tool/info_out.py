'''
Module contents info out function.
'''


def info_out(info: dict) -> None:
    if not isinstance(info, dict):
        return
    print(info)
