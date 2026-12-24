import data
from utility import *
from main_menu import main_menu, world_creator
from objects import World, Car_Wreck
from game import play
from utility_functions import load_game_ui

if __name__ == "__main__":
    select = main_menu()

    if select == "n":
        width, height = world_creator()
        gen_world = World(width, height)
        gen_world.get_tile(0, 0).discovered = True
        gen_world.get_tile(0, 0).structures.append(Car_Wreck("Your Truck", data.car_loot, 30))
        gen_world.get_tile(0, 0).resources["Clay"] = 2
        gen_world.get_tile(0, 0).explored = True  
        play(gen_world)

    elif select == "s":
        loaded = load_game_ui()

        if loaded:
            play(loaded["world"], loaded["player"], loaded["day"], loaded["travel_range"])
        
        cprint("No valid save!")
        cput()