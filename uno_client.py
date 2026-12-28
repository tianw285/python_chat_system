import json
import re
import socket
import threading
import tkinter as tk
from tkinter import scrolledtext, simpledialog, messagebox

SERVER_IP = "192.168.1.50"  # Replace with Host computer's local IP
PORT = 5556

# Thonny / Tk 8.5-8.6 safe emoji & @mention system (zero external packages or image files)
TOKEN_PATTERN = re.compile(
    r":([a-zA-Z0-9_+-]+):|(?<!\w)@([^\s.,!?;:()\[\]{}\"'<>]+)"
)

EMOJI_PALETTE = {
    "Y": "#FFD43B",
    "y": "#E6A800",
    "O": "#FF8C00",
    "R": "#E53935",
    "r": "#B71C1C",
    "K": "#222222",
    "W": "#FFFFFF",
    "G": "#43A047",
    "g": "#2E7D32",
    "B": "#29B6F6",
    "b": "#1565C0",
    "P": "#FF80AB",
    "S": "#E0E0E0",
    "D": "#757575",
    "T": "#FFCC80",
    "t": "#D49540",
}

EMOJI_SPRITES = {
    "smile": [
        ".....yyyyyy.....",
        "...yyYYYYYYyy...",
        "..yYYYYYYYYYYy..",
        ".yYYYYYYYYYYYYy.",
        ".yYYYYYYYYYYYYy.",
        "yYYYKKYYYYKKYYYy",
        "yYYYKKYYYYKKYYYy",
        "yYYYYYYYYYYYYYYy",
        "yYYYYYYYYYYYYYYy",
        "yYYKYYYYYYYYKYYy",
        "yYYYKKYYYYKKYYYy",
        ".yYYYYKKKKYYYYy.",
        ".yYYYYYYYYYYYYy.",
        "..yYYYYYYYYYYy..",
        "...yyYYYYYYyy...",
        ".....yyyyyy.....",
    ],
    "grin": [
        ".....yyyyyy.....",
        "...yyYYYYYYyy...",
        "..yYYYYYYYYYYy..",
        ".yYYYYYYYYYYYYy.",
        ".yYYYYYYYYYYYYy.",
        "yYYYKKYYYYKKYYYy",
        "yYYYKKYYYYKKYYYy",
        "yYYYYYYYYYYYYYYy",
        "yYYKKKKKKKKKKYYy",
        "yYYKWWWWWWWWKYYy",
        "yYYYKWWWWWWKYYYy",
        ".yYYYKKKKKKYYYy.",
        ".yYYYYYYYYYYYYy.",
        "..yYYYYYYYYYYy..",
        "...yyYYYYYYyy...",
        ".....yyyyyy.....",
    ],
    "laugh": [
        ".....yyyyyy.....",
        "...yyYYYYYYyy...",
        "..yYYYYYYYYYYy..",
        ".yYYYYYYYYYYYYy.",
        ".yYYKYYYYYYKYYy.",
        "yYYYYKYYYYKYYYYy",
        "yYYKYYKYYKYYKYYy",
        "BByYYYYYYYYYYyBB",
        "BByKKKKKKKKKKyBB",
        ".ByKWWWWWWWWKyB.",
        ".yYYKWWWWWWKYYy.",
        ".yYYYKKKKKKYYYy.",
        ".yYYYYYYYYYYYYy.",
        "..yYYYYYYYYYYy..",
        "...yyYYYYYYyy...",
        ".....yyyyyy.....",
    ],
    "wink": [
        ".....yyyyyy.....",
        "...yyYYYYYYyy...",
        "..yYYYYYYYYYYy..",
        ".yYYYYYYYYYYYYy.",
        ".yYYYYYYYYYYYYy.",
        "yYYYKKYYYYYYYYYy",
        "yYYYKKYYYKKKKYYy",
        "yYYYYYYYYYYYYYYy",
        "yYYYYYYYYYYYYYYy",
        "yYYKYYYYYYYYKYYy",
        "yYYYKKYYYYKKYYYy",
        ".yYYYYKKKKYYYYy.",
        ".yYYYYYYYYYYYYy.",
        "..yYYYYYYYYYYy..",
        "...yyYYYYYYyy...",
        ".....yyyyyy.....",
    ],
    "cool": [
        ".....yyyyyy.....",
        "...yyYYYYYYyy...",
        "..yYYYYYYYYYYy..",
        ".yYYYYYYYYYYYYy.",
        "yKKKKKKKKKKKKKKy",
        "yKKKWKKKKKKWKKKy",
        "yKKKKKKYYKKKKKKy",
        "yYKKKKYYYYKKKKYy",
        "yYYYYYYYYYYYYYYy",
        "yYYYYYYYYYYYKYYy",
        "yYYYYYYYYYYKYYYy",
        ".yYYYYYKKKKYYYy.",
        ".yYYYYYYYYYYYYy.",
        "..yYYYYYYYYYYy..",
        "...yyYYYYYYyy...",
        ".....yyyyyy.....",
    ],
    "cry": [
        ".....yyyyyy.....",
        "...yyYYYYYYyy...",
        "..yYYYYYYYYYYy..",
        ".yYYYYYYYYYYYYy.",
        ".yYYYYYYYYYYYYy.",
        "yYYYKKYYYYKKYYYy",
        "yYYYKKYYYYKKYYYy",
        "yYYYBBYYYYBBYYYy",
        "yYYYBBYYYYBBYYYy",
        "yYYYYYKKKKYYYYYy",
        "yYYYYKYYYYKYYYYy",
        ".yYYKYYYYYYKYYy.",
        ".yYYYYYYYYYYYYy.",
        "..yYYYYYYYYYYy..",
        "...yyYYYYYYyy...",
        ".....yyyyyy.....",
    ],
    "angry": [
        ".....rrrrrr.....",
        "...rrRRRRRRrr...",
        "..rRRRRRRRRRRr..",
        ".rRRRRRRRRRRRRr.",
        ".rRRKKRRRRKKRRr.",
        "rRRRRKKRRKKRRRRr",
        "rRRRKKRRRRKKRRRr",
        "rRRRRRRRRRRRRRRr",
        "rRRRRRRRRRRRRRRr",
        "rRRRRRKKKKRRRRRr",
        "rRRRRKRRRRKRRRRr",
        ".rRRKRRRRRRKRRr.",
        ".rRRRRRRRRRRRRr.",
        "..rRRRRRRRRRRr..",
        "...rrRRRRRRrr...",
        ".....rrrrrr.....",
    ],
    "surprised": [
        ".....yyyyyy.....",
        "...yyYYYYYYyy...",
        "..yYYYYYYYYYYy..",
        ".yYYYYYYYYYYYYy.",
        ".yYYKKYYYYKKYYy.",
        "yYYYKKYYYYKKYYYy",
        "yYYYYYYYYYYYYYYy",
        "yYYYYYYKKYYYYYYy",
        "yYYYYYKRRKYYYYYy",
        "yYYYYYKRRKYYYYYy",
        "yYYYYYKRRKYYYYYy",
        ".yYYYYYKKYYYYYy.",
        ".yYYYYYYYYYYYYy.",
        "..yYYYYYYYYYYy..",
        "...yyYYYYYYyy...",
        ".....yyyyyy.....",
    ],
    "heart": [
        "................",
        "..rrrr....rrrr..",
        ".rRRRRr..rRRRRr.",
        "rRRWWRRrrRRRRRRr",
        "rRRWRRRRRRRRRRRr",
        "rRRRRRRRRRRRRRRr",
        "rRRRRRRRRRRRRRRr",
        ".rRRRRRRRRRRRRr.",
        "..rRRRRRRRRRRr..",
        "...rRRRRRRRRr...",
        "....rRRRRRRr....",
        ".....rRRRRr.....",
        "......rRRr......",
        ".......rr.......",
        "................",
        "................",
    ],
    "fire": [
        ".......R........",
        "......RRR.......",
        "......RROR......",
        ".....RRROR......",
        "....RRROOOR.....",
        "...RRROOOORR....",
        "..RRROOYYOORR...",
        "..RROOYYYYORR...",
        ".RROOYYYYYYORR..",
        ".RROOYYYYYYORR..",
        ".RROYYYYYYYYOR..",
        "..ROOYYYYYYOOR..",
        "..RROOYYYYOORR..",
        "...RRROOOORRR...",
        "....RRRRRRRR....",
        "......RRRR......",
    ],
    "thumbsup": [
        ".......tt.......",
        "......tTTt......",
        "......tTTt......",
        "......tTTt......",
        ".....tTTTt......",
        "....tTTTTttt....",
        ".bbbtTTTTTTTt...",
        ".bBBtTTTTTTTt...",
        ".bBBtTTTTTTt....",
        ".bBBtTTTTTTTt...",
        ".bBBtTTTTTTt....",
        ".bBBtTTTTTTTt...",
        ".bBBtTTTTTTt....",
        ".bbbtTTTTTt.....",
        ".....ttttt......",
        "................",
    ],
    "thumbsdown": [
        "................",
        ".....ttttt......",
        ".bbbtTTTTTt.....",
        ".bBBtTTTTTTt....",
        ".bBBtTTTTTTTt...",
        ".bBBtTTTTTTt....",
        ".bBBtTTTTTTTt...",
        ".bBBtTTTTTTt....",
        ".bBBtTTTTTTTt...",
        ".bbbtTTTTTTTt...",
        "....tTTTTttt....",
        ".....tTTTt......",
        "......tTTt......",
        "......tTTt......",
        "......tTTt......",
        ".......tt.......",
    ],
    "star": [
        ".......yy.......",
        "......yYYy......",
        "......yYYy......",
        ".....yYYYYy.....",
        "yyyyyYYYYYYyyyyy",
        ".yYYYYYYYYYYYYy.",
        "..yYYYYYYYYYYy..",
        "...yYYYYYYYYy...",
        "....yYYYYYYy....",
        "...yYYYYYYYYy...",
        "...yYYYYYYYYy...",
        "..yYYYYyyYYYYy..",
        "..yYYYy..yYYYy..",
        ".yYYyy....yyYYy.",
        ".yyy........yyy.",
        "................",
    ],
    "skull": [
        "....DDDDDDDD....",
        "..DDWWWWWWWWDD..",
        ".DWWWWWWWWWWWWD.",
        ".DWWWWWWWWWWWWD.",
        "DWWWWWWWWWWWWWWD",
        "DWWKKKWWWWKKKWWD",
        "DWWKKKWWWWKKKWWD",
        "DWWKKKWWWWKKKWWD",
        "DWWWWWWKKWWWWWWD",
        ".DWWWWWWWWWWWWD.",
        "..DWWWWWWWWWWDD.",
        "...DWWKWWKWWD...",
        "...DWWKWWKWWD...",
        "...DSSSSSSSSD...",
        "....DDDDDDDD....",
        "................",
    ],
    "check": [
        "..gggggggggggg..",
        ".gGGGGGGGGGGGGg.",
        "gGGGGGGGGGGGGGGg",
        "gGGGGGGGGGGGWGGg",
        "gGGGGGGGGGGWWGGg",
        "gGGGGGGGGGWWGGGg",
        "gGGWGGGGGWWGGGGg",
        "gGGWWGGGWWGGGGGg",
        "gGGGWWGWWGGGGGGg",
        "gGGGGWWWGGGGGGGg",
        "gGGGGGWWGGGGGGGg",
        "gGGGGGGGGGGGGGGg",
        "gGGGGGGGGGGGGGGg",
        "gGGGGGGGGGGGGGGg",
        ".gGGGGGGGGGGGGg.",
        "..gggggggggggg..",
    ],
    "x": [
        "................",
        ".rr..........rr.",
        ".rRr........rRr.",
        "..rRr......rRr..",
        "...rRr....rRr...",
        "....rRr..rRr....",
        ".....rRrrRr.....",
        "......rRRr......",
        "......rRRr......",
        ".....rRrrRr.....",
        "....rRr..rRr....",
        "...rRr....rRr...",
        "..rRr......rRr..",
        ".rRr........rRr.",
        ".rr..........rr.",
        "................",
    ],
    "100": [
        "................",
        "................",
        ".RR..RRR...RRR..",
        "RRR.R...R.R...R.",
        "..R.R...R.R...R.",
        "..R.R...R.R...R.",
        "..R.R...R.R...R.",
        "..R.R...R.R...R.",
        ".RRR.RRR...RRR..",
        "................",
        ".RRRRRRRRRRRRRR.",
        "................",
        "..RRRRRRRRRRRR..",
        "................",
        "................",
        "................",
    ],
    "party": [
        "........P...B...",
        ".....G....Y.....",
        "..........R..G..",
        "....B..P........",
        ".....O....Y..B..",
        "....OYY....R....",
        "...OYYOY........",
        "...OYOOYY.......",
        "..OYYOOYOY......",
        "..OYOOYYO.......",
        ".OYYOOYY........",
        ".OYOOYY.........",
        "OYYOOY..........",
        "OYOOY...........",
        "OOY.............",
        "O...............",
    ],
}

