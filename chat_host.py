import socket
import threading

HOST = "0.0.0.0"
PORT = 5555

# Whitelisted admin usernames (stored in lowercase for case-insensitive matching)
ADMINS = {"kleenex", "peekle”, “annnnhilator”, “Mark Twain”}

# Maps conn -> display_name
clients = {}
lock = threading.Lock()


def broadcast(message, sender_conn=None):
    encoded = message.encode("utf-8") if isinstance(message, str) else message
    with lock:
        for client in list(clients.keys()):
            if client != sender_conn:
                try:
                    client.sendall(encoded)
                except:
                    clients.pop(client, None)


def send_private(conn, message):
    try:
        conn.sendall(message.encode("utf-8"))
    except:
        pass


def find_client_by_name(target_name):
    """Returns (conn, actual_name) for a case-insensitive username match."""
    with lock:
        for c, name in clients.items():
            if name.lower() == target_name.lower():
                return c, name
    return None, None


def handle_client(conn, addr):
    print(f"[NEW CONNECTION] {addr} connected.")
    username = None

    try:
        # 1. Username handshake loop
        while True:
            raw_name = conn.recv(1024)
            if not raw_name:
                return

            requested_name = raw_name.decode("utf-8").strip()
            if not requested_name or " " in requested_name:
                send_private(conn, "INVALID")
                continue

            with lock:
                taken_names = {name.lower() for name in clients.values()}
                if requested_name.lower() in taken_names:
                    is_taken = True
                else:
                    clients[conn] = requested_name
                    username = requested_name
                    is_taken = False

            if is_taken:
                send_private(conn, "TAKEN")
            else:
                send_private(conn, "OK")
                break

        print(f"[JOINED] {addr} is now '{username}'.")
        broadcast(f"[Server] {username} joined the chat.", sender_conn=conn)

        # 2. Main message loop
        while True:
            data = conn.recv(1024)
            if not data:
                break

            text = data.decode("utf-8").strip()
            if not text:
                continue

            # /kick command (admins only)
            if text.lower().startswith("/kick "):
                if username.lower() not in ADMINS:
                    send_private(conn, "[Server] You do not have permission to use /kick.")
                    continue

                target_name = text[6:].strip()
                if not target_name:
                    send_private(conn, "[Server] Usage: /kick username")
                    continue

                target_conn, actual_target_name = find_client_by_name(target_name)
                if target_conn:
                    send_private(target_conn, f"[Server] You were kicked by {username}.")
                    target_conn.close()
                    broadcast(f"[Server] {actual_target_name} was kicked by {username}.")
                    print(f"[KICKED] {actual_target_name} was kicked by {username}.")
                else:
                    send_private(conn, f"[Server] User '{target_name}' not found.")

            # /msg command (private message)
            elif text.lower().startswith("/msg "):
                parts = text.split(" ", 2)
                if len(parts) < 3 or not parts[2].strip():
                    send_private(conn, "[Server] Usage: /msg username message")
                    continue

                target_name = parts[1].strip()
                pm_text = parts[2].strip()

                target_conn, actual_target_name = find_client_by_name(target_name)
                if not target_conn:
                    send_private(conn, f"[Server] User '{target_name}' not found.")
                elif target_conn == conn:
                    send_private(conn, "[Server] You cannot private message yourself.")
                else:
                    send_private(target_conn, f"[PM from {username}] {pm_text}")
                    send_private(conn, f"[PM to {actual_target_name}] {pm_text}")

            # Regular public message
            else:
                broadcast(f"{username}: {text}", sender_conn=conn)

    except:
        pass
    finally:
        with lock:
            removed_name = clients.pop(conn, None)
        try:
            conn.close()
        except:
            pass
        if removed_name:
            broadcast(f"[Server] {removed_name} left the chat.")
            print(f"[DISCONNECTED] {removed_name} ({addr}) left.")
        else:
            print(f"[DISCONNECTED] {addr} left.")


with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()
    print(f"Chat server running on port {PORT}...")

    while True:
        conn, addr = server.accept()
        thread = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
        thread.start()
