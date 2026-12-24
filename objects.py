#IMPORTS
import random
from utility import *
from utility_functions import confirmation_window, transfer_inventory, choose_from_dict
from data import resource_deposits_hard, resource_deposits_soft, car_loot, common_car_loot, uncommon_car_loot, rare_car_loot, fuel_values, deposit_unlock_distance, resource_deposit_amounts, resource_deposit_rarity
from machines import machine_registry


#ENTITIES

class Entity:
    def __init__(self,health, x, y):
        self.health = health
        self.max_health = health
        self.regen_rate = 30
        self.inventory = Inventory()
        self.position = (x, y)
    
    def take_damage(self, damage):
        self.health -= damage
    
    def travel(self, direction):
        x, y = self.position

        if direction == "n":
            if world.in_bounds(x, y + 1):
                self.position = (x, y + 1)
            else:
                return False
        elif direction == "s":
            if world.in_bounds(x, y -1):
                self.position = (x, y - 1)
            else:
                return False
        elif direction == "e":
            if world.in_bounds(x + 1, y):
                self.position = (x + 1, y)
            else:
                return False
        elif direction == "w":
            if world.in_bounds(x - 1, y):
                self.position = (x - 1, y)
            else:
                return False

    def regenerate(self, regen_rate):
        if self.health < self.max_health:
            self.health += regen_rate
            if self.health > self.max_health:
                self.health = self.max_health

class Player(Entity):
    def __init__(self, health, damage, endurance, knowledge, x, y):
        super().__init__(health, x, y)
        self.damage = damage
        self.endurance = endurance
        self.max_endurance = endurance
        self.knowledge = knowledge
        self.tools = {
            "Weapon": ToolItem("Hand (Attack)", ["Clay"], 2, "Weapon", "Just your hand against the world."),
            "Soft": ToolItem("Hand (Grabbing)", ["Clay"], 2, "Soft", "Just your against the ground"),
            "Hard": None,
            "Axe": None
        }
    
    def do_action(self, difficulty):
        if self.endurance >= difficulty:
            self.endurance -= difficulty
        else:
            return False

    def restore(self, endurance_regen):
        if self.endurance < self.max_endurance:
            self.endurance += endurance_regen
            if self.endurance > self.max_endurance:
                self.endurance = self.max_endurance

    def sleep(self, days_in_jungle, tile):
        recovery = self.max_endurance
        events = []

        #RANDOM

        if self.health < 40:
            if random.random() < 0.6:
                recovery -= random.randint(1, 2)
                events.append("Your injuries keep waking you up.")

        if self.endurance < 1:
            if random.random() < 0.4:
                recovery += 1
                events.append("Exhaustion finally catches up with you.")

        if random.random() < 0.15:
            recovery -= random.randint(1, 3)
            events.append("You hear something moving outside your shelter.")

        if random.random() < 0.10:
            recovery += random.randint(1, 2)
            events.append("The night is unusually calm.")

        #SURE

        if any(isinstance(building, Bed) for building in tile.buildings):
            recovery += 2
            events.append("Your comfy bed sure is comfy!")

        if days_in_jungle < 5:
            negative = days_in_jungle * 0.5
            recovery -= negative
            events.append("What a nightmare. Crashed in this jungle! Will you ever return home?")

        recovery = max(1, recovery)
        if recovery < 1:
            recovery = 1
        self.restore(recovery)

        return recovery, events