TEXT_EMOJIS = {
    "sun": "\u2600",
    "cloud": "\u2601",
    "snow": "\u2744",
    "lightning": "\u26a1",
    "sparkle": "\u2728",
    "coffee": "\u2615",
    "music": "\u266b",
    "peace": "\u270c",
    "warn": "\u26a0",
    "soccer": "\u26bd",
    "crown": "\u265b",
    "plane": "\u2708",
}

EMOJI_ALIASES = {
    "happy": "smile",
    "joy": "laugh",
    "lol": "laugh",
    "sad": "cry",
    "sob": "cry",
    "mad": "angry",
    "wow": "surprised",
    "shock": "surprised",
    "love": "heart",
    "lit": "fire",
    "+1": "thumbsup",
    "like": "thumbsup",
    "-1": "thumbsdown",
    "dislike": "thumbsdown",
    "dead": "skull",
    "yes": "check",
    "ok": "check",
    "no": "x",
    "cross": "x",
    "gg": "party",
    "zap": "lightning",
}

UNICODE_TO_SHORTCODE = {
    "\U0001f600": ":smile:",
    "\U0001f642": ":smile:",
    "\U0001f604": ":grin:",
    "\U0001f601": ":grin:",
    "\U0001f602": ":laugh:",
    "\U0001f923": ":laugh:",
    "\U0001f609": ":wink:",
    "\U0001f60e": ":cool:",
    "\U0001f622": ":cry:",
    "\U0001f62d": ":cry:",
    "\U0001f621": ":angry:",
    "\U0001f620": ":angry:",
    "\U0001f62e": ":surprised:",
    "\U0001f632": ":surprised:",
    "\u2764\ufe0f": ":heart:",
    "\u2764": ":heart:",
    "\U0001f525": ":fire:",
    "\U0001f44d": ":thumbsup:",
    "\U0001f44e": ":thumbsdown:",
    "\u2b50": ":star:",
    "\U0001f480": ":skull:",
    "\u2705": ":check:",
    "\u274c": ":x:",
    "\U0001f4af": ":100:",
    "\U0001f389": ":party:",
}


