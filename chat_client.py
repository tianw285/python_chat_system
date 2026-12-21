import socket
import threading

SERVER_IP = "192.168.1.50"  # Replace with Host computer's local IP
PORT = 5555

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client.connect((SERVER_IP, PORT))

# 1. Choose a unique display name
while True:
    name = input("Enter your display name: ").strip()
    if not name:
        print("Name cannot be empty. Try again.")
        continue

    client.sendall(name.encode("utf-8"))
    response = client.recv(1024).decode("utf-8").strip()

    if response == "OK":
        break
    elif response == "TAKEN":
        print(f"The name '{name}' is already taken (case-insensitive). Choose another.")
    else:
        print("Invalid name. Try again.")

disconnected = threading.Event()


def receive_messages():
    while True:
        try:
            data = client.recv(1024)
            if not data:
                print("\n[Disconnected from server]")
                disconnected.set()
                break
            print(f"\r{data.decode('utf-8')}\nYou: ", end="", flush=True)
        except:
            disconnected.set()
            break


threading.Thread(target=receive_messages, daemon=True).start()

print(f"Connected as {name}! Type a message and press Enter (type /quit to exit).")
try:
    while not disconnected.is_set():
        msg = input("You: ")
        if disconnected.is_set():
            break
        if msg.strip().lower() == "/quit":
            break
        if msg.strip():
            client.sendall(msg.encode("utf-8"))
except (BrokenPipeError, ConnectionResetError, OSError):
    pass
finally:
    client.close()
