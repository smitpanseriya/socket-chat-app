import socket
import threading
import select
import os

HOST = '127.0.0.1'
PORT = 5555

clients = {}
clients_lock = threading.Lock()

def send_with_length_prefix(client_socket, message):
    """Send message with 4-byte length prefix."""
    try:
        message_bytes = message.encode('utf-8')
        length_bytes = len(message_bytes).to_bytes(4, 'big')
        client_socket.send(length_bytes + message_bytes)
    except:
        pass

def receive_full_message(client_socket):
    """Receive complete message handling fragmentation."""
    try:
        length_data = b""
        while len(length_data) < 4:
            chunk = client_socket.recv(4 - len(length_data))
            if not chunk:
                return None
            length_data += chunk
        message_length = int.from_bytes(length_data, 'big')
        message = b""
        while len(message) < message_length:
            chunk = client_socket.recv(min(1024, message_length - len(message)))
            if not chunk:
                return None
            message += chunk
        return message
    except:
        return None

def broadcast(message, sender_socket=None):
    """Broadcast prefixed message to all clients except sender."""
    with clients_lock:
        disconnected = []
        for client_socket in list(clients.keys()):
            if client_socket != sender_socket:
                send_with_length_prefix(client_socket, message)
                # Quick check for disconnection
                try:
                    client_socket.settimeout(0.1)
                    client_socket.recv(0, socket.MSG_PEEK)
                except:
                    disconnected.append(client_socket)
        for client_socket in disconnected:
            remove_client(client_socket)

def remove_client(client_socket):
    """Safely remove disconnected client."""
    with clients_lock:
        if client_socket in clients:
            username = clients[client_socket]
            del clients[client_socket]
            try:
                client_socket.close()
            except:
                pass
            broadcast(f"{username} has left the chat.")

def handle_file_transfer(client_socket, username, filename):
    """Simplified file notification (extend for full transfer)."""
    broadcast(f"{username} sent file: {filename} (saved on server).")

def handle_client(client_socket, address):
    """Handle client with prefixed protocol."""
    username = None
    try:
        # Send prefixed prompt
        send_with_length_prefix(client_socket, "Enter username: ")
        # Receive prefixed username
        username_data = receive_full_message(client_socket)
        if not username_data:
            return
        username = username_data.decode('utf-8').strip()
        if not username:
            return
        with clients_lock:
            clients[client_socket] = username
        print(f"{username} ({address}) connected")
        broadcast(f"{username} has joined the chat.")

        while True:
            ready = select.select([client_socket], [], [], 30)[0]
            if not ready:
                continue
            data = receive_full_message(client_socket)
            if not data:
                break
            decoded = data.decode('utf-8')
            if decoded.startswith("FILE:"):
                parts = decoded.split(':', 1)
                if len(parts) > 1:
                    filename = parts[1]
                    handle_file_transfer(client_socket, username, filename)
            else:
                full_message = f"{username}: {decoded}"
                broadcast(full_message, client_socket)
    except Exception as e:
        print(f"Error with {address}: {e}")
    finally:
        if username:
            remove_client(client_socket)
            print(f"{username} disconnected")

def main():
    """Start server."""
    if not os.path.exists('server_files'):
        os.makedirs('server_files')
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(5)
    print(f"Server running on {HOST}:{PORT}")
    try:
        while True:
            client_socket, address = server.accept()
            thread = threading.Thread(target=handle_client, args=(client_socket, address), daemon=True)
            thread.start()
    except KeyboardInterrupt:
        print("Server shutting down.")
    finally:
        server.close()

if __name__ == "__main__":
    main()