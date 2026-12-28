import hmac
import json
import random
import socket
import threading

HOST = "0.0.0.0"
PORT = 5556

ADMINS = {"kleenex", "peekle"}
# Password required to log in with an admin username
ADMIN_PASSWORD = "adminpassword"
COLORS = ["Red", "Blue", "Green", "Yellow"]

clients = {}  # conn -> username
client_ips = {}  # conn -> ip_address
banned_ips = {}  # ip_address -> last_known_username
lock = threading.Lock()

# Game state
game_active = False
deck = []
discard_pile = []
current_color = None
turn_order = []  # list of usernames
hands = {}  # username -> list of {"color": ..., "value": ...}
turn_index = 0
direction = 1  # 1 = clockwise, -1 = counter-clockwise


def send_json(conn, payload):
    try:
        data = (json.dumps(payload) + "\n").encode("utf-8")
        conn.sendall(data)
    except Exception:
        pass


def broadcast_json(payload, exclude_conn=None):
    data = (json.dumps(payload) + "\n").encode("utf-8")
    for c in list(clients.keys()):
        if c != exclude_conn:
            try:
                c.sendall(data)
            except Exception:
                pass


def broadcast_chat(text, exclude_conn=None):
    broadcast_json({"type": "chat", "text": text}, exclude_conn=exclude_conn)


def create_deck():
    new_deck = []
    for color in COLORS:
        new_deck.append({"color": color, "value": "0"})
        for val in ["1", "2", "3", "4", "5", "6", "7", "8", "9", "Skip", "Reverse", "+2"]:
            new_deck.append({"color": color, "value": val})
            new_deck.append({"color": color, "value": val})
    for _ in range(4):
        new_deck.append({"color": "Wild", "value": "Wild"})
        new_deck.append({"color": "Wild", "value": "Wild +4"})
    random.shuffle(new_deck)
    return new_deck


def draw_from_deck(count=1):
    global deck, discard_pile
    drawn = []
    for _ in range(count):
        if not deck:
            if len(discard_pile) > 1:
                top = discard_pile.pop()
                deck = discard_pile
                random.shuffle(deck)
                discard_pile = [top]
            else:
                break
        drawn.append(deck.pop())
    return drawn


def broadcast_state():
    """Sends each player the public table state plus their own private hand."""
    top_card = discard_pile[-1] if discard_pile else None
    player_counts = {name: len(hands.get(name, [])) for name in turn_order}
    current_turn = turn_order[turn_index] if (game_active and turn_order) else None

    for conn, uname in list(clients.items()):
        state = {
            "type": "state",
            "game_active": game_active,
            "top_card": top_card,
            "current_color": current_color,
            "current_turn": current_turn,
            "direction": direction,
            "players": turn_order if game_active else list(clients.values()),
            "counts": player_counts,
            "hand": hands.get(uname, []),
        }
        send_json(conn, state)


def start_game():
    global game_active, deck, discard_pile, current_color, turn_order, hands, turn_index, direction
    if len(clients) < 2:
        broadcast_chat("[UNO] Need at least 2 players to start.")
        return

    game_active = True
    deck = create_deck()
    turn_order = list(clients.values())
    random.shuffle(turn_order)
    hands = {name: draw_from_deck(7) for name in turn_order}
    turn_index = 0
    direction = 1

    # Flip first non-Wild card to start the discard pile
    first_card = draw_from_deck(1)[0]
    while first_card["color"] == "Wild":
        deck.insert(0, first_card)
        first_card = draw_from_deck(1)[0]

    discard_pile = [first_card]
    current_color = first_card["color"]

    broadcast_chat(f"[UNO] Game started! Turn order: {', '.join(turn_order)}")
    broadcast_state()


def advance_turn(steps=1):
    global turn_index
    if turn_order:
        turn_index = (turn_index + direction * steps) % len(turn_order)


