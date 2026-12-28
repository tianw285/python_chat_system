import hmac
import socket
import threading

HOST = "0.0.0.0"
PORT = 5555

# Whitelisted admin usernames (stored in lowercase for case-insensitive matching)
ADMINS = {"kleenex", "peekle"}
# Password required to log in with an admin username
ADMIN_PASSWORD = "balls123"

# Maps conn -> display_name
clients = {}
# Maps conn -> ip_address
client_ips = {}
# Maps ip_address -> last_known_username
banned_ips = {}

lock = threading.Lock()


def encode_line(message):
    text = message.decode("utf-8", errors="replace") if isinstance(message, bytes) else str(message)
    text = text.replace("\r", "").replace("\n", " ")
    return (text + "\n").encode("utf-8")


def recv_line(conn, buffer):
    """Reads a single newline-delimited UTF-8 line, returning None on EOF."""
    while True:
        nl_index = buffer.find(b"\n")
        if nl_index != -1:
            line = bytes(buffer[:nl_index])
            del buffer[: nl_index + 1]
            return line.decode("utf-8", errors="replace").rstrip("\r")

        chunk = conn.recv(4096)
        if not chunk:
            if buffer:
                line = bytes(buffer)
                buffer.clear()
                return line.decode("utf-8", errors="replace").rstrip("\r")
            return None
        buffer.extend(chunk)


def broadcast(message, sender_conn=None):
    encoded = encode_line(message)
    with lock:
        for client in list(clients.keys()):
            if client != sender_conn:
                try:
                    client.sendall(encoded)
                except Exception:
                    clients.pop(client, None)
                    client_ips.pop(client, None)


def send_private(conn, message):
    try:
        conn.sendall(encode_line(message))
    except Exception:
        pass


def find_client_by_name(target_name):
    """Returns (conn, actual_name) for a case-insensitive username match."""
    with lock:
        for c, name in clients.items():
            if name.lower() == target_name.lower():
                return c, name
    return None, None


