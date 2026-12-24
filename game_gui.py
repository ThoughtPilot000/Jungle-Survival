"""
JUNGLE SURVIVAL: THE REMAKE — Pygame front end
Save this file beside the existing modules (main.py, data.py, objects.py,
recipes.py, game.py, utility.py, utility_functions.py, machines.py, update.py).
Run: python game_gui.py

The original modules are left untouched. This file uses their classes, recipe
objects, registries, option lists, save functions, and game data while replacing
the terminal input/output layer with a resizable Pygame interface.
"""
from __future__ import annotations

import contextlib
import io
import math
import re
import os
import sys
import traceback
from pathlib import Path


def _crash(exc_type, exc, tb):
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    print(text)
    try:
        (Path(__file__).resolve().parent / "crash.log").write_text(text, encoding="utf-8")
    except Exception:
        pass
    input("CRASH (saved to crash.log). Press Enter to close...")


sys.excepthook = _crash

try:
    import pygame
except ImportError:
    raise SystemExit("Pygame is required. Install it with: python -m pip install pygame")

# Import the existing game modules. Do not copy game content into this file:
# recipes, item definitions, options, loot, unlock rules and changelog stay data-driven.
try:
    import data
    import objects
    import recipes as recipe_module
    import update
    import utility_functions as uf
    from objects import World, Player, Car_Wreck, ToolItem
    from utility_functions import (
        save_game, load_game, get_save_names, run_machines,
        tile_in_range, inventory_check,
    )
except BaseException:
    traceback.print_exc()
    input("Import failed (see above). Press Enter to close...")
    raise SystemExit(1)

pygame.init()
pygame.display.set_caption("Jungle Survival: The Remake")
W, H = 1360, 860
MIN_W, MIN_H = 980, 650
screen = pygame.display.set_mode((W, H), pygame.RESIZABLE)
clock = pygame.time.Clock()

# Palette
BG = (12, 19, 17)
PANEL = (22, 32, 28)
PANEL2 = (29, 43, 36)
PANEL3 = (38, 55, 45)
LINE = (66, 91, 70)
TEXT = (226, 235, 218)
MUTED = (145, 164, 143)
GREEN = (123, 181, 111)
GREEN_DARK = (63, 105, 68)
GOLD = (218, 183, 105)
RED = (190, 94, 77)
BLUE = (105, 159, 184)
BLACK = (7, 12, 10)

FONT = pygame.font.SysFont("dejavusans", 17)
SMALL = pygame.font.SysFont("dejavusans", 14)
TINY = pygame.font.SysFont("dejavusans", 12)
MED = pygame.font.SysFont("dejavusans", 22, bold=True)
BIG = pygame.font.SysFont("dejavusans", 34, bold=True)
TITLE = pygame.font.SysFont("dejavusans", 45, bold=True)


def desaturate(color, amount=0.55, lift=12):
    gray = 0.3 * color[0] + 0.59 * color[1] + 0.11 * color[2]
    return tuple(min(255, int(c + (gray - c) * amount + lift)) for c in color[:3])


def lerp_color(a, b, k):
    k = max(0.0, min(1.0, k))
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def item_name(item):
    return getattr(item, "name", str(item))


def safe_text(value):
    return str(value)


