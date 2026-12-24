from objects import Recipe, ToolItem, PlaceableItem, Chest, MachineItem, Crafter, CrafterItem, ToolHead
from utility_functions import choose_from_object_list
from utility import *

def craft_menu(inventory, recipe_list):
    while True:
        clear()
        select = choose_from_object_list(recipe_list)
        print(select)
        clear()
        if select == "QUIT":
            break
        elif type(select) == int:
            recipe_list[select].craft(inventory)
        else:
            cprint("Invalid Input!")
            cput()

woodworking = [
    Recipe(
        "Plank",
        {"Jungle Wood": 1},
        "Plank",
        2
    ),

    Recipe(
        "Bed Frame",
        {"Plank": 3, "Jungle Wood": 2},
        "Bed Frame",
        1,
        "Something that can actually hold your weight."
    ),

    Recipe("Circuit Board",
           {"Wire": 4, "Old Electronics": 1, "Copper": 2, "Clay": 1},
           "Circuit Board", 1,
           "Basic electronics, rebuilt from ruin salvage."),

    Recipe("Engine Part",
           {"Salvaged Engine": 1, "Metal Parts": 6, "Steel": 2, "Coal": 2},
           "Engine Part", 1,
           "A working engine part for your truck."),
]


campfire = [
    Recipe(
        "Cooked Fish",
        {"Raw Fish": 1},
        "Cooked Fish",
        1,
        "Fish, but less raw."
    ),

    Recipe(
        "Nutrient Bar",
        {"Raw Fish": 3},
        "Nutrient Bar",
        1,
        "A compact food supply for exploring farther."
    ),

    Recipe(
        "Cooked Fish Ration",
        {"Cooked Fish": 2}, 
        "Nutrient Bar", 1,
        "Compressed fish rations."
    ),
]


clay_furnace = [
    Recipe(
        "Metal Scraps",
        {"Iron Ore": 2},
        "Metal Scraps",
        1,
        "Crude metal recovered from ore."
    ),

    Recipe(
        "Copper",
        {"Copper Ore": 2},
        "Copper",
        1,
        "Soft metal used for better tools."
    )
]


advanced_workbench = [
    Recipe("Wire", {"Copper": 1}, "Wire", 2, "Thin copper wire for electronics."),

    Recipe("Quarry", {"Plank": 4, "Metal Parts": 6},
           MachineItem("Quarry", "Produces Stone over time."), 1,
           "Produces Stone over time."),

    Recipe("Clay Pit", {"Plank": 3, "Stick": 4},
           MachineItem("Clay Pit", "Produces Clay over time."), 1,
           "Produces Clay over time."),

    Recipe("Scrap Magnet", {"Wire": 3, "Metal Parts": 2, "Copper": 1},
           MachineItem("Scrap Magnet", "Collects Metal Scraps over time."), 1,
           "Collects Metal Scraps over time."),
]

stoneworking = [
    Recipe(
        "Stone Pickaxe Head",
        {"Stone": 3},
        ToolHead(
            "Stone Pickaxe Head",
            "Tool Head",
            ToolItem(
                "Stone Pickaxe",
                ["Stone", "Coal"],
                2,
                "Hard",
                "A basic stone pickaxe.",
                30
            )
        ),
        1,
        "Lets you mine Stone and Coal."
    ),

    Recipe(
        "Iron Pickaxe Head",
        {"Iron": 3, "Plank": 1},
        ToolHead(
            "Iron Pickaxe Head",
            "Tool Head",
            ToolItem(
                "Iron Pickaxe",
                ["Stone", "Coal", "Iron Ore"],
                3,
                "Hard",
                "A sturdy iron pickaxe.",
                40
            )
        ),
        1,
        "Lets you mine Iron Ore."
    ),

    Recipe(
        "Copper Pickaxe Head",
        {"Copper": 3, "Plank": 1},
        ToolHead(
            "Copper Pickaxe Head",
            "Tool Head",
            ToolItem(
                "Copper Pickaxe",
                ["Stone", "Coal", "Iron Ore", "Copper Ore"],
                3,
                "Hard",
                "A copper pickaxe.",
                40
            )
        ),
        1,
        "Lets you mine Copper Ore."
    ),

    Recipe(
        "Steel Pickaxe Head",
        {"Iron": 2, "Coal": 2},
        ToolHead(
            "Steel Pickaxe Head",
            "Tool Head",
            ToolItem(
                "Steel Pickaxe",
                [
                    "Stone",
                    "Coal",
                    "Iron Ore",
                    "Copper Ore",
                    "Diamond"
                ],
                4,
                "Hard",
                "A strong steel pickaxe.",
                50
            )
        ),
        1,
        "Lets you mine Diamond."
    )
]