def handle_play_card(conn, username, card_index, chosen_color):
    global game_active, current_color, direction

    if not game_active or turn_order[turn_index] != username:
        send_json(conn, {"type": "chat", "text": "[UNO] It is not your turn."})
        return

    player_hand = hands.get(username, [])
    if not (0 <= card_index < len(player_hand)):
        return

    card = player_hand[card_index]
    top_card = discard_pile[-1]

    # Validate play
    is_valid = (
        card["color"] == "Wild"
        or card["color"] == current_color
        or card["value"] == top_card["value"]
    )
    if not is_valid:
        send_json(conn, {"type": "chat", "text": "[UNO] You cannot play that card!"})
        return

    # Play the card
    player_hand.pop(card_index)
    discard_pile.append(card)

    if card["color"] == "Wild":
        current_color = chosen_color if chosen_color in COLORS else random.choice(COLORS)
        broadcast_chat(f"[UNO] {username} played {card['value']} and chose {current_color}!")
    else:
        current_color = card["color"]
        broadcast_chat(f"[UNO] {username} played {card['color']} {card['value']}.")

    # Check UNO / Win
    if len(player_hand) == 1:
        broadcast_chat(f"[UNO] {username} has UNO! (1 card left)")
    elif len(player_hand) == 0:
        broadcast_chat(f"[UNO] {username} WINS THE GAME!")
        game_active = False
        broadcast_state()
        return

    # Apply special card effects
    val = card["value"]
    if val == "Skip":
        advance_turn(2)
    elif val == "Reverse":
        direction *= -1
        # In 2-player UNO, Reverse acts like Skip
        advance_turn(2 if len(turn_order) == 2 else 1)
    elif val == "+2":
        advance_turn(1)
        victim = turn_order[turn_index]
        hands[victim].extend(draw_from_deck(2))
        broadcast_chat(f"[UNO] {victim} drew 2 cards and was skipped!")
        advance_turn(1)
    elif val == "Wild +4":
        advance_turn(1)
        victim = turn_order[turn_index]
        hands[victim].extend(draw_from_deck(4))
        broadcast_chat(f"[UNO] {victim} drew 4 cards and was skipped!")
        advance_turn(1)
    else:
        advance_turn(1)

    broadcast_state()


def handle_draw_card(conn, username):
    if not game_active or turn_order[turn_index] != username:
        send_json(conn, {"type": "chat", "text": "[UNO] It is not your turn."})
        return

    drawn = draw_from_deck(1)
    if drawn:
        hands[username].extend(drawn)
        broadcast_chat(f"[UNO] {username} drew a card.")
    advance_turn(1)
    broadcast_state()


def remove_player_from_game(removed):
    """Removes a player from an active UNO match (caller must hold lock)."""
    global game_active, turn_index
    if game_active and removed in turn_order:
        idx = turn_order.index(removed)
        turn_order.remove(removed)
        hands.pop(removed, None)
        if len(turn_order) < 2:
            game_active = False
            broadcast_chat("[UNO] Not enough players left. Game ended.")
        else:
            if idx < turn_index:
                turn_index -= 1
            turn_index %= len(turn_order)


