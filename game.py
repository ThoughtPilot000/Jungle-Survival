#IMPORTS
from objects import Player, World
from utility import *
from utility_functions import *
from recipes import craft_menu, recipes
from main_menu import main_menu

#VARIABLES

def play(gen_world, player=Player(10, 5, 3, 0, 0, 0), sday=1, srange=1):

    global Player, world, day, range

    Player = player
    world = gen_world
    day = sday
    entities = []
    range = srange

    while True:
        clear()
        cprint([
            "",
            f"DAYS: {day}",
            "",
            "STATS",
            "",
            f"Health {Player.health}",
            f"Stamina {Player.max_endurance}/{Player.endurance}",
            f"Position {Player.position[0] + 1}|{Player.position[1] + 1}"
        ])
        cprint([
            "",
            "ACTIONS",
            "",
            "(1)Rest : (2) Map : (3) List Content of Current Tile : (4) Collect Jungle Resources",
            "",
            "Player Actions",
            "(e) Open Inventory : (t) Tools : (c) Craft Menu",
            "",
            "Game Options",
            "(q)Quit Game : (s) Save Game : (l) Load Game",
            "",
        ])
        select = cput("Input: ")
        clear()
        if select == "1":
            if confirmation_window("sleep"):
                x, y = Player.position
                total_result, events = Player.sleep(day, world.get_tile(x, y))
                narrator(total_result, events, "recovered", "endurance")
                day += 1
                run_machines(world)
        elif select == "2":
            print_map(world, Player)
            chosen_tile = choose_tile(world)
            if chosen_tile == "QUIT":
                continue
            tile_overview(chosen_tile, Player, range)
        elif select == "3":
            if list_tile_content(world.get_tile(Player.position[0], Player.position[1]), Player):
                break
        elif select == "4":
            if endurance_check(Player):
                collect_jungle_resources(Player)
        elif select == "c":
            if endurance_check(Player):
                crafting_menu(craft_menu, world.get_tile(Player.position[0], Player.position[1]), player, recipes)
        elif select == "t":
            toolbar(Player)
        elif select == "87":
            debug_menu(Player)
        elif select == "e":
            open_inventory(Player.inventory, "Player Inventory", Player, world)
        elif select == "q":
            if confirmation_window("quit the game"):
                break
        elif select == "s":
            saving_game_ui(Player, world, day, range)
        elif select == "l":
            loaded = load_game_ui()

            if loaded is None:
                continue
            
            day = loaded["day"]
            range = loaded["travel_range"]
            Player = loaded["player"]
            world = loaded["world"]

            cprint("Game loaded.")
            cput()