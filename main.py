"""
WorldAdventureGame - Adventure Game GUI (Tkinter)

Run:
  python main.py

What you get:
- Start screen with a background image
- Room view (name, description, clickable doors)
- Command box + scrolling log
- Commands:
    look
    help
    enter <room>
    add <room> | <description>
    connect <room_from> <room_to>
    quit

Notes:
- Tkinter ships with most Python installs.
- This is a lightweight, beginner-friendly "rooms + connections" adventure engine.
"""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText


# -----------------------------
# World setup
# -----------------------------
def make_default_world() -> dict:
    BAR = {"description": "You are in a dark sleazy bar. The air smells like stale beer.", "connections": ["sauna", "gym"]}
    SAUNA = {"description": "You are in the sauna. Steam wraps around you like a heavy blanket.", "connections": ["bar"]}
    GYM = {"description": "You are in a sweaty gym. Dumbbells clink and a fan rattles overhead.", "connections": ["bar"]}

    return {
        "rooms": {"bar": BAR, "sauna": SAUNA, "gym": GYM},
        "room": "bar",
    }


# -----------------------------
# Core world helpers
# -----------------------------
def room_exists(world_: dict, room_name: str) -> bool:
    return room_name in world_.get("rooms", {})


def description(world_: dict, room_name: str) -> str:
    return world_["rooms"][room_name]["description"]


def connections(world_: dict, room_name: str) -> list[str]:
    return list(world_["rooms"][room_name]["connections"])


def format_doors(world_: dict, room_name: str) -> str:
    doors = connections(world_, room_name)
    return ", ".join(doors) if doors else "(none)"


def add_room(world_: dict, room_name: str, room_description: str) -> tuple[bool, str]:
    """Return (success, message)."""
    room_name = room_name.strip().lower()
    if not room_name:
        return False, "Error: Room name cannot be empty."
    if room_exists(world_, room_name):
        return False, f"Error: Room '{room_name}' already exists. Suggestion: use a different name."

    world_["rooms"][room_name] = {"description": room_description, "connections": []}
    return True, (
        f"Room '{room_name}' added.\n"
        f"Description set to: {room_description}\n"
        "Next step: connect it using: connect <room_from> <room_to>"
    )


def connect_rooms(world_: dict, room_from: str, room_to: str) -> tuple[bool, str]:
    """Return (success, message). Bidirectional connection."""
    room_from = room_from.strip().lower()
    room_to = room_to.strip().lower()

    missing = [r for r in (room_from, room_to) if not room_exists(world_, r)]
    if missing:
        return False, (
            f"Error: These room(s) do not exist: {', '.join(missing)}\n"
            "Suggestion: Create missing rooms with: add <room> | <description>"
        )

    # add connections without duplicates
    if room_to not in world_["rooms"][room_from]["connections"]:
        world_["rooms"][room_from]["connections"].append(room_to)
    if room_from not in world_["rooms"][room_to]["connections"]:
        world_["rooms"][room_to]["connections"].append(room_from)

    return True, (
        f"Connected '{room_from}' <-> '{room_to}' (two-way).\n"
        f"Doors from '{room_from}': {format_doors(world_, room_from)}\n"
        f"Doors from '{room_to}': {format_doors(world_, room_to)}"
    )


def move(world_: dict, destination: str) -> tuple[bool, str]:
    """Return (success, message)."""
    destination = destination.strip().lower()
    current = world_["room"]

    if not room_exists(world_, destination):
        return False, (
            f"Error: Room '{destination}' does not exist.\n"
            f"Suggestion: Try one of these rooms: {', '.join(sorted(world_['rooms'].keys()))}\n"
            "Tip: Use 'look' to see available doors from your current room."
        )

    possible = connections(world_, current)
    if destination in possible:
        world_["room"] = destination
        return True, (
            f"You move from '{current}' to '{destination}'.\n"
            f"{description(world_, destination)}\n"
            f"Doors: {format_doors(world_, destination)}"
        )

    return False, (
        f"Error: You can't go to '{destination}' from '{current}'.\n"
        f"Suggestion: From '{current}', you can enter: {format_doors(world_, current)}\n"
        "Tip: Click a door button, or type: enter <room>"
    )


