import re
import socket
import threading
import tkinter as tk
from tkinter import scrolledtext, simpledialog, messagebox

SERVER_IP = "192.168.1.50"  # Replace with Host computer's local IP
PORT = 5555

# Thonny / Tk 8.5-8.6 safe emoji & @mention system (zero external packages or image files)
TOKEN_PATTERN = re.compile(
    r":([a-zA-Z0-9_+-]+):|(?<!\w)@([^\s.,!?;:()\[\]{}\"'<>]+)"
)

EMOJI_PALETTE = {
    "Y": "#FFD43B",  # yellow
    "y": "#E6A800",  # dark yellow
    "O": "#FF8C00",  # orange
    "R": "#E53935",  # red
    "r": "#B71C1C",  # dark red
    "K": "#222222",  # black
    "W": "#FFFFFF",  # white
    "G": "#43A047",  # green
    "g": "#2E7D32",  # dark green
    "B": "#29B6F6",  # light blue
    "b": "#1565C0",  # dark blue
    "P": "#FF80AB",  # pink
    "S": "#E0E0E0",  # light gray
    "D": "#757575",  # dark gray
    "T": "#FFCC80",  # hand tan
    "t": "#D49540",  # hand outline
}

# 16x16 full-color pixel-art sprites rendered via tk.PhotoImage (works on all Tk versions)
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

# BMP-safe Unicode symbols (<= U+FFFF, guaranteed safe in Thonny / Tcl/Tk 8.5 & 8.6)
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

# Map common pasted 4-byte Unicode emojis to our safe :shortcodes: so Tk 8.6 never crashes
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
    """Creates reusable tk.PhotoImage sprites from EMOJI_SPRITES."""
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
    """Replaces characters above U+FFFF (which crash Tcl/Tk 8.5/8.6 in Thonny)."""
    return "".join(ch if ord(ch) <= 0xFFFF else "?" for ch in text)


def get_notification_tag(message):
    """Returns a Tkinter text tag name for chat notifications, or None for normal chat."""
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
    if message.startswith("[PM "):
        return "notif_pm"
    return None


def insert_with_emojis(text_widget, message, emoji_images, tag=None, current_user=None):
    """Inserts a message into a tk.Text widget with inline :emoji: and blue @mention highlights.

    Returns True if the message pinged current_user (via @<username> or @everyone).
    """
    for raw_emoji, shortcode in UNICODE_TO_SHORTCODE.items():
        if raw_emoji in message:
            message = message.replace(raw_emoji, shortcode)

    tags = (tag,) if tag else ()
    allow_mentions = tag is None or tag == "notif_pm"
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


