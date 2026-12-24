import shutil
import os

#CENTER PRINT/INPUT

width = shutil.get_terminal_size().columns

def cprint(text):
    if type(text) == str:
        print(text.center(width))
    elif type(text) == list:
        for line in text:
            print(line.center(width))

def cput(text=""):
    return input(text.center(width))

#CLEAR

def clear():
    os.system("cls" if os.name == "nt" else "clear")

#Inventory Check

def inventory_check(group, inventory, amount=1):
    for pitem in group:
        for item in inventory.items:
            if pitem == item and inventory.items[item] >= amount:
                return item

    return False

#Formatting

def dict_to_list(dict):
    list = []

    for element in dict:
        list.append(f"{dict[element]}x {element}")

    return list