def handle_client(conn, addr):
    client_ip = addr[0]
    print(f"[NEW CONNECTION] {addr}")
    username = None
    buffer = ""

    try:
        while True:
            chunk = conn.recv(4096)
            if not chunk:
                break
            buffer += chunk.decode("utf-8", errors="replace")

            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                if not line.strip():
                    continue
                try:
                    msg = json.loads(line)
                except json.JSONDecodeError:
                    continue
                mtype = msg.get("type")

                # 1. Login handshake
                if username is None:
                    if mtype == "login":
                        req_name = msg.get("name", "").strip()
                        with lock:
                            if client_ip in banned_ips:
                                send_json(conn, {"type": "login_res", "status": "BANNED"})
                                print(f"[BLOCKED] Banned IP {client_ip} tried to connect.")
                                return

                        if not req_name or " " in req_name:
                            send_json(conn, {"type": "login_res", "status": "INVALID"})
                            continue
                        with lock:
                            if client_ip in banned_ips:
                                send_json(conn, {"type": "login_res", "status": "BANNED"})
                                return
                            taken = {n.lower() for n in clients.values()}
                            if req_name.lower() in taken:
                                send_json(conn, {"type": "login_res", "status": "TAKEN"})
                                continue

                            if req_name.lower() in ADMINS:
                                password = msg.get("password")
                                if password is None:
                                    send_json(conn, {"type": "login_res", "status": "AUTH_REQUIRED"})
                                    continue
                                if not hmac.compare_digest(str(password), ADMIN_PASSWORD):
                                    print(f"[AUTH FAILED] {addr} entered wrong password for admin '{req_name}'.")
                                    send_json(conn, {"type": "login_res", "status": "AUTH_FAILED"})
                                    continue

                            clients[conn] = req_name
                            client_ips[conn] = client_ip
                            username = req_name
                            send_json(conn, {"type": "login_res", "status": "OK"})
                            broadcast_chat(f"[Server] {username} joined the lobby.")
                            broadcast_state()
                    continue

                # 2. Actions after login
                with lock:
                    if mtype == "chat":
                        text = msg.get("text", "").strip()
                        if not text:
                            continue
                        cmd = text.lower().split(" ", 1)[0]

                        if cmd == "/kick":
                            if username.lower() not in ADMINS:
                                send_json(conn, {"type": "chat", "text": "[Server] No permission to /kick."})
                            else:
                                target = text[5:].strip().lower()
                                if not target:
                                    send_json(conn, {"type": "chat", "text": "[Server] Usage: /kick username"})
                                else:
                                    target_conn = next((c for c, n in clients.items() if n.lower() == target), None)
                                    if not target_conn:
                                        send_json(conn, {"type": "chat", "text": f"[Server] User '{target}' not found."})
                                    elif target_conn == conn:
                                        send_json(conn, {"type": "chat", "text": "[Server] You cannot kick yourself."})
                                    else:
                                        t_name = clients.pop(target_conn)
                                        client_ips.pop(target_conn, None)
                                        send_json(target_conn, {"type": "chat", "text": f"[Server] You were kicked by {username}."})
                                        try:
                                            target_conn.close()
                                        except Exception:
                                            pass
                                        broadcast_chat(f"[Server] {t_name} was kicked by {username}.")
                                        remove_player_from_game(t_name)
                                        broadcast_state()

                        elif cmd == "/ban":
                            if username.lower() not in ADMINS:
                                send_json(conn, {"type": "chat", "text": "[Server] No permission to /ban."})
                            else:
                                target = text[4:].strip().lower()
                                if not target:
                                    send_json(conn, {"type": "chat", "text": "[Server] Usage: /ban username"})
                                else:
                                    target_conn = next((c for c, n in clients.items() if n.lower() == target), None)
                                    if not target_conn:
                                        send_json(conn, {"type": "chat", "text": f"[Server] User '{target}' not found."})
                                    elif target_conn == conn:
                                        send_json(conn, {"type": "chat", "text": "[Server] You cannot ban yourself."})
                                    else:
                                        t_name = clients.pop(target_conn)
                                        t_ip = client_ips.pop(target_conn, None)
                                        if t_ip:
                                            banned_ips[t_ip] = t_name
                                        send_json(target_conn, {"type": "chat", "text": f"[Server] You were banned by {username}."})
                                        try:
                                            target_conn.close()
                                        except Exception:
                                            pass
                                        broadcast_chat(f"[Server] {t_name} was banned by {username}.")
                                        print(f"[BANNED] {t_name} ({t_ip}) was banned by {username}.")
                                        remove_player_from_game(t_name)
                                        broadcast_state()

                        elif cmd == "/unban":
                            if username.lower() not in ADMINS:
                                send_json(conn, {"type": "chat", "text": "[Server] No permission to /unban."})
                            else:
                                target = text[6:].strip()
                                if not target:
                                    send_json(conn, {"type": "chat", "text": "[Server] Usage: /unban username_or_ip"})
                                else:
                                    unbanned_ip = None
                                    unbanned_name = None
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
                                        broadcast_chat(f"[Server] {unbanned_name} was unbanned by {username}.")
                                        print(f"[UNBANNED] {unbanned_name} ({unbanned_ip}) was unbanned by {username}.")
                                    else:
                                        send_json(conn, {"type": "chat", "text": f"[Server] No ban found for '{target}'."})

                        elif cmd == "/banlist":
                            if username.lower() not in ADMINS:
                                send_json(conn, {"type": "chat", "text": "[Server] No permission to /banlist."})
                            elif not banned_ips:
                                send_json(conn, {"type": "chat", "text": "[Server] No users are currently banned."})
                            else:
                                entries = [f"{name} ({ip})" for ip, name in banned_ips.items()]
                                send_json(conn, {"type": "chat", "text": "[Server] Banned users: " + ", ".join(entries)})

                        else:
                            broadcast_chat(f"{username}: {text}")

                    elif mtype == "start":
                        if not game_active:
                            start_game()

                    elif mtype == "play":
                        handle_play_card(conn, username, msg.get("index", -1), msg.get("color"))

                    elif mtype == "draw":
                        handle_draw_card(conn, username)

    except Exception:
        pass
    finally:
        with lock:
            removed = clients.pop(conn, None)
            client_ips.pop(conn, None)
            if removed:
                broadcast_chat(f"[Server] {removed} left the lobby.")
                remove_player_from_game(removed)
                broadcast_state()
        try:
            conn.close()
        except Exception:
            pass
        print(f"[DISCONNECTED] {addr}")


if __name__ == "__main__":
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen()
        print(f"UNO server running on port {PORT}...")

        while True:
            conn, addr = server.accept()
            threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