loom = [
    Recipe(
        "String",
        {"Hemp": 2},
        "String",
        1,
        "It can actually hold weight!"
    ),

    Recipe(
        "Blanket",
        {"String": 5},
        "Blanket",
        1,
        "Not quite like home, but close enough."
    )
]


workbench = [
    Recipe(
        "Fish Net",
        {"Jungle Wood": 4, "String": 4},
        MachineItem("Fish Net", "Produces Fish"),
        1,
        "Produces Raw Fish over time."
    ),

    Recipe(
        "Stoneworking Table",
        {"Stone": 5, "Plank": 3, "Metal Parts": 2},
        CrafterItem(
            "Stoneworking Table",
            "Stone is hard, so you need hard equipment!",
            {
                "type": "Crafter",
                "function": craft_menu,
                "recipes": stoneworking,
                "fuel": False
            }
        ),
        1,
        "Craft better mining tools."
    ),

    Recipe(
        "Loom",
        {"Plank": 3, "Metal Parts": 1},
        CrafterItem(
            "Loom",
            "Turns Hemp into String.",
            {
                "type": "Crafter",
                "function": craft_menu,
                "recipes": loom,
                "fuel": False
            }
        ),
        1,
        "Craft String and Blankets."
    ),

    Recipe(
        "Bed",
        {"Bed Frame": 1, "Blanket": 1},
        PlaceableItem(
            "Bed",
            "Bed"
        ),
        1,
        "Improves sleep recovery."
    ),

    Recipe(
        "Advanced Workbench",
        {"Metal Scraps": 6, "Copper": 3},
        CrafterItem(
            "Advanced Workbench",
            "More precision technology craftable",
            {
                "type": "Crafter",
                "function": craft_menu,
                "recipes": advanced_workbench,
                "fuel": False
            }
        )
    ),

    Recipe("Old Electronics",
       {"Copper": 2, "Sand": 3, "Clay": 2},
       "Old Electronics", 1,
       "Crude components made from sand, clay and copper."),

    Recipe("Salvaged Engine",
           {"Steel": 3, "Metal Parts": 6, "Copper": 2},
           "Salvaged Engine", 1,
           "A rebuilt engine block."),

    
]


recipes = [
    Recipe(
        "Scrap Axe",
        {"Metal Scraps": 1, "Stick": 2},
        ToolItem(
            "Scrap Axe",
            ["Jungle Wood"],
            1,
            "Axe",
            "Lets you gather Jungle Wood.",
            10
        )
    ),

    Recipe(
        "Scrap Pickaxe",
        {"Metal Scraps": 1, "Stick": 2},
        ToolItem(
            "Scrap Pickaxe",
            ["Stone", "Coal", "Iron Ore"],
            1,
            "Hard",
            "Lets you mine Stone, Coal, and Iron Ore.",
            8
        )
    ),

    Recipe(
        "Metal Parts",
        {"Metal Scraps": 1},
        "Metal Parts",
        2,
        "Refined metal used for advanced crafting."
    ),

    Recipe(
        "Clay Furnace",
        {
            "Clay": 8,
            "Sand": 3
        },
        CrafterItem(
            "Clay Furnace",
            "Smelts ore into useful metal.",
            {
                "type": "Crafter",
                "function": craft_menu,
                "recipes": clay_furnace,
                "fuel": True
            }
        ),
        1,
        "Requires fuel to use."
    ),

    Recipe(
        "Workbench",
        {
            "Jungle Wood": 3,
            "Metal Parts": 2
        },
        CrafterItem(
            "Workbench",
            "A nice place to work on!",
            {
                "type": "Crafter",
                "function": craft_menu,
                "recipes": workbench,
                "fuel": False
            }
        ),
        1,
        "Crafts machines and furniture."
    ),

    Recipe(
        "Woodworking Table",
        {
            "Jungle Wood": 3,
            "Metal Scraps": 1
        },
        CrafterItem(
            "Woodworking Table",
            "A desk is much better to work on than loose ground.",
            {
                "type": "Crafter",
                "function": craft_menu,
                "recipes": woodworking,
                "fuel": False
            }
        ),
        1,
        "Crafts Planks and Bed Frames."
    ),

    Recipe(
        "Campfire",
        {
            "Jungle Wood": 3,
            "Stick": 4,
            "Hemp": 2
        },
        CrafterItem(
            "Campfire",
            "Nice and warm.",
            {
                "type": "Crafter",
                "function": craft_menu,
                "recipes": campfire,
                "fuel": True
            }
        ),
        1,
        "Cooks fish and makes Nutrient Bars."
    )
]