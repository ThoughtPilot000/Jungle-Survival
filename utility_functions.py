from utility import *
import time
from data import inventory_options, inventory_management, tile_options, supplies, debug_options, tile_content_options, car_options, resource_options, resource_deposits_hard, resource_deposits_soft, tool_options, jungle_resources, jungle_resources_hard, deposit_unlock_distance, saving_options, buildable_options, machine_options, truck_options, truck_repair_requirements
import random
import pickle
from pathlib import Path
game_folder = Path(__file__).resolve().parent
SAVES_FOLDER = game_folder / "saves"
SAVES_FOLDER.mkdir(exist_ok=True)

def confirmation_window(to_confirm, cost=None):
    cprint(f"Are you sure you want to {to_confirm}?\n")
    if cost != None:
        cprint(f"It will cost you:")
        cprint(cost)
    
    select = cput("Y/N : ").lower()

    if select == "y":
        return True
        clear()

def endurance_check(player):
    if player.endurance <= 0:
        cprint("You are too tired for this!")
        cput()
        return False
    return True

def choose_from_list(options, prompt="Select an option"):
    for index, option in enumerate(options, start=1):
        cprint(f"{index}. {option}")

    while True:
        choice = cput(f"{prompt}: ")

        if choice.isdigit():
            number = int(choice)

            if 1 <= number <= len(options):
                return options[number - 1]
                clear()
        elif choice == "q":
            return "QUIT"

        break

def choose_from_object_list(options, prompt="Select an option", direct_return_mode=False):
    for index, option in enumerate(options, start=1):
        if hasattr(option, "name"):
            cprint(f"{index}. {option.name}")
        else:
            cprint(f"{index}. {option}")

    while True:
        choice = cput(f"{prompt}: ")

        if choice.isdigit():
            number = int(choice)

            if 1 <= number <= len(options):
                if direct_return_mode:
                    return options[number - 1]
                return number - 1
                clear()
        elif choice == "q":
            return "QUIT"
            
        break

def get_item_name(item):
    if hasattr(item, "name"):
        return item.name

    return item

def choose_from_dict(options, prompt="Select an option"):
    keys = list(options.keys())

    for index, key in enumerate(keys, start=1):
        name = get_item_name(key)
        cprint(f"{index}. {name} ({options[key]})")

    while True:
        choice = cput(f"{prompt}: ")

        if choice.isdigit():
            number = int(choice)

            if 1 <= number <= len(keys):
                return keys[number - 1]

        elif choice.lower() == "q":
            return "QUIT"

        cprint("Invalid choice.")

def narrator(total_result, events, verb, noun):
    time.sleep(2.5)
    for event in events:
        cprint(event)
        time.sleep(1)
    
    cprint([
        "\n",
        f"You {verb} {total_result} {noun}!"
    ])

    cput("")

def tile_in_range(position1, position2, range):
    x1, y1 = position1
    x2, y2 = position2

    distance = abs(x1 - x2) + abs(y1 - y2)

    return distance <= range

def debug_menu(player):
    while True:
        select = choose_from_list(debug_options)
        if select == "Add Items":
            clear()
            player.inventory.add(cput("Item: "), int(cput("Amount: ")))
        elif select == "Restore Stamina":
            clear()
            player.endurance = player.max_endurance
        elif select == "Set Max Stamina":
            clear()
            player.max_endurance = int(cput("New Max Stamina: "))
        elif select == "Teleport":
            clear()
            player.position = (int(cput("X: ")), int(cput("Y: ")))
        elif select == "Close":
            clear()
            break

def choose_inventory(inventories, names, width=25):
    rows = max(len(inventory.items) for inventory in inventories)

    header = ""

    for index, name in enumerate(names, start=1):
        header += f"{index}. {name}".ljust(width)

    cprint(header)

    for row in range(rows):
        line = ""

        for inventory in inventories:
            items = list(inventory.items.items())

            if row < len(items):
                item, amount = items[row]
                text = f"{item} ({amount})"
            else:
                text = ""

            line += text.ljust(width)

        cprint(line)

    while True:
        choice = cput("Select an inventory: ")

        if choice.isdigit():
            number = int(choice)

            if 1 <= number <= len(inventories):
                return number - 1
        elif choice == "q":
            return "QUIT"
            if final:
                break

        cprint("Invalid choice.")