class Inventory:
    def __init__(self, items=None, can_receive=True):
        self.items = items or {}
        self.can_receive = can_receive

    def count(self):
        return sum(self.items.values())

    def add(self, item, amount=1):
        if not self.can_receive:
            return False

        self.items[item] = self.items.get(item, 0) + amount
        return True

    def remove(self, item, amount=1):
        if self.items.get(item, 0) < amount:
            return False

        self.items[item] -= amount

        if self.items[item] == 0:
            del self.items[item]

        return True

    def has_materials(self, materials):
        for item, amount in materials.items():
            if self.items.get(item, 0) < amount:
                return False
        return True

    def transfer(self, other, item, amount=1):
        if not self.has(item, amount):
            return False

        if not other.can_receive:
            return False

        if not other.can_add(amount):
            return False

        self.remove(item, amount)
        other.add(item, amount)

        return True

    def has(self, item, amount=1):
        return self.items.get(item, 0) >= amount

    def can_add(self, amount=1):
        return True

    def show(self):
        for item, amount in self.items.items():
            cprint(f"{item}: {amount}")

class PlayerInventory(Inventory):
    def __init__(self, capacity, preitems=None):
        super().__init__()
        self.capacity = capacity
        if preitems:
            self.items.update(preitems)

    def can_add(self, amount=1):
        return self.count() + amount <= self.capacity

class Tile:
    def __init__(self, x, y, value, danger):
        self.x = x
        self.y = y
        self.terrain = "forest"
        self.discovered = False
        self.marked = False
        self.value = value
        self.danger = value * 1.5
        self.explored = False
        self.entities = []
        self.buildings = []
        self.resources = {}
        self.structures = []
        self.machines = []

    def generate_car_wreck(self, player_position):
        distance = abs(self.x - player_position[0]) + abs(self.y - player_position[1])

        if distance < 4:
            loot = common_car_loot
        elif distance < 8:
            loot = uncommon_car_loot
        else:
            loot = rare_car_loot

        wreck = Car_Wreck(
            "Car Wreck",
            loot,
            capacity=10
        )

        self.structures.append(wreck)

    def explore(self, player_position=(0, 0)):
        if self.explored:
            return []

        self.explored = True

        distance = abs(self.x - player_position[0]) + abs(self.y - player_position[1])

        deposit_count = 1

        if random.randint(1, 100) <= 25:
            deposit_count += 1

        if random.randint(1, 100) <= 10:
            deposit_count += 1

        found_resources = []

        for _ in range(deposit_count):
            resource = self.generate_resource_deposit(distance)

            if resource in found_resources:
                continue

            amount = self.generate_resource_amount(resource, distance)

            if deposit_count == 2:
                amount = max(1, amount - 1)
            elif deposit_count == 3:
                amount = max(1, amount - 2)

            self.resources[resource] = self.resources.get(resource, 0) + amount
            found_resources.append(resource)

        wreck_chance = random.randint(1, 100)

        if wreck_chance <= 8:
            self.generate_car_wreck(player_position)

        return found_resources


    def generate_resource_deposit(self, distance):
        soft_chance = 30

        if random.randint(1, 100) <= soft_chance:
            return random.choice(resource_deposits_soft)

        available_deposits = []

        for deposit in resource_deposits_hard:
            if distance >= deposit_unlock_distance[deposit]:
                available_deposits.append(deposit)

        if not available_deposits:
            return "Stone"

        total_weight = sum(
            resource_deposit_rarity[deposit]
            for deposit in available_deposits
        )

        choice = random.randint(1, total_weight)

        for deposit in available_deposits:
            choice -= resource_deposit_rarity[deposit]

            if choice <= 0:
                return deposit

        return available_deposits[-1]


    def generate_resource_amount(self, resource, distance):
        minimum, maximum = resource_deposit_amounts[resource]

        amount = random.randint(minimum, maximum)

        if resource == "Clay":
            amount += distance // 3
        elif resource == "Stone":
            amount += distance // 3
        elif resource == "Coal":
            amount += distance // 3
        elif resource == "Iron Ore":
            amount += distance // 4
        elif resource == "Copper Ore":
            amount += distance // 4
        elif resource == "Diamond":
            amount += distance // 5

        return amount
    