# -----------------------------
# GUI Application
# -----------------------------
class AdventureGUI(tk.Tk):
    def __init__(self, world_: dict, assets_dir: str):
        super().__init__()
        self.world = world_
        self.assets_dir = assets_dir

        self.title("WorldAdventureGame")
        self.geometry("980x640")
        self.minsize(860, 540)

        self._apply_style()

        container = ttk.Frame(self, padding=0)
        container.pack(fill="both", expand=True)

        self.start_screen = ttk.Frame(container)
        self.game_screen = ttk.Frame(container)

        for frame in (self.start_screen, self.game_screen):
            frame.place(relx=0, rely=0, relwidth=1, relheight=1)

        self._build_start_screen()
        self._build_game_screen()

        self.show_start()

    # ---- Style ----
    def _apply_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TButton", padding=8)
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"))
        style.configure("SubTitle.TLabel", font=("Segoe UI", 11))
        style.configure("RoomTitle.TLabel", font=("Segoe UI", 16, "bold"))
        style.configure("Heading.TLabel", font=("Segoe UI", 11, "bold"))

    # ---- Screens ----
    def show_start(self):
        self.start_screen.tkraise()

    def show_game(self):
        self.game_screen.tkraise()
        self.log("[START] Welcome to WorldAdventureGame.")
        self.log("Type 'help' for commands or click a door button to move.")
        self.render_room()
        self.cmd_entry.focus_set()

    # ---- Start Screen ----
    def _build_start_screen(self):
        self.start_screen.columnconfigure(0, weight=1)
        self.start_screen.rowconfigure(0, weight=1)

        # Use Canvas so we can draw an image background easily.
        self.start_canvas = tk.Canvas(self.start_screen, highlightthickness=0)
        self.start_canvas.grid(row=0, column=0, sticky="nsew")

        # Load background image (PNG) if available.
        self.bg_img = None
        bg_path = os.path.join(self.assets_dir, "adventure_game_play.png")
        if os.path.exists(bg_path):
            try:
                self.bg_img = tk.PhotoImage(file=bg_path)
            except Exception:
                self.bg_img = None

        def redraw(_evt=None):
            self.start_canvas.delete("all")
            w = self.start_canvas.winfo_width()
            h = self.start_canvas.winfo_height()

            if self.bg_img:
                # Center image (no scaling; keeps it simple & reliable cross-platform)
                self.start_canvas.create_image(w // 2, h // 2, image=self.bg_img, anchor="center")
                # Add a subtle overlay for readability
                self.start_canvas.create_rectangle(0, 0, w, h, fill="#000000", stipple="gray50", outline="")
            else:
                self.start_canvas.create_rectangle(0, 0, w, h, fill="#1f2937", outline="")

            self.start_canvas.create_text(
                w // 2,
                int(h * 0.25),
                text="WorldAdventureGame",
                fill="white",
                font=("Segoe UI", 28, "bold"),
            )
            self.start_canvas.create_text(
                w // 2,
                int(h * 0.33),
                text="A tiny rooms-and-doors adventure (GUI).",
                fill="white",
                font=("Segoe UI", 12),
            )

            # Place buttons using window items
            btn_frame = ttk.Frame(self.start_canvas, padding=10)
            ttk.Button(btn_frame, text="Start Game", command=self.show_game).grid(row=0, column=0, sticky="we", pady=4)
            ttk.Button(btn_frame, text="Quit", command=self.destroy).grid(row=1, column=0, sticky="we", pady=4)
            btn_frame.columnconfigure(0, weight=1)

            self.start_canvas.create_window(w // 2, int(h * 0.55), window=btn_frame, anchor="center")

        self.start_canvas.bind("<Configure>", redraw)

    # ---- Game Screen ----
    def _build_game_screen(self):
        # Layout: left panel (room info + door buttons), right panel (log + command)
        self.game_screen.columnconfigure(0, weight=1)
        self.game_screen.columnconfigure(1, weight=2)
        self.game_screen.rowconfigure(0, weight=1)

        self.left = ttk.Frame(self.game_screen, padding=12)
        self.left.grid(row=0, column=0, sticky="nsew")
        self.left.rowconfigure(3, weight=1)
        self.left.columnconfigure(0, weight=1)

        self.room_title = ttk.Label(self.left, text="", style="RoomTitle.TLabel")
        self.room_title.grid(row=0, column=0, sticky="w", pady=(0, 8))

        self.room_desc = ttk.Label(self.left, text="", wraplength=340, justify="left")
        self.room_desc.grid(row=1, column=0, sticky="we", pady=(0, 10))

        doors_label = ttk.Label(self.left, text="Doors (click to enter):", style="Heading.TLabel")
        doors_label.grid(row=2, column=0, sticky="w", pady=(0, 6))

        self.doors_frame = ttk.Frame(self.left)
        self.doors_frame.grid(row=3, column=0, sticky="nsew")
        self.doors_frame.columnconfigure(0, weight=1)

        # quick actions
        self.actions_frame = ttk.Frame(self.left)
        self.actions_frame.grid(row=4, column=0, sticky="we", pady=(12, 0))
        self.actions_frame.columnconfigure(0, weight=1)
        self.actions_frame.columnconfigure(1, weight=1)

        ttk.Button(self.actions_frame, text="Look", command=self.on_look).grid(row=0, column=0, sticky="we", padx=(0, 6))
        ttk.Button(self.actions_frame, text="Help", command=self.on_help).grid(row=0, column=1, sticky="we", padx=(6, 0))

        self.right = ttk.Frame(self.game_screen, padding=12)
        self.right.grid(row=0, column=1, sticky="nsew")
        self.right.rowconfigure(1, weight=1)
        self.right.columnconfigure(0, weight=1)

        log_label = ttk.Label(self.right, text="Game Log", style="Heading.TLabel")
        log_label.grid(row=0, column=0, sticky="w")

        self.log_box = ScrolledText(self.right, height=20, wrap="word", state="disabled")
        self.log_box.grid(row=1, column=0, sticky="nsew", pady=(6, 10))

        cmd_frame = ttk.Frame(self.right)
        cmd_frame.grid(row=2, column=0, sticky="we")
        cmd_frame.columnconfigure(0, weight=1)

        self.cmd_entry = ttk.Entry(cmd_frame)
        self.cmd_entry.grid(row=0, column=0, sticky="we")
        self.cmd_entry.bind("<Return>", self.on_command_enter)

        ttk.Button(cmd_frame, text="Run", command=self.run_command).grid(row=0, column=1, padx=(8, 0))

        hint = ttk.Label(
            self.right,
            text="Examples: enter sauna | look | add pool | You are in a warm pool. | connect bar pool | quit",
            foreground="#555555",
            wraplength=560,
            justify="left",
        )
        hint.grid(row=3, column=0, sticky="w", pady=(8, 0))

    # ---- Logging + render ----
    def log(self, message: str):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", message.strip() + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def render_room(self):
        """Update room title/description and rebuild door buttons."""
        current = self.world["room"]
        self.room_title.config(text=f"Room: {current}")
        self.room_desc.config(text=description(self.world, current))

        # clear existing door buttons
        for child in self.doors_frame.winfo_children():
            child.destroy()

        doors = connections(self.world, current)
        if not doors:
            ttk.Label(self.doors_frame, text="(No doors from here.)").grid(row=0, column=0, sticky="w")
            return

        for i, door in enumerate(doors):
            btn = ttk.Button(self.doors_frame, text=f"Enter {door}", command=lambda d=door: self.on_click_door(d))
            btn.grid(row=i, column=0, sticky="we", pady=3)

    # ---- UI callbacks ----
    def on_click_door(self, destination: str):
        ok, msg = move(self.world, destination)
        self.log("[ACTION] Click door")
        self.log(msg)
        if ok:
            self.render_room()
        else:
            self.log("Suggestion: Type 'help' to see all commands.")

    def on_look(self):
        current = self.world["room"]
        self.log("[ACTION] Look")
        self.log(description(self.world, current))
        self.log(f"Doors: {format_doors(self.world, current)}")

    def on_help(self):
        self.log("[ACTION] Help")
        self.log(
            "Commands:\n"
            "  look\n"
            "  help\n"
            "  enter <room>\n"
            "  add <room> | <description>\n"
            "  connect <room_from> <room_to>\n"
            "  quit\n"
            "Tips:\n"
            "  - You can also just click door buttons.\n"
            "  - Use 'look' if you're unsure where you are."
        )

    def on_command_enter(self, _event):
        self.run_command()

    # ---- Command parsing + execution ----
    def run_command(self):
        raw = self.cmd_entry.get().strip()
        self.cmd_entry.delete(0, "end")

        if not raw:
            self.log("[ERROR] Empty command.")
            self.log("Suggestions: type 'help' or click a door button.")
            return

        cmd = raw.strip()
        cmd_lower = cmd.lower()

        # quit
        if cmd_lower == "quit":
            self.log("[ACTION] Quit")
            self.log("Goodbye!")
            self.destroy()
            return

        # help
        if cmd_lower == "help":
            self.on_help()
            return

        # look
        if cmd_lower == "look":
            self.on_look()
            return

        # enter <room>
        if cmd_lower.startswith("enter"):
            parts = cmd.split(maxsplit=1)
            if len(parts) != 2:
                self.log("[ERROR] Invalid enter command.")
                self.log("Usage: enter <room>")
                self.log(f"From here you can enter: {format_doors(self.world, self.world['room'])}")
                return

            destination = parts[1].strip()
            ok, msg = move(self.world, destination)
            self.log("[ACTION] Enter")
            self.log(msg)
            if ok:
                self.render_room()
            else:
                self.log("Suggestion: click one of the door buttons, or type 'look'.")
            return

        # add <room> | <description>
        if cmd_lower.startswith("add"):
            if "|" not in cmd:
                self.log("[ERROR] Invalid add command.")
                self.log("Usage: add <room> | <description>")
                self.log("Example: add pool | You are in a warm swimming pool.")
                return

            left, right = cmd.split("|", 1)
            left = left.strip()
            right = right.strip()

            parts = left.split(maxsplit=1)
            if len(parts) != 2 or not right:
                self.log("[ERROR] Invalid add command.")
                self.log("Usage: add <room> | <description>")
                return

            room_name = parts[1].strip()
            ok, msg = add_room(self.world, room_name, right)
            self.log("[ACTION] Add room")
            self.log(msg)
            if ok:
                self.log("Suggestion: connect your new room to an existing room.")
            return

        # connect <room_from> <room_to>
        if cmd_lower.startswith("connect"):
            parts = cmd_lower.split()
            if len(parts) != 3:
                self.log("[ERROR] Invalid connect command.")
                self.log("Usage: connect <room_from> <room_to>")
                self.log("Example: connect bar pool")
                return

            room_from, room_to = parts[1], parts[2]
            ok, msg = connect_rooms(self.world, room_from, room_to)
            self.log("[ACTION] Connect rooms")
            self.log(msg)
            if ok:
                self.render_room()
            return

        # unknown
        self.log("[ERROR] Unknown command.")
        self.log("Suggestions:")
        self.log("  - Type 'help' to see commands.")
        self.log("  - Click a door button to move.")
        self.log("  - Use 'look' to see available doors from here.")
        self.log(f"From here you can enter: {format_doors(self.world, self.world['room'])}")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    assets_dir = os.path.join(here, "assets")
    world = make_default_world()
    app = AdventureGUI(world, assets_dir=assets_dir)
    app.mainloop()


if __name__ == "__main__":
    main()