def build_emoji_images(master):
    images = {}
    for name, rows in EMOJI_SPRITES.items():
        img = tk.PhotoImage(master=master, width=16, height=16)
        for y, row in enumerate(rows):
            x = 0
            while x < len(row):
                ch = row[x]
                if ch == ".":
                    x += 1
                    continue
                x_end = x + 1
                while x_end < len(row) and row[x_end] == ch:
                    x_end += 1
                img.put(EMOJI_PALETTE[ch], to=(x, y, x_end, y + 1))
                x = x_end
        images[name] = img
    return images


def sanitize_for_tk(text):
    return "".join(ch if ord(ch) <= 0xFFFF else "?" for ch in text)


def get_notification_tag(message):
    if message.startswith("[Server] ") or message.startswith("[System] "):
        lower = message.lower()
        if " joined " in lower:
            return "notif_join"
        if " left " in lower or lower.endswith(" left."):
            return "notif_leave"
        if " was unbanned " in lower or "unbanned " in lower:
            return "notif_unban"
        if (
            " was banned " in lower
            or " were banned " in lower
            or " was kicked " in lower
            or " were kicked " in lower
        ):
            return "notif_ban"
        return "notif_server"
    return None


def insert_with_emojis(text_widget, message, emoji_images, tag=None, current_user=None):
    for raw_emoji, shortcode in UNICODE_TO_SHORTCODE.items():
        if raw_emoji in message:
            message = message.replace(raw_emoji, shortcode)

    tags = (tag,) if tag else ()
    allow_mentions = tag is None
    me_lower = current_user.lower() if current_user else None
    pinged = False

    pos = 0
    for match in TOKEN_PATTERN.finditer(message):
        start, end = match.span()
        if start > pos:
            text_widget.insert(tk.END, sanitize_for_tk(message[pos:start]), tags)

        if match.group(1) is not None:
            raw_code = match.group(1).lower()
            code = EMOJI_ALIASES.get(raw_code, raw_code)
            if code in emoji_images:
                text_widget.image_create(tk.END, image=emoji_images[code])
            elif code in TEXT_EMOJIS:
                text_widget.insert(tk.END, TEXT_EMOJIS[code], tags)
            else:
                text_widget.insert(tk.END, sanitize_for_tk(match.group(0)), tags)
        else:
            mention_target = match.group(2).lower()
            is_ping_for_me = allow_mentions and (
                mention_target == "everyone" or (me_lower is not None and mention_target == me_lower)
            )
            if is_ping_for_me:
                text_widget.insert(tk.END, sanitize_for_tk(match.group(0)), ("mention",))
                pinged = True
            else:
                text_widget.insert(tk.END, sanitize_for_tk(match.group(0)), tags)
        pos = end

    if pos < len(message):
        text_widget.insert(tk.END, sanitize_for_tk(message[pos:]), tags)
    text_widget.insert(tk.END, "\n", tags)
    return pinged