def open_inventory(inventory, name, player, world):
    while True:
        clear()
        cprint(name + " (Q to exit)")
        sitem = choose_from_dict(inventory.items)
        if sitem == "QUIT":
            break
        if hasattr(sitem, "name"):
            smanagement = choose_from_list(["Use"] + inventory_options)
        else:
            smanagement = choose_from_list(inventory_options)
        if smanagement == "Remove":
            amount = 0
            try:
                amount = int(cput("Amount: "))
                if amount > inventory.items[sitem]:
                    cprint("Not enough items in inventory")
                    continue
            except ValueError:
                cprint("Input must be a number!")
                continue
            if type(amount) == int:
                inventory.remove(sitem, amount)
            else:
                cprint("Invalid Input")
        elif smanagement == "Cancel":
            break
        elif smanagement == "Use":
            sitem.use(player, world)
            inventory.remove(sitem)
        else:
            cprint("Invalid Input")

def transfer_inventory(available_inventories, available_names):

    select = -1
    sinv = -1
    sitem = -1
    amount = 0

    while True:
        clear()
        sinv = choose_inventory(available_inventories, available_names)
        if sinv == "QUIT":
            break
        clear()
        select = choose_from_list(inventory_management)
        if select == "Transfer from":
            clear()
            sitem = choose_from_dict(available_inventories[sinv].items)
            try:
                amount = int(cput("Amount: "))
            except ValueError:
                cprint("Must be a number!")
                continue

            if amount > available_inventories[sinv].items[sitem]:
                cprint("Not enough items in inventory")
                continue
            
            cprint([
                f"{amount}x {sitem} SELECTED",
                ""
            ])
            target = choose_inventory(available_inventories, available_names)

            if available_inventories[target] == available_inventories[sinv]:
                cprint("Must be other inventory than itself!")
                continue
            
            clear()
            if available_inventories[sinv].transfer(available_inventories[target], sitem, amount) == False:
                cprint("Transfer Failed!")
            cput()

        elif select == "Cancel":
            clear()
            continue

def print_map(world, player=None):
    if player is None:
        player_position = (0, 0)
    else:
        player_position = player.position

    for y in range(world.height - 1, -1, -1):
        row = ""

        for x in range(world.width):
            tile = world.get_tile(x, y)

            if (x, y) == player_position:
                symbol = f"P{x + 1},{y + 1}P"
            elif tile.marked:
                symbol = f"X{x + 1},{y + 1}X"
            elif tile.discovered:
                symbol = f"({x + 1},{y + 1})"
            else:
                symbol = f"[{x + 1},{y + 1}]"

            row += symbol

        cprint(row)

def choose_tile(world):
    while True:
        x_input = cput("X: ")
        if x_input == "q" or x_input == "Q":
            return "QUIT"
        y_input = cput("Y: ")
        if y_input == "q" or y_input == "Q":
            return "QUIT"

        if not x_input.isdigit() or not y_input.isdigit():
            cprint("Coordinates must be numbers.")
            continue

        x = int(x_input) - 1
        y = int(y_input) - 1

        if not world.in_bounds(x, y):
            cprint("Coordinates are outside the map.")
            continue

        return world.get_tile(x, y)

def tile_overview(tile, player, range):
    px, py = player.position
    in_range = tile_in_range((tile.x, tile.y), (px, py), range)
    while True:
        clear()
        cprint([
            "TILE OVERVIEW",
            f"{tile.x + 1}|{tile.y + 1}",
            "",
            f"Discovered: {tile.discovered}",
            f"In Range: {in_range}",
            "",
            "",
            "OPTIONS"
        ])

        select = choose_from_list(tile_options)

        if select == "Explore":
            if tile.explored:
                clear()
                cprint("Tile already explored!")
                cput()
                break
            if not px == tile.x or not py == tile.y:
                clear()
                cprint("Must be at tile to explore it!")
                cput()
                break
            if confirmation_window("explore the jungle", "1x Supply Resource"):
                if endurance_check(player):
                    item2remove = inventory_check(supplies, player.inventory)
                    if item2remove:
                        player.inventory.remove(item2remove, 1)
                        tile.explore(player.position)
                    else:
                        clear()
                        cprint("Not enough supplies!")
                        cput()
                        break
        elif select == "Travel to":
            if in_range:
                if confirmation_window(f"travel to {tile.x}|{tile.y}", "2x Stamina"):
                    if player.endurance < 2:
                        clear()
                        cprint("Not enough Stamina")
                        cput()
                        break
                    player.position = (tile.x, tile.y)
                    tile.discovered = True
                    player.endurance -= 2
                    break
            else:
                clear()
                cprint("OUT OF RANGE")
                cput()
        elif select == "Display Content":
            clear()
            if tile.resources:
                for resource in tile.resources:
                    cprint(f"{resource} - Level: {tile.resources[resource]}")
            cput()
        elif select == "Mark":
            if tile.marked:
                tile.marked = False
            else:
                tile.marked = True
        elif select == "Close":
            break

