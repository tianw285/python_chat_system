import json
import socket
import threading
import tkinter as tk
from tkinter import scrolledtext, simpledialog, messagebox

SERVER_IP = "192.168.1.50"  # Replace with Host computer's local IP
PORT = 5556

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
        self.chat_area.pack(fill=tk.BOTH, expand=True, pady=(5, 5))

        input_row = tk.Frame(chat_frame)
        input_row.pack(fill=tk.X)

        self.msg_entry = tk.Entry(input_row, font=("Arial", 10))
        self.msg_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        self.msg_entry.bind("<Return>", self.send_chat)

        tk.Button(input_row, text="Send", command=self.send_chat).pack(side=tk.RIGHT)

    def append_chat(self, text):
        self.chat_area.config(state=tk.NORMAL)
        self.chat_area.insert(tk.END, text + "\n")
        self.chat_area.see(tk.END)
        self.chat_area.config(state=tk.DISABLED)

    def send_chat(self, event=None):
        text = self.msg_entry.get().strip()
        if not text:
            return
        self.msg_entry.delete(0, tk.END)
        if text.lower() == "/quit":
            self.on_close()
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