class JungleGUI:
    def __init__(self):
        self.screen = "menu"
        self.player = None
        self.world = None
        self.day = 1
        self.travel_range = 1
        self.selected_tile = None
        self.page = "overview"
        self.modal = None
        self.toast = "Welcome back to the jungle."
        self.toast_until = 0
        self.buttons = []
        self.scroll = 0
        self.input_text = ""
        self.input_label = ""
        self.input_callback = None
        self.error = None
        self.running = True
        self.sleep = None
        self.cheat_buf = ""
        self.inv_filter = ""
        self.fx = []
        self.changelog_scroll = 0
        self.save_scroll = 0

    # ---------- Drawing primitives ----------
    def panel(self, rect, color=PANEL, border=LINE, radius=14):
        pygame.draw.rect(screen, color, rect, border_radius=radius)
        if border:
            pygame.draw.rect(screen, border, rect, 1, border_radius=radius)

    def text(self, value, x, y, font=FONT, color=TEXT, max_width=None):
        s = safe_text(value)
        if max_width:
            while len(s) > 1 and font.size(s)[0] > max_width:
                s = s.rstrip("…")[:-1] + "…"
        image = font.render(s, True, color)
        screen.blit(image, (x, y))
        return image.get_width()

    def centered(self, value, rect, font=FONT, color=TEXT):
        image = font.render(safe_text(value), True, color)
        screen.blit(image, image.get_rect(center=rect.center))

    def button(self, label, rect, callback, color=PANEL3, accent=False, disabled=False):
        rect = pygame.Rect(rect)
        fill = (47, 74, 52) if accent else color
        if disabled:
            fill = (34, 43, 37)
        if not disabled and rect.collidepoint(pygame.mouse.get_pos()):
            fill = desaturate(fill)
        pygame.draw.rect(screen, fill, rect, border_radius=9)
        pygame.draw.rect(screen, LINE if not disabled else (48, 57, 49), rect, 1, border_radius=9)
        self.centered(label, rect, SMALL if rect.height < 38 else FONT,
                      MUTED if disabled else TEXT)
        self.buttons.append((rect, None if disabled else callback))

    def label(self, value, x, y, color=MUTED):
        self.text(value.upper(), x, y, TINY, color)

    def notify(self, message, duration=3.0):
        self.toast = str(message)
        self.toast_until = pygame.time.get_ticks() + int(duration * 1000)

    def open_modal(self, title, rows, subtitle="", on_select=None, cancel=True):
        self.modal = {
            "title": title, "rows": rows, "subtitle": subtitle,
            "on_select": on_select, "cancel": cancel, "scroll": 0
        }

    def choose(self, title, entries, callback, subtitle="", labels=None):
        rows = []
        for i, entry in enumerate(entries):
            label = labels[i] if labels and i < len(labels) else item_name(entry)
            rows.append((label, entry))
        self.open_modal(title, rows, subtitle, callback)

    def ask(self, title, label, callback, initial=""):
        self.input_text = str(initial)
        self.input_label = label
        self.input_callback = callback
        self.modal = {"title": title, "type": "input", "cancel": True}

    def confirm(self, title, detail, callback):
        self.modal = {
            "title": title, "type": "confirm", "detail": detail,
            "callback": callback, "cancel": True
        }

    def close_modal(self):
        self.modal = None
        self.scroll = 0

    # ---------- Game setup / persistence ----------
    def new_game(self, width=20, height=20):
        self.world = World(int(width), int(height))
        self.player = Player(10, 5, 3, 0, 0, 0)
        start = self.world.get_tile(0, 0)
        start.discovered = True
        start.structures.append(Car_Wreck("Your Truck", data.car_loot, 30))
        start.resources["Clay"] = 2
        start.explored = True
        self.day = 1
        self.travel_range = 1
        self.selected_tile = start
        self.page = "overview"
        self.screen = "game"
        self.notify("A long way from home. Find a way to repair your truck.")

    def load_selected(self, save_name):
        try:
            loaded = load_game(save_name)
            self.world = loaded["world"]
            self.player = loaded["player"]
            self.day = loaded["day"]
            self.travel_range = loaded["travel_range"]
            self.selected_tile = self.world.get_tile(*self.player.position)
            self.page = "overview"
            self.screen = "game"
            self.close_modal()
            self.notify(f"Loaded save: {save_name}")
        except Exception as exc:
            self.notify(f"Could not load save: {exc}")

    def save_to(self, name):
        name = name.strip()
        if not name or any(c in name for c in r'\/:*?"<>|'):
            self.notify("Choose a valid save name.")
            return
        try:
            save_game(self.player, self.world, self.day, self.travel_range, name)
            self.close_modal()
            self.notify(f"Game saved as {name}.")
        except Exception as exc:
            self.notify(f"Save failed: {exc}")

    def save_menu(self):
        names = get_save_names()
        rows = [("Create a new save", "__new__")]
        rows += [(name, name) for name in names]
        self.open_modal("SAVE GAME", rows, "Select an existing save or create a new one.",
                        lambda value: self.ask("NEW SAVE", "Save name", self.save_to)
                        if value == "__new__" else self.save_to(value))

    def load_menu(self):
        names = get_save_names()
        if not names:
            self.notify("No saves found.")
            return
        self.choose("LOAD GAME", names, self.load_selected, "Select a saved expedition.")

    # ---------- Main loop ----------
    def run(self):
        while self.running:
            self.handle_events()
            self.draw()
            pygame.display.flip()
            clock.tick(60)
        pygame.quit()

    def toggle_fullscreen(self):
        global screen, W, H
        self.fullscreen = not getattr(self, "fullscreen", False)
        if self.fullscreen:
            self.windowed_size = (W, H)
            screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            screen = pygame.display.set_mode(getattr(self, "windowed_size", (1360, 860)), pygame.RESIZABLE)
        W, H = screen.get_size()

    def handle_events(self):
        global screen, W, H
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                self.toggle_fullscreen()
            elif event.type == pygame.VIDEORESIZE:
                screen = pygame.display.get_surface()
                W, H = screen.get_size()
            elif self.sleep:
                if event.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                    self.end_sleep()
            elif self.modal and self.modal.get("type") == "input" and event.type != pygame.MOUSEBUTTONDOWN:
                self.handle_input_event(event)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                start = getattr(self, "modal_start", 0) if self.modal else 0
                for rect, callback in reversed(self.buttons[start:]):
                    if rect.collidepoint(event.pos):
                        if callback:
                            callback()
                        break
                else:
                    if not self.modal:
                        self.handle_map_click(event.pos)
            elif event.type == pygame.MOUSEWHEEL:
                if self.modal:
                    top = max(0, len(self.modal.get("rows", [])) - 1)
                    self.modal["scroll"] = min(top, max(0, self.modal.get("scroll", 0) - event.y))
                elif self.screen == "changelog":
                    top = max(0, len(update.changelog) - 1)
                    self.changelog_scroll = min(top, max(0, self.changelog_scroll - event.y))
                elif self.screen == "saves":
                    top = max(0, len(get_save_names()) - 1)
                    self.save_scroll = min(top, max(0, self.save_scroll - event.y))
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.modal:
                        self.close_modal()
                    elif self.screen == "game":
                        self.page = "overview"
                    else:
                        self.screen = "menu"
                elif self.screen == "game" and not self.modal:
                    self.cheat_buf = (self.cheat_buf + event.unicode)[-2:]
                    arrows = {pygame.K_UP: (0, 1), pygame.K_DOWN: (0, -1),
                              pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0)}
                    if event.key in arrows:
                        self.move_selection(*arrows[event.key])
                    elif self.cheat_buf == "87":
                        self.cheat_buf = ""
                        self.open_debug()
                    elif event.key == pygame.K_1:
                        self.rest()
                    elif event.key == pygame.K_3:
                        self.page = "tile"
                    elif event.key == pygame.K_4:
                        self.collect_menu()
                    elif event.key == pygame.K_e:
                        self.page = "inventory"
                    elif event.key == pygame.K_t:
                        self.page = "tools"
                    elif event.key == pygame.K_c:
                        self.open_crafting()
                    elif event.key == pygame.K_s:
                        self.save_menu()
                    elif event.key == pygame.K_l:
                        self.load_menu()
                    elif event.key == pygame.K_q:
                        self.confirm("QUIT TO MENU?", "Your progress is safe only if you saved.", self.quit_to_menu)

    def handle_input_event(self, event):
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_RETURN:
            callback = self.input_callback
            value = self.input_text
            self.close_modal()
            if callback:
                callback(value)
        elif event.key == pygame.K_BACKSPACE:
            self.input_text = self.input_text[:-1]
        elif event.key == pygame.K_ESCAPE:
            self.close_modal()
        elif event.unicode and event.unicode.isprintable():
            if len(self.input_text) < 48:
                self.input_text += event.unicode

    def quit_to_menu(self):
        self.close_modal()
        self.screen = "menu"
        self.player = self.world = None

    # ---------- Global rendering ----------
    def draw(self):
        self.buttons = []
        self.tooltip = None
        screen.fill(BG)
        if self.screen == "menu":
            self.draw_menu()
        elif self.screen == "new_world":
            self.draw_new_world()
        elif self.screen == "changelog":
            self.draw_changelog()
        elif self.screen == "saves":
            self.draw_saves()
        elif self.screen == "game":
            self.draw_game()
        self.map_tooltip()
        if self.tooltip:
            self.draw_tooltip()
        if self.modal:
            self.draw_modal()
        if self.sleep:
            self.draw_sleep()
        if self.toast and pygame.time.get_ticks() < self.toast_until:
            rect = pygame.Rect(20, H - 58, min(W - 40, max(300, FONT.size(self.toast)[0] + 36)), 40)
            self.panel(rect, (33, 54, 41), GREEN_DARK, 10)
            self.text(self.toast, rect.x + 15, rect.y + 11, SMALL)

    def draw_menu(self):
        # Decorative jungle canopy
        for i in range(13):
            x = (i * 127 + 25) % W
            y = (i * 71 + 20) % 190
            pygame.draw.circle(screen, (17 + i % 4, 37 + i % 7, 26 + i % 5), (x, y), 70 + (i % 3) * 15)
        self.text("JUNGLE SURVIVAL", 75, 235, TITLE, TEXT)
        self.text("THE REMAKE", 80, 292, MED, GREEN)
        self.text("A stranded expedition. One working truck. No easy way out.", 82, 345, FONT, MUTED)
        self.panel((75, 415, 420, 300), PANEL, LINE)
        self.button("NEW EXPEDITION", (105, 450, 360, 54), lambda: setattr(self, "screen", "new_world"), accent=True)
        self.button("SAVED GAMES", (105, 518, 360, 48), lambda: setattr(self, "screen", "saves"))
        self.button("CHANGELOG", (105, 580, 170, 42), lambda: setattr(self, "screen", "changelog"))
        self.button("QUIT", (295, 580, 170, 42), lambda: setattr(self, "running", False), color=(72, 43, 38))
        self.text(f"Version history: {len(update.changelog)} entries", 83, 750, SMALL, MUTED)

    def draw_new_world(self):
        self.text("WORLD CREATION", 70, 65, BIG)
        self.text("Choose the dimensions of your wilderness.", 72, 115, FONT, MUTED)
        if not hasattr(self, "new_width"):
            self.new_width, self.new_height = 20, 20
        self.panel((70, 180, 520, 360))
        self.label("World width", 105, 225)
        self.text(str(self.new_width), 105, 255, BIG, GOLD)
        self.button("−", (230, 245, 50, 42), lambda: setattr(self, "new_width", max(5, self.new_width - 1)))
        self.button("+", (290, 245, 50, 42), lambda: setattr(self, "new_width", min(80, self.new_width + 1)))
        self.label("World height", 105, 330)
        self.text(str(self.new_height), 105, 360, BIG, GOLD)
        self.button("−", (230, 350, 50, 42), lambda: setattr(self, "new_height", max(5, self.new_height - 1)))
        self.button("+", (290, 350, 50, 42), lambda: setattr(self, "new_height", min(80, self.new_height + 1)))
        self.text(f"{self.new_width * self.new_height:,} tiles", 105, 435, FONT, MUTED)
        self.button("CREATE WORLD", (105, 475, 220, 48), lambda: self.new_game(self.new_width, self.new_height), accent=True)
        self.button("BACK", (345, 475, 130, 48), lambda: setattr(self, "screen", "menu"))

    def draw_changelog(self):
        self.text("CHANGELOG", 55, 45, BIG)
        self.button("BACK", (W - 160, 45, 105, 40), lambda: setattr(self, "screen", "menu"))
        y = 110 - self.changelog_scroll * 42
        for version, description in update.changelog.items():
            if 75 < y < H - 30:
                self.panel((60, y, W - 120, 35), PANEL, None, 7)
                self.text(version, 80, y + 8, SMALL, GOLD)
                self.text(description, 190, y + 8, SMALL)
            y += 43

    def draw_saves(self):
        self.text("SAVED EXPEDITIONS", 55, 45, BIG)
        self.button("BACK", (W - 160, 45, 105, 40), lambda: setattr(self, "screen", "menu"))
        names = get_save_names()
        if not names:
            self.text("No saves yet. Start an expedition and save it from the in-game menu.", 65, 135, FONT, MUTED)
        y = 115 - self.save_scroll * 54
        for name in names:
            if 75 < y < H - 70:
                self.panel((60, y, W - 120, 44), PANEL)
                self.text(name, 82, y + 12)
                self.button("LOAD", (W - 245, y + 5, 75, 34), lambda n=name: self.load_selected(n), accent=True)
                self.button("DELETE", (W - 155, y + 5, 85, 34), lambda n=name: self.confirm("DELETE SAVE?", f"Delete {n} permanently?", lambda: self.delete_save(n)), color=(72, 43, 38))
            y += 54

    def delete_save(self, name):
        try:
            path = Path(__file__).resolve().parent / "saves" / f"{name}.pkl"
            path.unlink(missing_ok=True)
            self.close_modal()
            self.notify(f"Deleted {name}.")
        except Exception as exc:
            self.notify(f"Could not delete save: {exc}")

    # ---------- Game layout ----------
    def draw_game(self):
        p = self.player
        # Header
        self.panel((18, 15, W - 36, 76), PANEL, LINE, 13)
        self.text("JUNGLE SURVIVAL", 38, 27, MED)
        self.text(f"DAY {self.day}", 40, 58, SMALL, GOLD)
        self.stat_chip("HEALTH", p.health, 230, 31, RED)
        self.stat_chip("STAMINA", f"{p.endurance}/{p.max_endurance}", 390, 31, GREEN)
        self.stat_chip("POSITION", f"{p.position[0]+1} | {p.position[1]+1}", 595, 31, BLUE)
        self.stat_chip("INVENTORY", f"{p.inventory.count()}", 805, 31, GOLD)
        self.button("SAVE", (W - 350, 31, 82, 40), self.save_menu)
        self.button("LOAD", (W - 255, 31, 82, 40), self.load_menu)
        self.button("MENU", (W - 160, 31, 105, 40), lambda: self.confirm("QUIT TO MENU?", "Unsaved progress will be lost.", self.quit_to_menu))
        # Main work area
        left_w = int(W * .61)
        map_rect = pygame.Rect(18, 108, left_w - 12, H - 205)
        side_rect = pygame.Rect(left_w + 8, 108, W - left_w - 26, H - 205)
        self.panel(map_rect)
        self.panel(side_rect)
        self.draw_map(map_rect)
        self.draw_side_panel(side_rect)
        # Bottom action dock
        dock_y = H - 82
        self.panel((18, dock_y, W - 36, 64), PANEL, LINE, 12)
        actions = [
            ("REST  [1]", self.rest), 
            ("TILE CONTENT  [3]", lambda: setattr(self, "page", "tile")),
            ("COLLECT  [4]", self.collect_menu), ("INVENTORY  [E]", lambda: setattr(self, "page", "inventory")),
            ("TOOLS  [T]", lambda: setattr(self, "page", "tools")), ("CRAFT  [C]", self.open_crafting),
        ]
        x = 30
        widths = [112, 155, 115, 145, 105, 110]
        for (label, cb), width in zip(actions, widths):
            self.button(label, (x, dock_y + 12, width, 40), cb, accent=(label.startswith("REST")))
            x += width + 9

    def stat_chip(self, label, value, x, y, color):
        self.label(label, x, y, MUTED)
        self.text(value, x, y + 22, MED, color)

    def draw_map(self, rect):
        self.text("FIELD MAP", rect.x + 18, rect.y + 14, MED)
        self.text("Click a tile to inspect it.   P you   T truck   W wreck   B building   M machine   R resources   X marked",
                  rect.x + 18, rect.y + 45, TINY, MUTED, rect.width - 36)
        area = pygame.Rect(rect.x + 18, rect.y + 78, rect.width - 36, rect.height - 96)
        world = self.world
        cell = max(12, min(34, area.width // max(1, world.width), area.height // max(1, world.height)))
        draw_w, draw_h = cell * world.width, cell * world.height
        ox = area.x + max(0, (area.width - draw_w) // 2)
        oy = area.y + max(0, (area.height - draw_h) // 2)
        self.map_geometry = (ox, oy, cell)
        self.map_area = pygame.Rect(ox, oy, draw_w, draw_h)
        # Draw rows north-to-south
        for y in range(world.height):
            for x in range(world.width):
                tile = world.get_tile(x, world.height - 1 - y)
                r = pygame.Rect(ox + x * cell, oy + y * cell, cell - 2, cell - 2)
                if (tile.x, tile.y) == self.player.position:
                    color = (190, 150, 78)
                elif tile.marked:
                    color = (147, 84, 58)
                elif tile.explored:
                    color = (62, 105, 67)
                elif tile.discovered:
                    color = (54, 80, 60)
                else:
                    color = (27, 45, 35)
                pygame.draw.rect(screen, color, r, border_radius=3)
                if (tile.x, tile.y) == self.player.position:
                    pygame.draw.rect(screen, GOLD, r, 2, border_radius=3)
                elif self.selected_tile and (tile.x, tile.y) == (self.selected_tile.x, self.selected_tile.y):
                    pygame.draw.rect(screen, BLUE, r, 2, border_radius=3)
                if cell >= 16 and tile.discovered:
                    sym, col = self.tile_symbol(tile)
                    if sym:
                        self.centered(sym, r, SMALL if cell >= 26 else TINY, col)
        self.draw_reach_outline()
        self.draw_fx()

    def tile_symbol(self, tile):
        if (tile.x, tile.y) == self.player.position:
            return "P", BLACK
        if tile.marked:
            return "X", TEXT
        for s in tile.structures:
            if item_name(s) == "Your Truck":
                return "T", GOLD
        if tile.structures:
            return "W", RED
        if tile.machines:
            return "M", BLUE
        if tile.buildings:
            return "B", BLUE
        if tile.resources:
            return "R", GREEN
        return "", TEXT

    def map_tooltip(self):
        if self.modal or self.sleep or self.screen != "game" or not hasattr(self, "map_area"):
            return
        pos = pygame.mouse.get_pos()
        if not self.map_area.collidepoint(pos):
            return
        ox, oy, cell = self.map_geometry
        gx, gy = (pos[0] - ox) // cell, (pos[1] - oy) // cell
        if not (0 <= gx < self.world.width and 0 <= gy < self.world.height):
            return
        tile = self.world.get_tile(gx, self.world.height - 1 - gy)
        lines = [(f"Tile {tile.x + 1} | {tile.y + 1}", GOLD)]
        if (tile.x, tile.y) == self.player.position:
            lines.append(("You are here", GREEN))
        if not tile.discovered:
            lines.append(("Unknown territory", MUTED))
        else:
            lines.append(("Explored" if tile.explored else "Discovered, not explored", MUTED))
            for s in tile.structures:
                lines.append((item_name(s), TEXT))
            for b in tile.buildings:
                lines.append((item_name(b), BLUE))
            for m in tile.machines:
                lines.append((item_name(m), BLUE))
            for name, amount in tile.resources.items():
                lines.append((f"{name} (level {amount})", GREEN))
            if tile.marked:
                lines.append(("Marked", RED))
        self.tooltip = (lines, pos)

    def draw_tooltip(self):
        lines, (mx, my) = self.tooltip
        w = max(SMALL.size(text)[0] for text, _ in lines) + 24
        h = len(lines) * 22 + 16
        x = min(mx + 16, W - w - 8)
        y = min(my + 16, H - h - 8)
        rect = pygame.Rect(x, y, w, h)
        self.panel(rect, (18, 28, 23), GREEN_DARK, 8)
        for i, (text, col) in enumerate(lines):
            self.text(text, x + 12, y + 8 + i * 22, SMALL, col)

    def move_selection(self, dx, dy):
        base = self.selected_tile or self.world.get_tile(*self.player.position)
        nx = max(0, min(self.world.width - 1, base.x + dx))
        ny = max(0, min(self.world.height - 1, base.y + dy))
        self.selected_tile = self.world.get_tile(nx, ny)
        self.page = "tile"

    def reachable_tiles(self):
        px, py = self.player.position
        r = self.travel_range
        out = set()
        for x in range(max(0, px - r), min(self.world.width, px + r + 1)):
            for y in range(max(0, py - r), min(self.world.height, py + r + 1)):
                if tile_in_range((x, y), (px, py), r):
                    out.add((x, y))
        return out

    def tile_center(self, x, y):
        ox, oy, cell = self.map_geometry
        return ox + x * cell + cell // 2, oy + (self.world.height - 1 - y) * cell + cell // 2

    def add_fx(self, kind, **data_):
        self.fx.append({"kind": kind, "start": pygame.time.get_ticks(), **data_})

    def draw_reach_outline(self):
        ox, oy, cell = self.map_geometry
        reach = self.reachable_tiles()
        k = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 280)
        color = lerp_color((120, 98, 52), GOLD, k)
        h = self.world.height
        for (x, y) in reach:
            px, py = ox + x * cell, oy + (h - 1 - y) * cell
            if (x, y + 1) not in reach:
                pygame.draw.line(screen, color, (px, py), (px + cell - 2, py), 3)
            if (x, y - 1) not in reach:
                pygame.draw.line(screen, color, (px, py + cell - 2), (px + cell - 2, py + cell - 2), 3)
            if (x - 1, y) not in reach:
                pygame.draw.line(screen, color, (px, py), (px, py + cell - 2), 3)
            if (x + 1, y) not in reach:
                pygame.draw.line(screen, color, (px + cell - 2, py), (px + cell - 2, py + cell - 2), 3)

    def draw_fx(self):
        now = pygame.time.get_ticks()
        ox, oy, cell = self.map_geometry
        self.fx = [f for f in self.fx if now - f["start"] < f["dur"]]
        for f in self.fx:
            p = (now - f["start"]) / f["dur"]
            if f["kind"] == "travel":
                a, b = self.tile_center(*f["from"]), self.tile_center(*f["to"])
                head = (a[0] + (b[0] - a[0]) * min(1, p * 1.6), a[1] + (b[1] - a[1]) * min(1, p * 1.6))
                pygame.draw.line(screen, lerp_color(GOLD, PANEL, p), a, head, 3)
                pygame.draw.circle(screen, GOLD, (int(head[0]), int(head[1])), max(3, cell // 4))
                at = b
            else:
                at = self.tile_center(*f["at"])
            if f["kind"] == "ring" or p > 0.5:
                q = p if f["kind"] == "ring" else (p - 0.5) * 2
                pygame.draw.circle(screen, lerp_color(GREEN if f["kind"] == "ring" else GOLD, PANEL, q),
                                   at, int(cell * (0.4 + q * 1.6)), 2)

    def handle_map_click(self, pos):
        if self.screen != "game":
            return
        if not hasattr(self, "map_geometry"):
            return
        ox, oy, cell = self.map_geometry
        if not self.map_area.collidepoint(pos):
            return
        x, y = pos
        gx, gy = (x - ox) // cell, (y - oy) // cell
        if 0 <= gx < self.world.width and 0 <= gy < self.world.height:
            tile = self.world.get_tile(gx, self.world.height - 1 - gy)
            self.selected_tile = tile
            self.page = "tile"

    def draw_side_panel(self, rect):
        # Navigation tabs
        tabs = [("OVERVIEW", "overview"), ("INVENTORY", "inventory"), ("TOOLS", "tools"), ("CRAFT", "craft"), ("TILE", "tile")]
        x = rect.x + 14
        for label, page in tabs:
            width = max(66, SMALL.size(label)[0] + 20)
            self.button(label, (x, rect.y + 12, width, 32), lambda p=page: setattr(self, "page", p),
                        accent=self.page == page)
            x += width + 5
        content = pygame.Rect(rect.x + 16, rect.y + 58, rect.width - 32, rect.height - 72)
        if self.page == "overview":
            self.draw_overview(content)
        elif self.page == "inventory":
            self.draw_inventory(content)
        elif self.page == "tools":
            self.draw_tools(content)
        elif self.page == "craft":
            self.draw_craft_page(content)
        elif self.page in ("tile", "map"):
            self.draw_tile_page(content)

    def draw_overview(self, rect):
        p = self.player
        self.text("EXPEDITION STATUS", rect.x, rect.y, MED)
        self.label("Current objective", rect.x, rect.y + 43)
        self.text("Repair your truck and escape the jungle.", rect.x, rect.y + 65, FONT, GOLD, rect.width)
        self.label("Equipped tools", rect.x, rect.y + 112)
        y = rect.y + 138
        for key in ("Weapon", "Soft", "Hard", "Axe"):
            tool = p.tools.get(key)
            self.text(f"{key}: {item_name(tool) if tool else 'None'}", rect.x, y, SMALL)
            y += 25
        self.label("Current tile", rect.x, y + 8)
        tile = self.world.get_tile(*p.position)
        self.text(f"{tile.x+1} | {tile.y+1}  •  {'Explored' if tile.explored else 'Unexplored'}", rect.x, y + 30, SMALL, GOLD)
        self.label("Tile contents", rect.x, y + 67)
        yy = y + 91
        contents = []
        contents += [f"{k} ×{v}" for k, v in tile.resources.items()]
        contents += [s.name for s in tile.structures]
        contents += [b.name for b in tile.buildings]
        contents += [m.name for m in tile.machines]
        if not contents:
            contents = ["Nothing notable here."]
        for line in contents[:6]:
            self.text("• " + line, rect.x, yy, SMALL, MUTED, rect.width)
            yy += 22
        self.button("OPEN CURRENT TILE", (rect.x, rect.bottom - 48, rect.width, 38),
                    lambda: (setattr(self, "selected_tile", tile), setattr(self, "page", "tile")), accent=True)

    def draw_inventory(self, rect):
        inv = self.player.inventory
        self.text("PLAYER INVENTORY", rect.x, rect.y, MED)
        flt = self.inv_filter.lower()
        self.text(f"{inv.count()} items carried" + (f"   |   filter: {self.inv_filter}" if flt else ""),
                  rect.x, rect.y + 30, SMALL, MUTED, rect.width - 180)
        self.button("SEARCH", (rect.right - 162, rect.y, 82, 30),
                    lambda: self.ask("SEARCH INVENTORY", "Item name contains", self._set_filter, self.inv_filter))
        if flt:
            self.button("CLEAR", (rect.right - 74, rect.y, 70, 30), lambda: self._set_filter(""))
        y = rect.y + 62
        entries = [e for e in inv.items.items() if flt in item_name(e[0]).lower()]
        if not entries:
            self.text("No matching items." if flt else "Your inventory is empty.", rect.x, y, SMALL, MUTED)
        for item, amount in entries:
            if y > rect.bottom - 48:
                break
            self.panel((rect.x, y, rect.width, 38), PANEL2, None, 7)
            self.text(item_name(item), rect.x + 12, y + 10, SMALL)
            self.text(f"× {amount}", rect.right - 72, y + 10, SMALL, GOLD)
            self.button("USE", (rect.right - 128, y + 4, 48, 30), lambda i=item: self.use_inventory_item(i))
            self.button("REMOVE", (rect.right - 75, y + 4, 68, 30), lambda i=item: self.remove_inventory_item(i), color=(72, 43, 38))
            y += 44
        self.button("CLOSE", (rect.x, rect.bottom - 42, 100, 34), lambda: setattr(self, "page", "overview"))

    def _set_filter(self, value):
        self.inv_filter = value.strip()

    def draw_tools(self, rect):
        self.text("TOOL MANAGEMENT", rect.x, rect.y, MED)
        y = rect.y + 48
        for key in ("Weapon", "Soft", "Hard", "Axe"):
            tool = self.player.tools.get(key)
            self.panel((rect.x, y, rect.width, 66), PANEL2, None, 8)
            self.label(key, rect.x + 12, y + 8)
            self.text(item_name(tool) if tool else "No tool equipped", rect.x + 12, y + 30, SMALL, TEXT if tool else MUTED)
            self.button("INSPECT", (rect.right - 190, y + 17, 78, 34), lambda k=key: self.inspect_tool(k), disabled=not tool)
            self.button("REMOVE", (rect.right - 103, y + 17, 90, 34), lambda k=key: self.remove_tool(k), disabled=not tool, color=(72, 43, 38))
            y += 76
        self.text("Equip tools from your inventory using USE.", rect.x, min(y + 5, rect.bottom - 22), TINY, MUTED)

    def draw_craft_page(self, rect):
        self.text("CRAFTING", rect.x, rect.y, MED)
        self.text("Recipes and ingredients are loaded directly from recipes.py.", rect.x, rect.y + 30, TINY, MUTED)
        self.button("OPEN CRAFT MENU", (rect.x, rect.y + 65, rect.width, 42), self.open_crafting, accent=True)
        y = rect.y + 125
        for recipe in recipe_module.recipes:
            if y > rect.bottom - 35:
                break
            self.text(item_name(recipe), rect.x + 4, y, SMALL)
            self.text("  ".join(f"{n}× {k}" for k, n in recipe.cost.items()), rect.x + 4, y + 18, TINY, MUTED, rect.width - 8)
            y += 48

    def draw_tile_page(self, rect):
        tile = self.selected_tile or self.world.get_tile(*self.player.position)
        self.text(f"TILE {tile.x+1} | {tile.y+1}", rect.x, rect.y, MED)
        in_range = tile_in_range(tile.position if hasattr(tile, "position") else (tile.x, tile.y),
                                 self.player.position, self.travel_range)
        self.text(f"Discovered: {tile.discovered}     Explored: {tile.explored}     In range: {in_range}", rect.x, rect.y + 31, TINY, MUTED)
        y = rect.y + 66
        self.label("Resource deposits", rect.x, y)
        y += 24
        if tile.resources:
            for name, amount in tile.resources.items():
                self.panel((rect.x, y, rect.width, 35), PANEL2, None, 6)
                self.text(f"{name}  •  Level {amount}", rect.x + 10, y + 9, SMALL)
                self.button("MINE", (rect.right - 78, y + 3, 68, 29), lambda n=name, t=tile: self.mine_resource(t, n),
                            disabled=(tile.x, tile.y) != tuple(self.player.position))
                y += 40
        else:
            self.text("No known deposits.", rect.x, y, TINY, MUTED)
            y += 24
        for title, collection, kind in [
            ("Structures", tile.structures, "structure"),
            ("Buildings", tile.buildings, "building"),
            ("Machines", tile.machines, "machine"),
        ]:
            self.label(title, rect.x, y + 4)
            y += 27
            if collection:
                for obj in collection:
                    if y > rect.bottom - 145:
                        break
                    self.panel((rect.x, y, rect.width, 34), PANEL2, None, 6)
                    self.text(item_name(obj), rect.x + 10, y + 8, SMALL)
                    self.button("OPEN", (rect.right - 75, y + 3, 65, 28), lambda o=obj, k=kind, t=tile: self.open_tile_object(t, k, o),
                                disabled=(tile.x, tile.y) != tuple(self.player.position))
                    y += 39
            else:
                self.text("None", rect.x, y, TINY, MUTED)
                y += 22
        # Actions fixed at bottom
        by = rect.bottom - 91
        self.button("TRAVEL HERE", (rect.x, by, 130, 36), lambda t=tile: self.travel_to(t), disabled=not in_range or (tile.x, tile.y) == self.player.position)
        self.button("EXPLORE", (rect.x + 140, by, 105, 36), lambda t=tile: self.explore_tile(t), disabled=tile.explored or (tile.x, tile.y) != self.player.position)
        self.button("MARK / UNMARK", (rect.x + 255, by, 135, 36), lambda t=tile: self.toggle_mark(t))

    # ---------- UI interactions ----------
    def rest(self):
        if not self.player or self.sleep:
            return
        tile = self.world.get_tile(*self.player.position)
        recovered, events = self.player.sleep(self.day, tile)
        self.day += 1
        run_machines(self.world)
        lines = [(1300, "Night falls over the jungle.", MUTED, FONT),
                 (3300, "Insects hum in the dark...", MUTED, FONT),
                 (5300, "You close your eyes.", TEXT, FONT)]
        at = 7400
        for ev in (events or ["The night passes quietly."]):
            lines.append((at, str(ev), GOLD, FONT))
            at += 2800
        dawn = at + 300
        lines.append((dawn, "Dawn breaks over the jungle.", TEXT, FONT))
        lines.append((dawn + 2200, f"DAY {self.day}", GOLD, MED))
        lines.append((dawn + 3200, f"Stamina restored: +{recovered:g}", GREEN, FONT))
        self.sleep = {"start": pygame.time.get_ticks(), "lines": lines, "dawn": dawn,
                      "total": dawn + 5800, "recovered": recovered}

    def end_sleep(self):
        if self.sleep:
            self.notify(f"You slept. +{self.sleep['recovered']:g} stamina. Day {self.day}.", 4)
        self.sleep = None

    def draw_sleep(self):
        s = self.sleep
        e = pygame.time.get_ticks() - s["start"]
        if e >= s["total"]:
            self.end_sleep()
            return
        night, dawn_col = (4, 8, 16), (70, 52, 44)
        dp = min(1.0, max(0.0, (e - s["dawn"]) / 2500))
        bg = lerp_color(night, dawn_col, dp)
        layer = pygame.Surface((W, H))
        layer.fill(bg)
        for i in range(80):
            sx = (i * 977) % W
            sy = (i * 619) % int(H * 0.7)
            b = (0.35 + 0.65 * abs(math.sin(e / 700 + i))) * (1 - dp)
            pygame.draw.rect(layer, lerp_color(bg, (225, 230, 245), b), (sx, sy, 2, 2))
        p = min(1.0, e / max(1, s["dawn"]))
        mx, my = int(W * (0.12 + 0.76 * p)), int(H * 0.30 - math.sin(math.pi * p) * H * 0.15)
        pygame.draw.circle(layer, lerp_color(bg, (215, 220, 235), 1 - dp), (mx, my), 34)
        pygame.draw.circle(layer, bg, (mx + 14, my - 8), 30)
        if dp > 0:
            sun_y = int(H * 0.92 - dp * H * 0.28)
            pygame.draw.circle(layer, lerp_color(bg, (240, 170, 90), dp * 0.55), (W // 2, sun_y), 150)
            pygame.draw.circle(layer, lerp_color(bg, (255, 215, 140), dp), (W // 2, sun_y), 62)
        shown = [ln for ln in s["lines"] if e >= ln[0]]
        y = int(H * 0.50 - len(s["lines"]) * 17)
        for idx, (when, line, color, font) in enumerate(shown):
            k = min(1.0, (e - when) / 800)
            if idx < len(shown) - 1:
                k *= 0.6
            img = font.render(line, True, lerp_color(bg, color, k))
            layer.blit(img, img.get_rect(center=(W // 2, y + idx * 38)))
        hint = TINY.render("Click or press any key to skip", True, lerp_color(bg, MUTED, 0.6))
        layer.blit(hint, hint.get_rect(center=(W // 2, H - 24)))
        if e < 1000:
            layer.set_alpha(int(255 * e / 1000))
        elif e > s["total"] - 1500:
            layer.set_alpha(int(255 * (s["total"] - e) / 1500))
        screen.blit(layer, (0, 0))

    def open_debug(self):
        self.choose("DEBUG MENU", data.debug_options, self.debug_action, "Cheat menu.")

    def debug_action(self, choice):
        p = self.player
        if choice == "Add Items":
            self.ask("ADD ITEMS", "Item name", self._debug_item)
        elif choice == "Restore Stamina":
            p.endurance = p.max_endurance
            self.notify("Stamina restored.")
            self.open_debug()
        elif choice == "Set Max Stamina":
            self.ask("SET MAX STAMINA", "New max stamina", self._debug_max, str(p.max_endurance))
        elif choice == "Teleport":
            self.ask("TELEPORT", "X Y (as shown on screen)", self._debug_teleport, "1 1")
        else:
            self.close_modal()

    def _debug_item(self, name):
        name = name.strip()
        if not name:
            self.open_debug()
            return
        self.ask("ADD ITEMS", f"Amount of {name}", lambda v: self._debug_add(name, v), "1")

    def _debug_add(self, name, value):
        try:
            self.player.inventory.add(name, int(value))
            self.notify(f"Added {int(value)}x {name}.")
        except ValueError:
            self.notify("Amount must be a number.")
        self.open_debug()

    def _debug_max(self, value):
        try:
            self.player.max_endurance = int(value)
            self.notify(f"Max stamina set to {int(value)}.")
        except ValueError:
            self.notify("Enter a whole number.")
        self.open_debug()

    def _debug_teleport(self, value):
        nums = re.findall(r"\d+", value)
        if len(nums) >= 2:
            x, y = int(nums[0]) - 1, int(nums[1]) - 1
            if 0 <= x < self.world.width and 0 <= y < self.world.height:
                self.player.position = (x, y)
                tile = self.world.get_tile(x, y)
                tile.discovered = True
                self.selected_tile = tile
                self.notify(f"Teleported to {x+1} | {y+1}.")
            else:
                self.notify("Outside the world.")
        else:
            self.notify("Enter two numbers, e.g. 5 7.")
        self.open_debug()

    def travel_to(self, tile):
        if not tile_in_range((tile.x, tile.y), self.player.position, self.travel_range):
            self.notify("That tile is out of range.")
            return
        if self.player.endurance < 2:
            self.notify("Not enough stamina to travel.")
            return
        self.confirm("TRAVEL TO TILE?", f"Travel to {tile.x+1} | {tile.y+1}? Cost: 2 stamina.",
                     lambda: self._do_travel(tile))

    def _do_travel(self, tile):
        self.add_fx("travel", **{"from": self.player.position, "to": (tile.x, tile.y), "dur": 900})
        self.player.position = (tile.x, tile.y)
        tile.discovered = True
        self.player.endurance -= 2
        self.selected_tile = tile
        self.page = "tile"
        self.close_modal()
        self.notify(f"You travelled to {tile.x+1} | {tile.y+1}.")

    def explore_tile(self, tile):
        if tile.explored:
            self.notify("Tile already explored.")
            return
        if (tile.x, tile.y) != self.player.position:
            self.notify("You must be standing on this tile to explore it.")
            return
        if self.player.endurance <= 0:
            self.notify("You are too tired for this.")
            return
        supply = inventory_check(data.supplies, self.player.inventory)
        if not supply:
            self.notify("Exploring requires one supply resource.")
            return
        self.confirm("EXPLORE THE JUNGLE?", f"Consume 1× {supply} and explore this tile.",
                     lambda: self._do_explore(tile, supply))

    def _do_explore(self, tile, supply):
        if self.player.inventory.remove(supply, 1):
            found = tile.explore(self.player.position)
            self.add_fx("ring", at=(tile.x, tile.y), dur=1100)
            self.close_modal()
            self.notify("Exploration complete. Found: " + (", ".join(found) if found else "nothing new") + ".", 4)

    def toggle_mark(self, tile):
        tile.marked = not tile.marked
        self.notify("Tile marked." if tile.marked else "Mark removed.")

    def display_tile(self, tile):
        details = []
        details += [f"Resource: {k} — Level {v}" for k, v in tile.resources.items()]
        details += [f"Structure: {o.name}" for o in tile.structures]
        details += [f"Building: {o.name}" for o in tile.buildings]
        details += [f"Machine: {o.name}" for o in tile.machines]
        self.open_modal("TILE CONTENT", [(line, line) for line in (details or ["Nothing here."])], "Contents of selected tile.", lambda _: None)

    def mine_resource(self, tile, mineral):
        if (tile.x, tile.y) != tuple(self.player.position):
            self.notify("You must be standing on this tile.")
            return
        if self.player.endurance <= 0:
            self.notify("You are too tired to mine.")
            return
        if mineral in data.resource_deposits_soft:
            tool = self.player.tools.get("Soft")
        elif mineral in data.resource_deposits_hard:
            tool = self.player.tools.get("Hard")
        else:
            tool = None
        if not tool:
            self.notify("You do not have a suitable tool equipped.")
            return
        if tool.broken:
            self.notify("That tool is broken.")
            return
        if mineral not in tool.tier:
            self.notify("Your equipped tool cannot mine this deposit.")
            return
        tool.usage()
        self.player.endurance -= 1
        self.player.inventory.add(mineral, tool.power)
        self.notify(f"Mined {tool.power}× {mineral}.")

    def collect_menu(self):
        choices = data.jungle_resources + data.jungle_resources_hard
        self.choose("COLLECT JUNGLE RESOURCES", choices, self.collect_resource,
                    "Choose a resource to gather.")

    def collect_resource(self, resource):
        if resource == "QUIT":
            self.close_modal()
            return
        if self.player.endurance <= 0:
            self.notify("You are too tired to gather resources.")
            return
        if resource in data.jungle_resources:
            import random
            amount = random.randint(1, 3)
            self.player.endurance -= 1
            self.player.inventory.add(resource, amount)
            self.close_modal()
            self.notify(f"Collected {amount}× {resource}.")
        elif resource in data.jungle_resources_hard:
            tool = self.player.tools.get("Axe")
            if not tool:
                self.notify("You need a capable axe equipped.")
            elif tool.broken:
                self.notify("Your axe is broken.")
            elif resource not in tool.tier:
                self.notify("Your axe cannot gather this resource.")
            else:
                tool.usage()
                self.player.endurance -= 1
                self.player.inventory.add(resource, tool.power)
                self.close_modal()
                self.notify(f"Gathered {tool.power}× {resource}.")

    def open_inventory(self):
        self.page = "inventory"

    def use_inventory_item(self, item):
        inv = self.player.inventory
        if item not in inv.items:
            return
        if not hasattr(item, "use"):
            self.notify("This item cannot be used directly.")
            return
        if isinstance(item, objects.ToolHead):
            self.confirm(f"CRAFT {item_name(item).upper()}?", "Cost:\n2x String\n3x Stick",
                         lambda: self._craft_tool_head(item))
            return
        tile = self.world.get_tile(*self.player.position)
        before = len(tile.buildings) + len(tile.machines)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                item.use(self.player, self.world)
        except Exception as exc:
            self.notify(f"Could not use item: {exc}")
            return
        after = len(tile.buildings) + len(tile.machines)
        if isinstance(item, objects.PlaceableItem):
            if after > before:
                if item in inv.items:
                    inv.remove(item, 1)
                self.notify(f"Placed {item_name(item)}.")
            else:
                self.notify(f"{item_name(item)} cannot be placed.")
        else:
            if item in inv.items:
                inv.remove(item, 1)
            self.notify(f"Used {item_name(item)}.")

    def _craft_tool_head(self, item):
        inv = self.player.inventory
        self.close_modal()
        if inv.has_materials({"String": 2, "Stick": 3}):
            inv.remove("String", 2)
            inv.remove("Stick", 3)
            inv.add(item.tool)
            inv.remove(item, 1)
            self.notify(f"Crafted {item_name(item.tool)}.")
        else:
            self.notify("You need 2x String and 3x Stick.")

    def remove_inventory_item(self, item):
        amount = self.player.inventory.items.get(item, 0)
        self.ask("REMOVE ITEM", f"Amount to remove (max {amount})", lambda value: self._remove_amount(item, value))

    def _remove_amount(self, item, value):
        try:
            amount = int(value)
            if amount <= 0 or not self.player.inventory.remove(item, amount):
                self.notify("Invalid amount.")
            else:
                self.notify(f"Removed {amount}× {item_name(item)}.")
        except ValueError:
            self.notify("Enter a whole number.")

    def inspect_tool(self, key):
        tool = self.player.tools.get(key)
        if not tool:
            return
        detail = f"Tool type: {tool.tool_type}\nUses left: {tool.uses}\nTier: {tool.tier}\nPower: {tool.power}\nDescription: {tool.description}"
        self.open_modal(f"{item_name(tool)} — SPECS", [(line, line) for line in detail.splitlines()], "Equipped tool details.", lambda _: None)

    def remove_tool(self, key):
        tool = self.player.tools.get(key)
        if tool:
            self.player.inventory.add(tool)
            self.player.tools[key] = None
            self.notify(f"{item_name(tool)} moved to inventory.")

    # ---------- Crafting ----------
    def open_crafting(self):
        tile = self.world.get_tile(*self.player.position)
        crafters = [b for b in tile.buildings if getattr(b, "type", None) == "Crafter"]
        if crafters:
            options = ["Manual"] + crafters
            self.choose("SELECT CRAFTER", options, lambda v: self.show_recipes(recipe_module.recipes if v == "Manual" else v.recipes),
                        "Choose manual crafting or a station on this tile.")
        else:
            self.show_recipes(recipe_module.recipes)

    def show_recipes(self, recipe_list):
        self.recipe_list = recipe_list
        self.choose("CRAFTING RECIPES", recipe_list, self.select_recipe,
                    "Recipes are read from the selected recipe list.",
                    [f"{r.name} — {r.item_count}× {item_name(r.item)}" for r in recipe_list])

    def select_recipe(self, recipe):
        if recipe == "QUIT":
            self.close_modal()
            return
        cost = "\n".join(f"{amount}× {name}" for name, amount in recipe.cost.items())
        self.confirm(f"CRAFT {recipe.name}?", f"Produces {recipe.item_count}× {item_name(recipe.item)}\n\nRequired:\n{cost}\n\n{recipe.description}",
                     lambda: self.craft_recipe(recipe))

    def craft_recipe(self, recipe):
        inv = self.player.inventory
        if not inv.has_materials(recipe.cost):
            self.notify("Not enough resources.")
            self.close_modal()
            return
        for material, amount in recipe.cost.items():
            inv.remove(material, amount)
        inv.add(recipe.item, recipe.item_count)
        self.close_modal()
        self.notify(f"Crafted {recipe.item_count}× {item_name(recipe.item)}.")

    # ---------- Tile objects, storage and machines ----------
    def open_tile_object(self, tile, kind, obj):
        if (tile.x, tile.y) != tuple(self.player.position):
            self.notify("You must be standing on this tile.")
            return
        if kind == "structure":
            if obj.name == "Your Truck":
                options = data.truck_options
            else:
                options = data.car_options
            self.choose(obj.name.upper(), options, lambda choice: self.structure_action(tile, obj, choice),
                        "Structure actions.")
        elif kind == "building":
            options = list(data.buildable_options)
            if getattr(obj, "type", "") == "Crafter" and getattr(obj, "fuel", False):
                options = ["Refuel"] + options
            self.choose(obj.name.upper(), options, lambda choice: self.building_action(tile, obj, choice),
                        f"Building type: {obj.type}")
        elif kind == "machine":
            self.choose(obj.name.upper(), data.machine_options,
                        lambda choice: self.machine_action(tile, obj, choice),
                        "Machine inventory and maintenance.")

    def structure_action(self, tile, obj, choice):
        if choice == "Close":
            self.close_modal()
        elif choice == "Open Inventory":
            self.open_transfer([self.player.inventory, obj.loot], ["Player", obj.name])
        elif choice == "Remove":
            self.confirm("REMOVE STRUCTURE?", f"Remove {obj.name} from this tile?", lambda: self._remove_structure(tile, obj))
        elif choice == "Repair Truck":
            requirements = data.truck_repair_requirements
            detail = "\n".join(f"{amount}× {name}" for name, amount in requirements.items())
            self.confirm("REPAIR YOUR TRUCK?", "Required parts:\n" + detail, lambda: self.repair_truck(requirements))

    def _remove_structure(self, tile, obj):
        if obj in tile.structures:
            tile.structures.remove(obj)
        self.close_modal()
        self.notify(f"Removed {obj.name}.")

    def repair_truck(self, requirements):
        if not self.player.inventory.has_materials(requirements):
            self.notify("You do not have enough materials to repair the truck.")
            self.close_modal()
            return
        for material, amount in requirements.items():
            self.player.inventory.remove(material, amount)
        self.close_modal()
        self.confirm("VICTORY", "You drive off into the wild, never to return.\n\nVICTORY!", self.quit_to_menu)

    def building_action(self, tile, obj, choice):
        if choice == "Close":
            self.close_modal()
        elif choice == "Remove":
            self.confirm("REMOVE BUILDING?", f"Remove {obj.name}?", lambda: self._remove_building(tile, obj))
        elif choice == "Refuel":
            fuel_items = {k: v for k, v in self.player.inventory.items.items() if k in data.fuel_values}
            if not fuel_items:
                self.notify("No fuel items in inventory.")
                return
            keys = list(fuel_items)
            self.choose("ADD FUEL", keys, lambda item: self._add_fuel(obj, item),
                        "Fuel values are taken from data.py.",
                        [f"{k} — {fuel_items[k]} available, +{data.fuel_values[k]} fuel" for k in keys])
        elif choice == "Interact":
            if obj.type == "Crafter":
                if obj.fuel and obj.rem_fuel <= 0:
                    self.notify("Not enough fuel.")
                    return
                if obj.fuel:
                    obj.rem_fuel -= 1
                self.show_recipes(obj.recipes)
            elif obj.type == "Chest":
                self.open_transfer([self.player.inventory, obj.inventory], ["Player", obj.name])
            else:
                # Bed's original interaction is only a joke message; no state change.
                self.notify("You try to interact with it. It is, in fact, a bed.")

    def _add_fuel(self, building, item):
        if self.player.inventory.remove(item, 1):
            building.rem_fuel += data.fuel_values[item]
            self.close_modal()
            self.notify(f"Added {item}: +{data.fuel_values[item]} fuel.")

    def _remove_building(self, tile, obj):
        if obj in tile.buildings:
            tile.buildings.remove(obj)
            if getattr(obj, "item", None):
                self.player.inventory.add(obj.item)
        self.close_modal()
        self.notify(f"Removed {obj.name}.")

    def machine_action(self, tile, obj, choice):
        if choice == "Close":
            self.close_modal()
        elif choice == "Open Inventory":
            self.open_transfer([self.player.inventory, obj.buffer], ["Player", obj.name])
        elif choice == "Remove":
            self.confirm("REMOVE MACHINE?", f"Remove {obj.name}?", lambda: self._remove_machine(tile, obj))

    def _remove_machine(self, tile, obj):
        if obj in tile.machines:
            tile.machines.remove(obj)
            if getattr(obj, "item", None):
                self.player.inventory.add(obj.item)
        self.close_modal()
        self.notify(f"Removed {obj.name}.")

    # Transfer UI
    def open_transfer(self, inventories, names):
        self.transfer_inventories = inventories
        self.transfer_names = names
        self.transfer_source = 0
        self.choose_transfer_item()

    def choose_transfer_item(self):
        longest = max((len(inv.items) for inv in self.transfer_inventories), default=0)
        self.modal = {"title": "INVENTORY TRANSFER", "type": "transfer", "cancel": True,
                      "scroll": 0, "rows": [None] * longest}

    def pick_transfer_item(self, value):
        if value is None:
            self.close_modal()
            return
        self.transfer_source, item = value
        self.ask_transfer_amount(item)

    def ask_transfer_amount(self, item):
        source = self.transfer_inventories[self.transfer_source]
        maximum = source.items.get(item, 0)
        self.ask("TRANSFER " + item_name(item).upper(), f"Amount (max {maximum})",
                 lambda value: self.select_transfer_target(item, value), "1")

    def select_transfer_target(self, item, value):
        try:
            amount = int(value)
        except ValueError:
            self.notify("Amount must be a number.")
            self.choose_transfer_item()
            return
        if amount <= 0:
            self.notify("Amount must be positive.")
            self.choose_transfer_item()
            return
        targets = [i for i in range(len(self.transfer_inventories)) if i != self.transfer_source]
        if len(targets) == 1:
            self.do_transfer(item, amount, targets[0])
            return
        self.choose("TRANSFER TO", targets, lambda target: self.do_transfer(item, amount, target),
                    "Choose the destination inventory.",
                    [self.transfer_names[i] for i in targets])

    def do_transfer(self, item, amount, target_index):
        source = self.transfer_inventories[self.transfer_source]
        target = self.transfer_inventories[target_index]
        if source.transfer(target, item, amount):
            self.notify(f"Moved {amount}x {item_name(item)} to {self.transfer_names[target_index]}.")
        else:
            self.notify("Transfer failed: not enough items or no space.")
        self.choose_transfer_item()

    # ---------- Modal rendering ----------
    def draw_modal(self):
        self.modal_start = len(self.buttons)
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 175))
        screen.blit(shade, (0, 0))
        box_w = min(900 if self.modal.get("type") == "transfer" else 650, W - 90)
        box_h = min(600, H - 90)
        rect = pygame.Rect((W - box_w) // 2, (H - box_h) // 2, box_w, box_h)
        self.panel(rect, (24, 36, 30), GREEN_DARK, 16)
        self.text(self.modal.get("title", "SELECT"), rect.x + 24, rect.y + 20, MED)
        if self.modal.get("type") == "input":
            self.text(self.input_label, rect.x + 25, rect.y + 85, SMALL, MUTED)
            pygame.draw.rect(screen, PANEL2, (rect.x + 24, rect.y + 120, rect.width - 48, 48), border_radius=8)
            self.text(self.input_text + ("|" if pygame.time.get_ticks() % 1000 < 500 else ""), rect.x + 38, rect.y + 135, FONT)
            self.button("SAVE / CONFIRM", (rect.right - 210, rect.bottom - 65, 180, 42), self.submit_input, accent=True)
            self.button("CANCEL", (rect.x + 25, rect.bottom - 65, 110, 42), self.close_modal)
            return
        if self.modal.get("type") == "confirm":
            detail = self.modal.get("detail", "")
            yy = rect.y + 75
            for line in str(detail).splitlines():
                self.text(line, rect.x + 25, yy, SMALL, MUTED, rect.width - 50)
                yy += 23
            self.button("CONFIRM", (rect.right - 220, rect.bottom - 65, 190, 42), self.modal["callback"], accent=True)
            self.button("CANCEL", (rect.x + 25, rect.bottom - 65, 120, 42), self.close_modal)
            return
        if self.modal.get("type") == "transfer":
            self.draw_transfer(rect)
            return
        subtitle = self.modal.get("subtitle", "")
        self.text(subtitle, rect.x + 25, rect.y + 53, TINY, MUTED, rect.width - 50)
        rows = self.modal.get("rows", [])
        top = rect.y + 88
        row_h = 42
        visible = max(1, (rect.height - 165) // row_h)
        start = self.modal.get("scroll", 0)
        for index, (label, value) in enumerate(rows[start:start + visible]):
            yy = top + index * row_h
            self.button(label, (rect.x + 24, yy, rect.width - 48, 35),
                        lambda v=value: self.modal_select(v), color=PANEL2)
        self.button("CLOSE", (rect.x + 24, rect.bottom - 58, 105, 38), self.close_modal)

    def draw_transfer(self, rect):
        invs, names = self.transfer_inventories, self.transfer_names
        n = len(invs)
        gap = 28
        col_w = (rect.width - 48 - gap * (n - 1)) // n
        self.text("Click an item to move it to the other side.", rect.x + 25, rect.y + 53, TINY, MUTED)
        top = rect.y + 130
        row_h = 40
        visible = max(1, (rect.bottom - 80 - top) // row_h)
        start = self.modal.get("scroll", 0)
        for c, inv in enumerate(invs):
            x = rect.x + 24 + c * (col_w + gap)
            self.text(names[c].upper(), x, rect.y + 80, FONT, GOLD, col_w)
            cap = getattr(inv, "capacity", None)
            self.text(f"{inv.count()}" + (f" / {cap} slots" if cap else " items"), x, rect.y + 104, TINY, MUTED)
            pygame.draw.line(screen, LINE, (x, rect.y + 122), (x + col_w, rect.y + 122), 1)
            if c > 0:
                lx = x - gap // 2
                pygame.draw.line(screen, LINE, (lx, rect.y + 78), (lx, rect.bottom - 80), 1)
            entries = list(inv.items.items())
            if not entries:
                self.text("Empty", x, top + 8, SMALL, MUTED)
            for r, (item, amount) in enumerate(entries[start:start + visible]):
                self.button(f"{item_name(item)}  x{amount}", (x, top + r * row_h, col_w, 34),
                            lambda i=c, it=item: self.pick_transfer_item((i, it)), color=PANEL2)
        self.button("CLOSE", (rect.x + 24, rect.bottom - 58, 105, 38), self.close_modal)

    def modal_select(self, value):
        callback = self.modal.get("on_select")
        if callback:
            callback(value)
        else:
            self.close_modal()

    def submit_input(self):
        callback = self.input_callback
        value = self.input_text
        self.close_modal()
        if callback:
            callback(value)


if __name__ == "__main__":
    print("Starting GUI...")
    try:
        JungleGUI().run()
    except BaseException:
        traceback.print_exc()
        pygame.quit()
        input("The GUI stopped because of an error. Press Enter to close...")
    else:
        print("GUI closed normally.")