CARD_BG = {
    "Red": "#d93838",
    "Blue": "#2b6cb0",
    "Green": "#2f855a",
    "Yellow": "#ecc94b",
    "Wild": "#222222",
}
CARD_FG = {
    "Red": "white",
    "Blue": "white",
    "Green": "white",
    "Yellow": "black",
    "Wild": "white",
}


class UnoClientUI:
    def __init__(self):
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.username = None
        self.running = True
        self.buffer = ""
        self.my_turn = False

        self.root = tk.Tk()
        self.root.title("UNO Online")
        self.root.geometry("820x540")
        self.root.withdraw()

        try:
            self.client.settimeout(5)
            self.client.connect((SERVER_IP, PORT))
            self.client.settimeout(None)
        except Exception as e:
            self.client.close()
            messagebox.showerror("Connection Error", f"Could not connect:\n{e}")
            self.root.destroy()
            return

        if not self.login():
            self.client.close()
            self.root.destroy()
            return

        self.emoji_images = build_emoji_images(self.root)
        self.emoji_picker = None
        self.build_ui()
        self.root.title(f"UNO Online - {self.username}")
        self.root.deiconify()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        threading.Thread(target=self.receive_loop, daemon=True).start()
        self.root.mainloop()

    def send_json(self, payload):
        try:
            data = (json.dumps(payload) + "\n").encode("utf-8")
            self.client.sendall(data)
            return True
        except Exception:
            if hasattr(self, "chat_area"):
                self.append_chat("[System] Connection lost.")
            return False

    def recv_one_json(self):
        while "\n" not in self.buffer:
            chunk = self.client.recv(4096)
            if not chunk:
                return None
            self.buffer += chunk.decode("utf-8", errors="replace")
        line, self.buffer = self.buffer.split("\n", 1)
        return json.loads(line)

    def login(self):
        prompt = "Enter your display name (no spaces):"
        while True:
            name = simpledialog.askstring("Login", prompt, parent=self.root)
            if name is None:
                return False
            name = name.strip()
            if not name or " " in name:
                prompt = "Invalid name (no spaces/blanks). Try again:"
                continue

            try:
                if not self.send_json({"type": "login", "name": name}):
                    raise OSError("Send failed")
                res = self.recv_one_json()
            except Exception:
                messagebox.showerror("Disconnected", "Server closed the connection.")
                return False

            if not res:
                messagebox.showerror("Disconnected", "Server closed the connection.")
                return False

            status = res.get("status")
            if status == "OK":
                self.username = name
                return True
            elif status == "TAKEN":
                prompt = f"'{name}' is already taken. Choose another:"
            elif status == "BANNED":
                messagebox.showerror("Banned", "Your IP address is banned from this server.")
                return False
            elif status == "AUTH_REQUIRED":
                pw_prompt = f"'{name}' is an admin username.\nEnter the admin password:"
                while True:
                    password = simpledialog.askstring(
                        "Admin Login", pw_prompt, show="*", parent=self.root
                    )
                    if password is None:
                        prompt = "Enter your display name (no spaces):"
                        break

                    try:
                        if not self.send_json({"type": "login", "name": name, "password": password}):
                            raise OSError("Send failed")
                        auth_res = self.recv_one_json()
                    except Exception:
                        messagebox.showerror("Disconnected", "Server closed the connection.")
                        return False

                    if not auth_res:
                        messagebox.showerror("Disconnected", "Server closed the connection.")
                        return False

                    auth_status = auth_res.get("status")
                    if auth_status == "OK":
                        self.username = name
                        return True
                    elif auth_status == "AUTH_FAILED":
                        pw_prompt = "Incorrect admin password. Try again:"
                    elif auth_status == "TAKEN":
                        prompt = f"'{name}' was just taken. Choose another:"
                        break
                    elif auth_status == "BANNED":
                        messagebox.showerror("Banned", "Your IP address is banned from this server.")
                        return False
                    else:
                        prompt = "Authentication failed. Choose another name:"
                        break
            else:
                prompt = "Invalid name. Try again:"

    def build_ui(self):
        # Main layout: Left = Game Table, Right = Chat & Log
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # --- LEFT: GAME AREA ---
        game_frame = tk.Frame(main_frame)
        game_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        top_bar = tk.Frame(game_frame)
        top_bar.pack(fill=tk.X, pady=(0, 8))

        self.status_label = tk.Label(
            top_bar, text="Waiting in lobby...", font=("Arial", 13, "bold")
        )
        self.status_label.pack(side=tk.LEFT)

        self.start_btn = tk.Button(
            top_bar, text="Start Game", bg="#2f855a", fg="white",
            font=("Arial", 10, "bold"), command=lambda: self.send_json({"type": "start"})
        )
        self.start_btn.pack(side=tk.RIGHT)

        self.players_label = tk.Label(
            game_frame, text="Players: ", font=("Arial", 10), fg="#444444"
        )
        self.players_label.pack(anchor="w", pady=(0, 12))

        # Center Table (Discard Pile + Draw Button)
        table_frame = tk.Frame(game_frame, bg="#f0f0f0", bd=2, relief=tk.GROOVE)
        table_frame.pack(fill=tk.X, pady=5, ipady=20)

        center_inner = tk.Frame(table_frame, bg="#f0f0f0")
        center_inner.pack()

        self.top_card_label = tk.Label(
            center_inner, text="UNO", width=10, height=5,
            font=("Arial", 16, "bold"), bg="#333333", fg="white",
            relief=tk.RAISED, bd=4
        )
        self.top_card_label.pack(side=tk.LEFT, padx=20)

        self.draw_btn = tk.Button(
            center_inner, text="Draw Card", width=12, height=3,
            font=("Arial", 11, "bold"), state=tk.DISABLED,
            command=lambda: self.send_json({"type": "draw"})
        )
        self.draw_btn.pack(side=tk.LEFT, padx=20)

        # Player Hand Area
        tk.Label(game_frame, text="Your Hand (click a card to play):", font=("Arial", 11, "bold")).pack(
            anchor="w", pady=(15, 5)
        )
        self.hand_frame = tk.Frame(game_frame)
        self.hand_frame.pack(fill=tk.BOTH, expand=True)

        # --- RIGHT: CHAT & LOG AREA ---
        chat_frame = tk.Frame(main_frame, width=260)
        chat_frame.pack(side=tk.RIGHT, fill=tk.Y)
        chat_frame.pack_propagate(False)

        tk.Label(chat_frame, text="Chat & Game Log", font=("Arial", 11, "bold")).pack(anchor="w")

        self.chat_area = scrolledtext.ScrolledText(
            chat_frame, wrap=tk.WORD, state=tk.DISABLED, font=("Arial", 9)
        )
        self.chat_area.tag_config("notif_join", foreground="#2f855a", font=("Arial", 9, "italic"))
        self.chat_area.tag_config("notif_leave", foreground="#666666", font=("Arial", 9, "italic"))
        self.chat_area.tag_config("notif_ban", foreground="#c53030", font=("Arial", 9, "bold"))
        self.chat_area.tag_config("notif_unban", foreground="#2b6cb0", font=("Arial", 9, "italic"))
        self.chat_area.tag_config("notif_server", foreground="#555555", font=("Arial", 9, "italic"))
        self.chat_area.tag_config(
            "mention", foreground="#1d4ed8", background="#dbeafe", font=("Arial", 9, "bold")
        )
        self.chat_area.pack(fill=tk.BOTH, expand=True, pady=(5, 5))

        input_row = tk.Frame(chat_frame)
        input_row.pack(fill=tk.X)

        self.msg_entry = tk.Entry(input_row, font=("Arial", 10))
        self.msg_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        self.msg_entry.bind("<Return>", self.send_chat)

        tk.Button(input_row, text="Send", command=self.send_chat).pack(side=tk.RIGHT)
        tk.Button(
            input_row, text="\u263a", width=2, font=("Arial", 10), command=self.open_emoji_picker
        ).pack(side=tk.RIGHT, padx=(0, 3))

    def insert_emoji_code(self, code):
        self.msg_entry.insert(tk.INSERT, f":{code}: ")
        self.msg_entry.focus()

    def open_emoji_picker(self):
        if self.emoji_picker and self.emoji_picker.winfo_exists():
            self.emoji_picker.lift()
            return

        popup = tk.Toplevel(self.root)
        popup.title("Emojis")
        popup.resizable(False, False)
        popup.transient(self.root)
        self.emoji_picker = popup

        hint_label = tk.Label(popup, text="Click an emoji to insert :shortcode:", font=("Arial", 9))
        hint_label.pack(pady=(6, 4))

        grid_frame = tk.Frame(popup)
        grid_frame.pack(padx=8, pady=(0, 8))

        all_codes = list(EMOJI_SPRITES.keys()) + list(TEXT_EMOJIS.keys())
        cols = 6
        for i, code in enumerate(all_codes):
            r, c = divmod(i, cols)
            if code in self.emoji_images:
                btn = tk.Button(
                    grid_frame,
                    image=self.emoji_images[code],
                    width=26,
                    height=26,
                    command=lambda ec=code: self.insert_emoji_code(ec),
                )
            else:
                btn = tk.Button(
                    grid_frame,
                    text=TEXT_EMOJIS[code],
                    width=3,
                    font=("Arial", 11),
                    command=lambda ec=code: self.insert_emoji_code(ec),
                )
            btn.bind("<Enter>", lambda _e, ec=code: hint_label.config(text=f":{ec}:"))
            btn.grid(row=r, column=c, padx=2, pady=2)

    def show_emoji_help(self):
        sprite_list = "  ".join(f":{k}: ({k})" for k in EMOJI_SPRITES)
        text_list = "  ".join(f":{k}: ({k})" for k in TEXT_EMOJIS)
        self.append_chat("[Emojis] Type :name: in any message:")
        self.append_chat(sprite_list)
        self.append_chat(text_list)

    def append_chat(self, text):
        try:
            self.chat_area.config(state=tk.NORMAL)
            tag = get_notification_tag(text)
            insert_with_emojis(
                self.chat_area, text, self.emoji_images, tag=tag, current_user=self.username
            )
            self.chat_area.see(tk.END)
            self.chat_area.config(state=tk.DISABLED)
        except tk.TclError:
            pass

    def send_chat(self, event=None):
        text = self.msg_entry.get().strip()
        if not text:
            return
        self.msg_entry.delete(0, tk.END)
        if text.lower() == "/quit":
            self.on_close()
            return
        if text.lower() == "/emojis":
            self.show_emoji_help()
            return
        self.send_json({"type": "chat", "text": text})

    def ask_wild_color(self, card_index):
        popup = tk.Toplevel(self.root)
        popup.title("Choose Color")
        popup.geometry("240x120")
        popup.transient(self.root)
        popup.grab_set()

        tk.Label(popup, text="Pick the new color:", font=("Arial", 11, "bold")).pack(pady=8)
        btn_frame = tk.Frame(popup)
        btn_frame.pack()

        def pick(color):
            popup.destroy()
            self.send_json({"type": "play", "index": card_index, "color": color})

        for c in ["Red", "Blue", "Green", "Yellow"]:
            tk.Button(
                btn_frame, text=c, bg=CARD_BG[c], fg=CARD_FG[c], width=6,
                command=lambda col=c: pick(col)
            ).pack(side=tk.LEFT, padx=3)

    def on_card_click(self, idx, card):
        if not self.my_turn:
            return
        if card["color"] == "Wild":
            self.ask_wild_color(idx)
        else:
            self.send_json({"type": "play", "index": idx, "color": None})

    def update_state(self, state):
        active = state["game_active"]
        current_turn = state["current_turn"]
        self.my_turn = active and (current_turn == self.username)

        # Update top bar & Start button
        if active:
            arrow = "Clockwise" if state["direction"] == 1 else "Counter-Clockwise"
            turn_text = "YOUR TURN!" if self.my_turn else f"Turn: {current_turn}"
            self.status_label.config(
                text=f"{turn_text} ({arrow})",
                fg="#2f855a" if self.my_turn else "#222222"
            )
            self.start_btn.config(state=tk.DISABLED)
            self.draw_btn.config(state=tk.NORMAL if self.my_turn else tk.DISABLED)
        else:
            self.status_label.config(text="Lobby: Waiting to start...", fg="#222222")
            self.start_btn.config(state=tk.NORMAL)
            self.draw_btn.config(state=tk.DISABLED)

        # Update player list & card counts
        players = state["players"]
        counts = state["counts"]
        if active:
            p_text = "  |  ".join(f"{p}: {counts.get(p, 0)}" for p in players)
        else:
            p_text = "In lobby: " + ", ".join(players)
        self.players_label.config(text=p_text)

        # Update discard pile top card
        top = state["top_card"]
        active_color = state["current_color"]
        if top and active_color:
            bg = CARD_BG.get(active_color, "#333333")
            fg = CARD_FG.get(active_color, "white")
            self.top_card_label.config(text=f"{active_color}\n{top['value']}", bg=bg, fg=fg)
        else:
            self.top_card_label.config(text="UNO", bg="#333333", fg="white")

        # Rebuild hand buttons (wrapped 6 per row)
        for widget in self.hand_frame.winfo_children():
            widget.destroy()

        hand = state["hand"]
        for i, card in enumerate(hand):
            row, col = divmod(i, 6)
            c_color = card["color"]
            btn = tk.Button(
                self.hand_frame,
                text=f"{c_color}\n{card['value']}",
                bg=CARD_BG[c_color],
                fg=CARD_FG[c_color],
                width=9,
                height=3,
                font=("Arial", 9, "bold"),
                state=tk.NORMAL if self.my_turn else tk.DISABLED,
                command=lambda idx=i, c=card: self.on_card_click(idx, c),
            )
            btn.grid(row=row, column=col, padx=3, pady=3)

    def receive_loop(self):
        while self.running:
            try:
                msg = self.recv_one_json()
                if not msg:
                    self.root.after(0, self.append_chat, "[System] Disconnected from server.")
                    break

                if msg.get("type") == "chat":
                    self.root.after(0, self.append_chat, msg["text"])
                elif msg.get("type") == "state":
                    self.root.after(0, self.update_state, msg)
            except Exception:
                break

    def on_close(self):
        self.running = False
        try:
            self.client.close()
        except Exception:
            pass
        self.root.destroy()


if __name__ == "__main__":
    UnoClientUI()
