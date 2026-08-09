import socket
import threading
import os

HOST = '127.0.0.1'
PORT = 5555

def receive_full_message(client_socket):
    """Receive complete prefixed message."""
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

def send_with_length_prefix(client_socket, message):
    """Send prefixed message."""
    try:
        message_bytes = message.encode('utf-8')
        length_bytes = len(message_bytes).to_bytes(4, 'big')
        client_socket.send(length_bytes + message_bytes)
    except Exception as e:
        print(f"Send error: {e}")

def receive_messages(client_socket):
    """Loop to receive and print messages."""
    while True:
        message = receive_full_message(client_socket)
        if not message:
            print("Disconnected from server.")
            break
        print(message.decode('utf-8'))

def send_file(client_socket, filepath):
    """Send file metadata (prefixed)."""
    if not os.path.exists(filepath):
        print("File not found.")
        return
    filename = os.path.basename(filepath)
    send_with_length_prefix(client_socket, f"FILE:{filename}")
    print(f"File {filename} send request sent to server.")

def main():
    """Client main loop."""
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client.connect((HOST, PORT))
        # Receive prefixed prompt
        prompt_data = receive_full_message(client)
        if prompt_data:
            print(prompt_data.decode('utf-8'), end='')
        username = input().strip() or "Anonymous"
        send_with_length_prefix(client, username)

        receive_thread = threading.Thread(target=receive_messages, args=(client,), daemon=True)
        receive_thread.start()

        print("Connected! Type messages, 'file: <path>', or 'quit'.")
        while True:
            message = input().strip()
            if message.lower() == 'quit':
                break
            if message.startswith('file:'):
                filepath = message[5:].strip()
                send_file(client, filepath)
            else:
                send_with_length_prefix(client, message)
    except Exception as e:
        print(f"Error: {e}")
    finally:
        client.close()

if __name__ == "__main__":
    main()