def list_tile_content(tile, Player):
    while True:
        clear()
        cprint([
            "TILE CONTENT",
            "",
            "",
            "Resource Deposits"
            "",
        ])

        if tile.resources:
            for resource in tile.resources:
                cprint(f"{resource} - Level: {tile.resources[resource]}")

        cprint([
            "",
            "Structures",
            "",
        ])

        if tile.structures:
            for structure in tile.structures:
                cprint(f"{structure.name}")

        cprint("")

        cprint([
            "",
            "Placeables",
            ""
        ])

        if tile.buildings:
            for building in tile.buildings:
                cprint(f"{building.name}")

        if tile.machines:
            cprint([
                "--Machines--",
            ])
        if tile.machines:
            for machine in tile.machines:
                cprint(f"{machine.name}")

        cprint([
            "",
            "OPTIONS"
        ])

        select = choose_from_list(tile_content_options)

        if select == "Resources":
            clear()
            select = choose_from_dict(tile.resources)
            
            if select == "QUIT":
                break
            selected_ore = select
            clear()
            cprint([
                f"Resource Deposit: {selected_ore}",
                "",
                "",
                "Options"
            ])

            select = choose_from_list(resource_options)
            clear()
            if select == "Mine":
                if endurance_check(Player):
                    if selected_ore in resource_deposits_soft:
                        Player.tools["Soft"].mine(selected_ore, Player)
                    elif selected_ore in resource_deposits_hard:
                        Player.tools["Hard"].mine(selected_ore, Player)
            elif select == "Close":
                break
        elif select == "Structures":
            clear()
            select = choose_from_object_list(tile.structures)

            if type(select) != int:
                continue
            
            selected_structure = tile.structures[select]
            clear()
            cprint([
                f"Structure: {selected_structure.name}",
                "",
                "",
                "Options",
            ])

            if selected_structure.name == "Your Truck":
                select = choose_from_list(truck_options)
            else:
                select = choose_from_list(car_options)

            clear()

            if select == "Open Inventory":
                transfer_inventory(
                    [Player.inventory, selected_structure.loot],
                    ["Your Inventory", selected_structure.name]
                )

            elif select == "Repair Truck":
                if confirmation_window(
                        "repair Your Truck",
                        dict_to_list(truck_repair_requirements)
                    ):
                    if Player.inventory.has_materials(truck_repair_requirements):
                        for material in truck_repair_requirements:
                            Player.inventory.remove(
                                material,
                                truck_repair_requirements[material]
                            )

                        clear()
                        cprint("You drive off into the wild, never to return!")
                        time.sleep(2)
                        cprint("VICTORY")
                        cput()

                        return True
                    else:
                        clear()
                        cprint("You do not have enough materials to repair the truck!")
                        cput()

            elif select == "Remove":
                tile.structures.remove(selected_structure)

            elif select == "Close":
                break
        
        elif select == "Buildings":
            clear()
            select = choose_from_object_list(tile.buildings)

            if type(select) != int:
                continue

            selected_building = tile.buildings[select]
            clear()
            cprint([
                f"Building : {selected_building.name}",
                "",
            ])

            if selected_building.type == "Crafter":
                if selected_building.fuel:
                    cprint([
                        f"Fuel: {selected_building.rem_fuel}"
                    ])

            cprint([
                "",
                "Options"
            ])

            if selected_building.type == "Crafter":
                if selected_building.fuel:
                    select = choose_from_list(["Refuel"] + buildable_options)
                else:
                    select = choose_from_list(buildable_options)
            else:
                select = choose_from_list(buildable_options)
            clear()
            if select == "Interact":
                selected_building.interact(Player, tile)
            elif select == "Refuel":
                selected_building.add_fuel(Player)
            elif select == "Remove":
                selected_building.remove(Player, tile)
                tile.structures.remove(selected_structure)
            elif select == "Close":
                break
        
        elif select == "Machines":
            clear()
            select = choose_from_object_list(tile.machines)

            if type(select) != int:
                continue

            selected_machine = tile.machines[select]
            clear()
            cprint([
                f"Machine : {selected_machine.name}",
                "",
                "",
                "Options"
            ])
            
            if selected_machine.roundly:
                select = choose_from_list(machine_options)
            else:
                select = choose_from_list(["Use"] + machine_options)
            if select == "Open Inventory":
                selected_machine.open_inventory(Player)
            elif select == "Use":
                pass
            elif select == "Remove":
                selected_machine.remove(Player, tile)
            elif select == "Close":
                break

        elif select == "Close":
            break
        else:
            cprint("Invalid Input")