class ChatClientUI:
    def __init__(self):
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.username = None
        self.running = True
        self.closed = False
        self.recv_buffer = bytearray()

        # Create the main window (hidden until login succeeds)
        self.root = tk.Tk()
        self.root.title("Python Chat")
        self.root.geometry("500x450")
        self.root.withdraw()

        # Connect to the server with a timeout so the hidden window doesn't hang
        try:
            self.client.settimeout(5)
            self.client.connect((SERVER_IP, PORT))
            self.client.settimeout(None)
        except Exception as e:
            self.client.close()
            messagebox.showerror("Connection Error", f"Could not connect to server:\n{e}")
            self.root.destroy()
            return

        # Complete the username (and optional admin password) handshake
        if not self.login():
            self.client.close()
            self.root.destroy()
            return

        # Build the chat UI and show the window
        self.emoji_images = build_emoji_images(self.root)
        self.emoji_picker = None
        self.build_ui()
        self.root.title(f"Python Chat - {self.username}")
        self.root.deiconify()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        # Open the connected emoji list window right beside the main chat window
        self.open_emoji_picker()
        self.root.after(50, self.msg_entry.focus)

        # Start background thread to listen for incoming messages
        threading.Thread(target=self.receive_messages, daemon=True).start()

        self.append_message(
            f"[System] Connected as {self.username}. Type /emojis to reopen the emoji list or /quit to exit."
        )
        self.root.mainloop()

    def send_line(self, text):
        sanitized = text.replace("\r", "").replace("\n", " ")
        self.client.sendall((sanitized + "\n").encode("utf-8"))

    def recv_line(self):
        while True:
            nl_index = self.recv_buffer.find(b"\n")
            if nl_index != -1:
                line = bytes(self.recv_buffer[:nl_index])
                del self.recv_buffer[: nl_index + 1]
                return line.decode("utf-8", errors="replace").rstrip("\r")

            chunk = self.client.recv(4096)
            if not chunk:
                if self.recv_buffer:
                    line = bytes(self.recv_buffer)
                    self.recv_buffer.clear()
                    return line.decode("utf-8", errors="replace").rstrip("\r")
                return None
            self.recv_buffer.extend(chunk)

    def login(self):
        prompt = "Enter your display name (no spaces):"
        while True:
            name = simpledialog.askstring("Login", prompt, parent=self.root)
            if name is None:  # User clicked Cancel
                return False

            name = name.strip()
            if not name or " " in name:
                prompt = "Invalid name (no spaces or blanks). Try again:"
                continue

            try:
                self.send_line(name)
                response = self.recv_line()
            except Exception:
                messagebox.showerror("Disconnected", "You were disconnected (you may be banned).")
                return False

            if response is None:
                messagebox.showerror("Disconnected", "Server closed the connection (you may be banned).")
                return False

            response = response.strip()

            if response == "OK":
                self.username = name
                return True
            elif response == "TAKEN":
                prompt = f"'{name}' is already taken. Choose another name:"
            elif response == "BANNED":
                messagebox.showerror("Banned", "Your IP address is banned from this server.")
                return False
            elif response == "AUTH_REQUIRED":
                pw_prompt = f"'{name}' is an admin username.\nEnter the admin password:"
                while True:
                    password = simpledialog.askstring(
                        "Admin Login", pw_prompt, show="*", parent=self.root
                    )
                    if password is None:
                        try:
                            self.send_line("CANCEL")
                            self.recv_line()
                        except Exception:
                            messagebox.showerror("Disconnected", "Connection lost.")
                            return False
                        prompt = "Enter your display name (no spaces):"
                        break

                    try:
                        self.send_line(f"PASS:{password}")
                        auth_res = self.recv_line()
                    except Exception:
                        messagebox.showerror("Disconnected", "Connection lost.")
                        return False

                    if auth_res is None:
                        messagebox.showerror("Disconnected", "Server closed the connection.")
                        return False

                    auth_res = auth_res.strip()
                    if auth_res == "OK":
                        self.username = name
                        return True
                    elif auth_res == "AUTH_FAILED":
                        pw_prompt = "Incorrect admin password. Try again:"
                    elif auth_res == "TAKEN":
                        prompt = f"'{name}' was just taken. Choose another name:"
                        break
                    elif auth_res == "BANNED":
                        messagebox.showerror("Banned", "Your IP address is banned from this server.")
                        return False
                    else:
                        prompt = "Authentication failed. Enter your display name:"
                        break
            else:
                prompt = "Invalid name. Try again:"

    def build_ui(self):
        # Scrollable message display area
        self.chat_area = scrolledtext.ScrolledText(
            self.root, wrap=tk.WORD, state=tk.DISABLED, font=("Arial", 10)
        )
        self.chat_area.tag_config("notif_join", foreground="#2f855a", font=("Arial", 10, "italic"))
        self.chat_area.tag_config("notif_leave", foreground="#666666", font=("Arial", 10, "italic"))
        self.chat_area.tag_config("notif_ban", foreground="#c53030", font=("Arial", 10, "bold"))
        self.chat_area.tag_config("notif_unban", foreground="#2b6cb0", font=("Arial", 10, "italic"))
        self.chat_area.tag_config("notif_server", foreground="#555555", font=("Arial", 10, "italic"))
        self.chat_area.tag_config("notif_pm", foreground="#6b46c1")
        self.chat_area.tag_config(
            "mention", foreground="#1d4ed8", background="#dbeafe", font=("Arial", 10, "bold")
        )
        self.chat_area.pack(padx=10, pady=(10, 5), fill=tk.BOTH, expand=True)

        # Bottom frame for the entry box and send button
        input_frame = tk.Frame(self.root)
        input_frame.pack(padx=10, pady=(0, 10), fill=tk.X)

        self.msg_entry = tk.Entry(input_frame, font=("Arial", 10))
        self.msg_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.msg_entry.bind("<Return>", self.send_message)
        self.msg_entry.focus()

        self.send_button = tk.Button(
            input_frame, text="Send", width=8, command=self.send_message
        )
        self.send_button.pack(side=tk.RIGHT)

        self.emoji_button = tk.Button(
            input_frame, text="\u263a", width=3, font=("Arial", 10), command=self.open_emoji_picker
        )
        self.emoji_button.pack(side=tk.RIGHT, padx=(0, 4))

    def insert_emoji_code(self, code):
        if not self.running or self.closed:
            return
        self.msg_entry.insert(tk.INSERT, f":{code}: ")
        self.msg_entry.focus()

    def open_emoji_picker(self):
        if not self.running or self.closed:
            return
        if self.emoji_picker and self.emoji_picker.winfo_exists():
            self.emoji_picker.lift()
            return

        popup = tk.Toplevel(self.root)
        popup.title("Emoji List")
        popup.transient(self.root)
        self.emoji_picker = popup

        # Position cleanly beside the right edge of the main chat window
        self.root.update_idletasks()
        root_x = self.root.winfo_x()
        root_y = self.root.winfo_y()
        root_w = self.root.winfo_width() or 500
        popup.geometry(f"230x450+{root_x + root_w + 10}+{root_y}")

        tk.Label(
            popup, text="Emojis (click to insert):", font=("Arial", 10, "bold")
        ).pack(pady=(8, 4), padx=8, anchor="w")

        # Scrollable container for the emoji list
        container = tk.Frame(popup)
        container.pack(fill=tk.BOTH, expand=True, padx=(8, 4), pady=(0, 8))

        canvas = tk.Canvas(container, highlightthickness=0)
        scrollbar = tk.Scrollbar(container, orient=tk.VERTICAL, command=canvas.yview)
        list_frame = tk.Frame(canvas)

        list_frame.bind(
            "<Configure>",
            lambda _e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas_window = canvas.create_window((0, 0), window=list_frame, anchor="nw")
        canvas.bind(
            "<Configure>",
            lambda e: canvas.itemconfig(canvas_window, width=e.width),
        )
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Group aliases by target shortcode for display
        aliases_by_code = {}
        for alias, target in EMOJI_ALIASES.items():
            aliases_by_code.setdefault(target, []).append(alias)

        all_codes = list(EMOJI_SPRITES.keys()) + list(TEXT_EMOJIS.keys())
        for code in all_codes:
            aliases = aliases_by_code.get(code, [])
            label_text = f" :{code}:"
            if aliases:
                label_text += "  (" + ", ".join(f":{a}:" for a in aliases) + ")"

            if code in self.emoji_images:
                btn = tk.Button(
                    list_frame,
                    image=self.emoji_images[code],
                    text=label_text,
                    compound=tk.LEFT,
                    anchor="w",
                    font=("Arial", 9),
                    relief=tk.FLAT,
                    padx=6,
                    pady=3,
                    command=lambda ec=code: self.insert_emoji_code(ec),
                )
            else:
                btn = tk.Button(
                    list_frame,
                    text=f"{TEXT_EMOJIS[code]} {label_text}",
                    anchor="w",
                    font=("Arial", 9),
                    relief=tk.FLAT,
                    padx=6,
                    pady=3,
                    command=lambda ec=code: self.insert_emoji_code(ec),
                )
            btn.pack(fill=tk.X, pady=1)

        def on_mousewheel(event):
            if event.num == 4:
                canvas.yview_scroll(-1, "units")
            elif event.num == 5:
                canvas.yview_scroll(1, "units")
            elif event.delta:
                step = -1 if event.delta > 0 else 1
                canvas.yview_scroll(step, "units")

        popup.bind("<MouseWheel>", on_mousewheel)
        popup.bind("<Button-4>", on_mousewheel)
        popup.bind("<Button-5>", on_mousewheel)

    def show_emoji_help(self):
        self.open_emoji_picker()
        sprite_list = "  ".join(f":{k}: ({k})" for k in EMOJI_SPRITES)
        text_list = "  ".join(f":{k}: ({k})" for k in TEXT_EMOJIS)
        self.append_message("[Emojis] Type :name: in any message:")
        self.append_message(sprite_list)
        self.append_message(text_list)

    def append_message(self, message):
        if self.closed:
            return
        try:
            self.chat_area.config(state=tk.NORMAL)
            tag = get_notification_tag(message)
            insert_with_emojis(
                self.chat_area, message, self.emoji_images, tag=tag, current_user=self.username
            )
            self.chat_area.see(tk.END)  # Auto-scroll to the newest message
            self.chat_area.config(state=tk.DISABLED)
        except tk.TclError:
            pass

    def handle_disconnect(self):
        if not self.running or self.closed:
            return
        self.running = False
        self.append_message("[System] Disconnected from server.")
        try:
            self.msg_entry.config(state=tk.DISABLED)
            self.send_button.config(state=tk.DISABLED)
            self.emoji_button.config(state=tk.DISABLED)
        except tk.TclError:
            pass

    def send_message(self, event=None):
        if not self.running:
            return
        msg = self.msg_entry.get().strip()
        if not msg:
            return

        self.msg_entry.delete(0, tk.END)

        if msg.lower() == "/quit":
            self.on_close()
            return

        if msg.lower() == "/emojis":
            self.show_emoji_help()
            return

        try:
            self.send_line(msg)
            # Show regular messages locally (server handles feedback for / commands)
            if not msg.startswith("/"):
                self.append_message(f"You: {msg}")
        except Exception:
            self.handle_disconnect()

    def receive_messages(self):
        while self.running:
            try:
                text = self.recv_line()
                if not self.running:
                    break
                if text is None:
                    self.root.after(0, self.handle_disconnect)
                    break
                # Schedule UI updates safely on the main thread
                self.root.after(0, self.append_message, text)
            except Exception:
                if self.running:
                    try:
                        self.root.after(0, self.handle_disconnect)
                    except tk.TclError:
                        pass
                break

    def on_close(self):
        if self.closed:
            return
        self.closed = True
        self.running = False
        try:
            self.client.close()
        except Exception:
            pass
        try:
            self.root.destroy()
        except tk.TclError:
            pass


if __name__ == "__main__":
    ChatClientUI()