def handle_client(conn, addr):
    client_ip = addr[0]
    print(f"[NEW CONNECTION] {addr} connected.")
    username = None
    buffer = bytearray()

    try:
        # 1. Username & admin password handshake loop
        while True:
            raw_name = recv_line(conn, buffer)
            if raw_name is None:
                return

            requested_name = raw_name.strip()

            with lock:
                if client_ip in banned_ips:
                    send_private(conn, "BANNED")
                    print(f"[BLOCKED] Banned IP {client_ip} tried to connect.")
                    return

            if not requested_name or " " in requested_name:
                send_private(conn, "INVALID")
                continue

            is_admin = requested_name.lower() in ADMINS

            if is_admin:
                with lock:
                    taken_names = {name.lower() for name in clients.values()}
                    is_taken = requested_name.lower() in taken_names

                if is_taken:
                    send_private(conn, "TAKEN")
                    continue

                send_private(conn, "AUTH_REQUIRED")
                authenticated = False

                while True:
                    auth_line = recv_line(conn, buffer)
                    if auth_line is None:
                        return

                    if auth_line == "CANCEL":
                        send_private(conn, "AUTH_CANCELLED")
                        break

                    if not auth_line.startswith("PASS:"):
                        send_private(conn, "AUTH_FAILED")
                        continue

                    password = auth_line[5:]
                    if not hmac.compare_digest(password, ADMIN_PASSWORD):
                        print(f"[AUTH FAILED] {addr} entered wrong password for admin '{requested_name}'.")
                        send_private(conn, "AUTH_FAILED")
                        continue

                    # Password matched; re-check ban & uniqueness atomically
                    with lock:
                        if client_ip in banned_ips:
                            send_private(conn, "BANNED")
                            return
                        taken_names = {name.lower() for name in clients.values()}
                        if requested_name.lower() in taken_names:
                            send_private(conn, "TAKEN")
                            break
                        clients[conn] = requested_name
                        client_ips[conn] = client_ip
                        username = requested_name
                        authenticated = True

                    send_private(conn, "OK")
                    break

                if authenticated:
                    break
                continue

            with lock:
                if client_ip in banned_ips:
                    send_private(conn, "BANNED")
                    return

                taken_names = {name.lower() for name in clients.values()}
                if requested_name.lower() in taken_names:
                    is_taken = True
                else:
                    clients[conn] = requested_name
                    client_ips[conn] = client_ip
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
            raw_text = recv_line(conn, buffer)
            if raw_text is None:
                break

            text = raw_text.strip()
            if not text:
                continue

            lower_text = text.lower()
            cmd = lower_text.split(" ", 1)[0]

            # /kick command (admins only)
            if cmd == "/kick":
                if username.lower() not in ADMINS:
                    send_private(conn, "[Server] You do not have permission to use /kick.")
                    continue

                target_name = text[5:].strip()
                if not target_name:
                    send_private(conn, "[Server] Usage: /kick username")
                    continue

                target_conn, actual_target_name = find_client_by_name(target_name)
                if not target_conn:
                    send_private(conn, f"[Server] User '{target_name}' not found.")
                elif target_conn == conn:
                    send_private(conn, "[Server] You cannot kick yourself.")
                else:
                    with lock:
                        clients.pop(target_conn, None)
                        client_ips.pop(target_conn, None)
                    send_private(target_conn, f"[Server] You were kicked by {username}.")
                    try:
                        target_conn.close()
                    except Exception:
                        pass
                    broadcast(f"[Server] {actual_target_name} was kicked by {username}.")
                    print(f"[KICKED] {actual_target_name} was kicked by {username}.")

            # /ban command (admins only)
            elif cmd == "/ban":
                if username.lower() not in ADMINS:
                    send_private(conn, "[Server] You do not have permission to use /ban.")
                    continue

                target_name = text[4:].strip()
                if not target_name:
                    send_private(conn, "[Server] Usage: /ban username")
                    continue

                target_conn, actual_target_name = find_client_by_name(target_name)
                if not target_conn:
                    send_private(conn, f"[Server] User '{target_name}' not found.")
                elif target_conn == conn:
                    send_private(conn, "[Server] You cannot ban yourself.")
                else:
                    with lock:
                        target_ip = client_ips.pop(target_conn, None)
                        clients.pop(target_conn, None)
                        if target_ip:
                            banned_ips[target_ip] = actual_target_name

                    send_private(target_conn, f"[Server] You were banned by {username}.")
                    try:
                        target_conn.close()
                    except Exception:
                        pass
                    broadcast(f"[Server] {actual_target_name} was banned by {username}.")
                    print(f"[BANNED] {actual_target_name} ({target_ip}) was banned by {username}.")

            # /unban command (admins only) - accepts username or IP address
            elif cmd == "/unban":
                if username.lower() not in ADMINS:
                    send_private(conn, "[Server] You do not have permission to use /unban.")
                    continue

                target = text[6:].strip()
                if not target:
                    send_private(conn, "[Server] Usage: /unban username_or_ip")
                    continue

                unbanned_ip = None
                unbanned_name = None

                with lock:
                    if target in banned_ips:
                        unbanned_ip = target
                        unbanned_name = banned_ips.pop(target)
                    else:
                        for ip, name in list(banned_ips.items()):
                            if name.lower() == target.lower():
                                unbanned_ip = ip
                                unbanned_name = banned_ips.pop(ip)
                                break

                if unbanned_ip:
                    send_private(conn, f"[Server] Unbanned {unbanned_name} ({unbanned_ip}).")
                    print(f"[UNBANNED] {unbanned_name} ({unbanned_ip}) was unbanned by {username}.")
                else:
                    send_private(conn, f"[Server] No ban found for '{target}'.")

            # /banlist command (admins only)
            elif cmd == "/banlist":
                if username.lower() not in ADMINS:
                    send_private(conn, "[Server] You do not have permission to use /banlist.")
                    continue

                with lock:
                    if not banned_ips:
                        send_private(conn, "[Server] No users are currently banned.")
                    else:
                        entries = [f"{name} ({ip})" for ip, name in banned_ips.items()]
                        send_private(conn, "[Server] Banned users: " + ", ".join(entries))

            # /msg command (private message)
            elif cmd == "/msg":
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

            # Unknown slash command (prevent mistyped commands like /mgs from leaking publicly)
            elif text.startswith("/"):
                send_private(conn, f"[Server] Unknown command '{cmd}'.")

            # Regular public message
            else:
                broadcast(f"{username}: {text}", sender_conn=conn)

    except Exception:
        pass
    finally:
        with lock:
            removed_name = clients.pop(conn, None)
            client_ips.pop(conn, None)
        try:
            conn.close()
        except Exception:
            pass
        if removed_name:
            broadcast(f"[Server] {removed_name} left the chat.")
            print(f"[DISCONNECTED] {removed_name} ({addr}) left.")
        else:
            print(f"[DISCONNECTED] {addr} left.")


if __name__ == "__main__":
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen()
        print(f"Chat server running on port {PORT}...")

        while True:
            conn, addr = server.accept()
            thread = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            thread.start()
