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
        self.build_ui()
        self.root.title(f"Python Chat - {self.username}")
        self.root.deiconify()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        # Start background thread to listen for incoming messages
        threading.Thread(target=self.receive_messages, daemon=True).start()

        self.append_message(f"[System] Connected as {self.username}. Type /quit to exit.")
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
        if self.closed:
            return
        try:
            self.chat_area.config(state=tk.NORMAL)
            self.chat_area.insert(tk.END, message + "\n")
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