def inspect_tool(tool):
    clear()
    cprint([
        f"Tool Specs: {tool.tool_type}",
        "",
        f"Uses Left: {tool.uses} left",
        f"Tier: {tool.tier}",
        f"Power: {tool.power}",
        ""
    ])
    cput()

def toolbar(player):
    while True:
        clear()

        weapon = None
        soft = None
        hard = None
        axe = None

        if player.tools["Weapon"]:
            weapon = player.tools["Weapon"].name
        if player.tools["Soft"]:
            soft = player.tools["Soft"].name
        if player.tools["Hard"]:
            hard = player.tools["Hard"].name
        if player.tools["Axe"]:
            axe = player.tools["Axe"].name

        cprint([
            "TOOLS",
            "",
            "",
            f"Weapon: {weapon} : Soft Mining: {soft} : Hard Mining: {hard} : Axe: {axe}",
            "",
            "OPTIONS",
            ""
        ])

        select = choose_from_list(["Weapon", "Soft", "Hard", "Axe"])

        if select == "QUIT":
            break
        elif select in ["Weapon", "Soft", "Hard", "Axe"]:
            if not player.tools[select]:
                clear()
                cprint("No tool selected!")
                cput()
                continue

            tool_selected = select
            select = choose_from_list(tool_options)
            clear()
            if select == "Inspect":
                inspect_tool(player.tools[tool_selected])
            elif select == "Remove":
                player.inventory.add(player.tools[tool_selected])
                player.tools[tool_selected] = None
                cprint("Tool moved to inventory!")
                cput()
            elif select == "Close":
                break
            else:
                cprint("Invalid Input!")
                cput()
        else:
            clear()
            cprint("Invalid Input!")
            cput()
            continue

def collect_jungle_resources(player):
    while True:

        select = choose_from_list(jungle_resources + jungle_resources_hard)

        clear()
        if select == "QUIT":
            break
        elif select in jungle_resources:
            player.endurance -= 1
            add_amount = random.randint(1, 3)
            player.inventory.add(select, add_amount)
            cprint(f"{add_amount}x {select} added to inventory!")
            cput()
            break
        elif select in jungle_resources_hard:
            if player.tools["Axe"]:
                player.tools["Axe"].mine(select, player)
            else:
                cprint("You have to have a capable axe equipped!")
                cput()
                break
        else:
            cprint("Invalid Input!")
            cput()

def get_save_names():
    return [save_path.stem for save_path in SAVES_FOLDER.glob("*.pkl")]

def save_game(player, world, day, travel_range, save_name="autosave"):
    save_path = SAVES_FOLDER / f"{save_name}.pkl"

    save_data = {
        "day": day,
        "travel_range": travel_range,
        "player": player,
        "world": world,
    }

    with open(save_path, "wb") as file:
        pickle.dump(save_data, file)


def load_game(save_name):
    save_path = SAVES_FOLDER / f"{save_name}.pkl"

    with open(save_path, "rb") as file:
        return pickle.load(file)

def saving_game_ui(player, world, day, travel_range):
    saves_files = get_save_names()

    while True:
        clear()
        cprint([
            "SAVING GAME",
            "",
            ""
        ])

        select = choose_from_list(saving_options)

        if select == "Save Into Existing Save":
            if not saves_files:
                print("No existing saves found.")
                continue

            save_name = choose_from_list(saves_files)
            save_game(player, world, day, travel_range, save_name)
            print("Game saved.")
            break

        elif select == "New Save":
            save_name = cput("Save Name: ")
            save_game(player, world, day, travel_range, save_name)
            print("Game saved.")
            break
            
        elif select == "QUIT":
            break

def load_game_ui():
    saves_files = get_save_names()

    if not saves_files:
        print("No saves found.")
        return None

    while True:
        clear()
        cprint([
            "LOADING GAME",
            "",
            ""
        ])

        save_name = choose_from_list(saves_files)

        if save_name == "QUIT":
            break

        return load_game(save_name)

def run_machines(world):
    for tile in world.tiles.values():
        for machine in tile.machines:
            machine.update()

def crafting_menu(craft_function, tile, player, standard_recipe_list):
    multi = False
    object_list = []

    for building in tile.buildings:
        if building.type == "Crafter":
            multi = True
            object_list.append(building)

    if multi:
        select = choose_from_object_list(["Manual"] + object_list, "Select a crafter", True)

        clear()

        if not select:
            cprint("Invalid Input")
            cput()

        elif type(select) == str:
            craft_function(player.inventory, standard_recipe_list)
        else:
            select.interact(player, tile)
    else:
        craft_function(player.inventory, standard_recipe_list)