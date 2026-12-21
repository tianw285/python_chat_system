import socket
import threading
import tkinter as tk
from tkinter import scrolledtext, simpledialog, messagebox

SERVER_IP = "192.168.1.50"  # Replace with Host computer's local IP
PORT = 5555


class ChatClientUI:
    def __init__(self):
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.username = None
        self.running = True

        # Create the main window (hidden until login succeeds)
        self.root = tk.Tk()
        self.root.title("Python Chat")
        self.root.geometry("500x450")
        self.root.withdraw()

        # Connect to the server
        try:
            self.client.connect((SERVER_IP, PORT))
        except Exception as e:
            messagebox.showerror("Connection Error", f"Could not connect to server:\n{e}")
            self.root.destroy()
            return

        # Complete the username handshake
        if not self.login():
            self.client.close()
            self.root.destroy()
            return

        # Build the chat UI and show the window
        self.build_ui()
        self.root.title(f"Python Chat - {self.username}")
        self.root.deiconify()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        # Start background thread to listen for incoming messages
        threading.Thread(target=self.receive_messages, daemon=True).start()

        self.append_message(f"[System] Connected as {self.username}. Type /quit to exit.")
        self.root.mainloop()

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
                self.client.sendall(name.encode("utf-8"))
                response = self.client.recv(1024).decode("utf-8").strip()
            except Exception:
                messagebox.showerror("Disconnected", "You were disconnected (you may be banned).")
                return False

            if response == "OK":
                self.username = name
                return True
            elif response == "TAKEN":
                prompt = f"'{name}' is already taken. Choose another name:"
            elif response == "BANNED":
                messagebox.showerror("Banned", "Your IP address is banned from this server.")
                return False
            else:
                prompt = "Invalid name. Try again:"

    def build_ui(self):
        # Scrollable message display area
        self.chat_area = scrolledtext.ScrolledText(
            self.root, wrap=tk.WORD, state=tk.DISABLED, font=("Arial", 10)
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
            input_frame, text="Send", width=10, command=self.send_message
        )
        self.send_button.pack(side=tk.RIGHT)

    def append_message(self, message):
        self.chat_area.config(state=tk.NORMAL)
        self.chat_area.insert(tk.END, message + "\n")
        self.chat_area.see(tk.END)  # Auto-scroll to the newest message
        self.chat_area.config(state=tk.DISABLED)

    def send_message(self, event=None):
        msg = self.msg_entry.get().strip()
        if not msg:
            return

        self.msg_entry.delete(0, tk.END)

        if msg.lower() == "/quit":
            self.on_close()
            return

        try:
            self.client.sendall(msg.encode("utf-8"))
            # Show regular messages locally (server handles feedback for / commands)
            if not msg.startswith("/"):
                self.append_message(f"You: {msg}")
        except Exception:
            self.append_message("[System] Failed to send message. Disconnected.")

    def receive_messages(self):
        while self.running:
            try:
                data = self.client.recv(1024)
                if not data:
                    self.root.after(0, self.append_message, "[System] Disconnected from server.")
                    break
                text = data.decode("utf-8")
                # Schedule UI updates safely on the main thread
                self.root.after(0, self.append_message, text)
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
    ChatClientUI()
