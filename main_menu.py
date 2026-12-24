from update import changelog
from utility import *

def main_menu():
    while True:
        clear()
        cprint([
            "JUNGLE SURVIVAL",
            "The Remake",
            "",
            "",
            "(n)New Game",
            "(s)Saved Games",
            "(c)Changelog",
            "(q)Quit",
        ])
        select = cput(":").lower()

        if select == "n" or select == "s": #Extrafile Function Check
            return select
        elif select == "c": #Changelog
            clear()
            for change, description in changelog.items():
                cprint(f"{change} : {description}")
            cput("")
        elif select == "q":
            clear()
            break
        else:
            continue

def world_creator():
    width = 20
    height = 20
    while True:
        clear()
        cprint([
            "WORLD CREATION",
            "",
            "",
            f"World Width: {width}",
            f"World Height: {height}",
            "",
            "Options",
            "1. Create World",
            "2. Change Width",
            "3. Change Height"
            ])

        selection = cput(": ")

        clear()
        if selection == "1":
            return width, height
        elif selection == "2":
            try:
                width = int(cput("New Width: "))
            except ValueError:
                clear()
                cprint("Input must be a number!")
                cput()
        elif selection == "3":
            try:
                height = int(cput("New Height: "))
            except ValueError:
                clear()
                cprint("Input must be a number!")
                cput()
        else:
            clear()
            cprint("Invalid Input!")
            cput()