class World:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.tiles = {}

        for x in range(width):
            for y in range(height):
                self.tiles[(x, y)] = Tile(x, y, random.randint(1, x * y + 1), 0)

    def get_tile(self, x, y):
        if self.in_bounds(x, y):
            return self.tiles[(x, y)]

        return None

    def in_bounds(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height



    #def get_tile(self, x, y):
    #    return self.tiles.get((x, y), Tile(x, y))

#Structures

class Structure:
    def __init__(self, name, structure_type, permanent=False):
        self.name = name
        self.type = structure_type
        self.loot = Inventory()
        self.value = random.randint(1, 5)
        self.lootable = True
        self.permanent = permanent

    def kill():
        del self
    
    def interact(self, player, tile):
        pass
    def update(self, world, tile, player, day):
        pass

#Wild Structures

class Car_Wreck(Structure):
    def __init__(self, name, items, capacity=10):
        super().__init__(name, "Car Wreck", True)
        self.loot = PlayerInventory(capacity, items)

#Placeable Structures

class Building(Structure):
    def __init__(self, name, type):
        super().__init__(name, type, True)
        self.item = None

    def remove(self, player, tile):
        key = next(
            (i for i, building in enumerate(tile.buildings) if building == self),
            None
        )

        if key is not None:
            del tile.buildings[key]

            if self.item:
                player.inventory.add(self.item)

class Crafter(Building):
    def __init__(self, name, type, recipes, crafter_function, fuel=False):
        super().__init__(name, type)

        self.recipes = recipes
        self.crafter_function = crafter_function
        self.fuel = fuel
        self.rem_fuel = 0

    def interact(self, player, tile):
        if self.fuel:
            if self.rem_fuel <= 0:
                clear()
                cprint("Not enough fuel!")
                cput()
                return

            self.rem_fuel -= 1

        self.crafter_function(player.inventory, self.recipes)

    def add_fuel(self, player):
        fuel_items = {}

        for item in player.inventory.items:
            if item in fuel_values:
                fuel_items[item] = player.inventory.items[item]

        if fuel_items:
            select = choose_from_dict(fuel_items)
            if select != "QUIT":
                self.rem_fuel += fuel_values[select]
                player.inventory.remove(select)
        else:
            clear()
            cprint("No fuel items in inventory!")
            cput()
            


class Chest(Building):
    def __init__(self, name):
        super().__init__(name, "Chest")
        self.inventory = Inventory()
    
    def interact(self, player):
        transfer_inventory([player.inventory, self.inventory], ["Player", self.name])

class Bed(Building):
    def __init__(self, name):
        super().__init__(name, "Bed")
        self.inventory = None

    def interact(self, player):
        clear()
        cprint("You try to interact with it but nothing happens, a faint voice in your head screams: 'IT'S A PHOCKING BED MATE, IT'S JUST A LITTLE BED!!'")
        cput()

#Placeable Machines

class Machines(Building):
    def __init__(self, name, type, production, roundly):
        super().__init__(name, type)
        self.production = production
        self.buffer = Inventory()
        self.roundly = roundly
    
    def can_produce(self):
        return True

    def produce(self):
        if self.can_produce():
            for item in self.production:
                amount = self.production[item]

                if callable(amount):
                    amount = amount()

                self.buffer.add(item, amount)
    
    def open_inventory(self, player):
        transfer_inventory([player.inventory, self.buffer], ["Player", self.name])
    
    def update(self):
        if self.roundly:
            self.produce()

    def remove(self, player, tile):
        key = next(
            (i for i, machine in enumerate(tile.machines) if machine == self),
            None
        )

        if key is not None:
            del tile.machines[key]

            if self.item:
                player.inventory.add(self.item)

#Recipes

class Recipe:
    def __init__(self, name, cost, item, item_count=1, description="No Description"):
        self.name = name
        self.description = description
        self.cost = cost
        self.item = item
        self.item_count = item_count

    def craft(self, inventory):
        if confirmation_window(f"craft the item: {self.name}({self.item_count}x)", dict_to_list(self.cost)):
            if inventory.has_materials(self.cost):
                for material in self.cost:
                    inventory.remove(material, self.cost[material])
                inventory.add(self.item, self.item_count)
                cprint("Item has been added to your inventory!")
                cput()
            
            else:
                clear()
                cprint("Not enough resources!")
                cput()

#Items

class InteractiveItem:
    def __init__(self, name, description="No Description", uses=None):
        self.name = name
        self.description = description
        self.uses = uses
        self.broken = False

    def usage(self, damage=1):
        if self.uses:
            self.uses -= damage
            if self.uses <= 0:
                self.broken = True
                self.name = self.name + "(Broken)"

    def use(self):
        pass

class ToolHead(InteractiveItem):
    def __init__(self, name, item_type, tool, description="No Description", inventory=None):
        super().__init__(name, description, None)
        self.item_type = item_type
        self.tool = tool

    def use(self, player, world):
        if confirmation_window(f"craft a {self.name} {self.item_type}", "2x String\n3x Stick"):
            if player.inventory.has_materials({"String": 2, "Stick": 3}):
                player.inventory.remove("String", 2)
                player.inventory.remove("Stick", 3)
                player.inventory.add(self.tool)
                player.inventory.remove(self)
            else:
                clear()
                cprint("You do not have enough materials!")
                cput()

                

class PlaceableItem(InteractiveItem):
    def __init__(self, name, item_type, inventory=None, effect=None, permanent=True, description="No Description", uses=None):
        super().__init__(name, description, uses)
        self.item_type = item_type
        self.effect = effect
        self.permanent = permanent
        self.inventory = inventory

    def use(self, player, world):
        px, py = player.position
        current_tile = world.get_tile(px, py)
    
        if self.name not in placeable_buildable_transer:
            print(f"{self.name} cannot be placed.")
            return
    
        building_class = placeable_buildable_transer[self.name]
        building = building_class(self.name)
    
        building.item = self
        current_tile.buildings.append(building)
        player.inventory.remove(self.name)
    
        print(f"{building.name} placed.")

class MachineItem(PlaceableItem):
    def __init__(self, name, description="No Description"):
        super().__init__(name, "Machine", description)

    def use(self, player, world):
        px, py = player.position
        current_tile = world.get_tile(px, py)

        info = machine_registry[self.name]

        machine = Machines(
            self.name,
            info["type"],
            info["production"],
            info["roundly"]
        )

        machine.item = self
        current_tile.machines.append(machine)
        player.inventory.remove(self.name)

        print(f"{machine.name} placed.")
    
class CrafterItem(PlaceableItem):
    def __init__(self, name, description, crafter_info):
        super().__init__(name, "Crafter", description)
        self.crafter_info = crafter_info

    def use(self, player, world):
        px, py = player.position
        current_tile = world.get_tile(px, py)

        crafter = Crafter(
            self.name,
            self.crafter_info["type"],
            self.crafter_info["recipes"],
            self.crafter_info["function"],
            self.crafter_info["fuel"]
        )

        crafter.item = self
        current_tile.buildings.append(crafter)
        player.inventory.remove(self.name)

        print(f"{crafter.name} placed.")
    
class ToolItem(InteractiveItem):
    def __init__(self, name, tier, power, tool_type, description="No Description", uses=None):
        super().__init__(name, description, uses)
        self.tier = tier
        self.power = power
        self.tool_type = tool_type

    def use(self, player, world):
        if player.tools[self.tool_type]:
            player.inventory.add(player.tools[self.tool_type])

        player.tools[self.tool_type] = self

    def mine(self, mineral, entity):
        if not self.broken:
            if mineral in self.tier:
                entity.endurance -= 1
                entity.inventory.add(mineral, self.power)
                self.usage()
                cprint(f"You mined {self.power}x {mineral}!")
                cput()
            else:
                cprint("Tool cannot mine this ore!")
                cput()
        else:
            cprint("Your tool is broken!")
            cput()

placeable_buildable_transer = {
    "Chest": Chest,
    "Bed": Bed,
}