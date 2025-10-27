import socket
import threading
import sys

# Holds the mapping of Peers (Port Number -> IP Address).
# Ex: { 5001: '192.168.1.10', 5002: '192.168.1.11' }
peer_registry = {}

# Holds the mapping of Files (File Name -> List of Peers).
# Ex: { 'a.dat': [('192.168.1.10', 5001)], 'b.dat': [...] }
file_registry = {}

# Use a single lock to prevent concurrent access to both registries.
# (Prevents two threads from modifying the registries simultaneously)
registry_lock = threading.Lock()

def main():
    """
    Main function to start the server.
    Parses command-line arguments and initiates the server.
    """
    if len(sys.argv) != 2:
        print("Usage: python P2PFileSharingServer.py <Port Number>")
        sys.exit(1)
    
    try:
        server_port = int(sys.argv[1])
    except ValueError:
        print("Error: Port number must be an integer.")
        sys.exit(1)

    print(f"Central Server starting on port {server_port}...")
    start_server(server_port)


def start_server(port):
    """
    Creates a TCP socket server on the specified port,
    listens for connections, and spawns a new thread for each connection.
    """
    server_socket = None
    try:
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.bind(('0.0.0.0', port))
        server_socket.listen(5)
        print(f"Server is listening on port {port}...")
        
        while True:
            connection_socket, addr = server_socket.accept()
            print(f"Accepted new connection from: {addr}")
            
            client_thread = threading.Thread(
                target=handle_client, 
                args=(connection_socket, addr)
            )
            client_thread.start()

    except OSError as e:
        print(f"Server error: {e}")
    except KeyboardInterrupt:
        print("\nServer shutting down (Ctrl+C)...")
    finally:
        if server_socket:
            server_socket.close()
            print("Server socket closed.")


def handle_client(connection_socket, addr):
    """
    Handles a single connection from a peer.
    This function is always executed by a worker thread.
    """
    client_ip = addr[0] 
    print(f"Thread created for [{client_ip}:{addr[1]}]")
    
    try:
        data = connection_socket.recv(1024)
        if not data:
            print(f"[{client_ip}:{addr[1]}] No data received, closing connection.")
            return

        command = data.decode('utf-8').strip()
        print(f"[{client_ip}:{addr[1]}] Received command: {command}")

        # --- COMMAND PARSING ---

        # 1. START SERVING <Port Number> END
        if command.startswith("START SERVING") and command.endswith("END"):
            try:
                parts = command.split()
                if len(parts) != 4:
                    raise ValueError("Invalid command format (length)")
                
                peer_server_port = int(parts[2])
                
                registry_lock.acquire()
                try:
                    peer_registry[peer_server_port] = client_ip
                    print(f"Registry updated: Peer {client_ip}:{peer_server_port}")
                finally:
                    registry_lock.release()

                connection_socket.sendall("SERVING_OK".encode('utf-8'))
                
            except (ValueError, IndexError):
                print(f"[{client_ip}:{addr[1]}] Invalid START SERVING command: {command}")
                connection_socket.sendall("ERROR: Invalid command".encode('utf-8'))
        
        # 2. START PROVIDING <Port> <Number> <<Files>...> END
        elif command.startswith("START PROVIDING") and command.endswith("END"):
            try:
                parts = command.split()
                if len(parts) < 5: 
                    raise ValueError("Invalid command format (too short)")

                peer_port = int(parts[2])
                num_files = int(parts[3])
                file_names = parts[4:-1] 

                if len(file_names) != num_files:
                    raise ValueError(f"File count mismatch: Expected {num_files}, Got {len(file_names)}")

                registry_lock.acquire()
                try:
                    if peer_port not in peer_registry:
                        raise ValueError(f"Unknown Peer: {peer_port}. Must send START SERVING first.")
                    
                    peer_ip = peer_registry[peer_port]
                    peer_address = (peer_ip, peer_port) 

                    for file_name in file_names:
                        if file_name not in file_registry:
                            file_registry[file_name] = []
                        
                        if peer_address not in file_registry[file_name]:
                            file_registry[file_name].append(peer_address)
                    
                    print(f"Registry updated: Peer {peer_address} added {num_files} file(s).")

                finally:
                    registry_lock.release()

                connection_socket.sendall("PROVIDING_OK".encode('utf-8'))

            except (ValueError, IndexError) as e:
                print(f"[{client_ip}:{addr[1]}] Invalid START PROVIDING command: {command} - Error: {e}")
                connection_socket.sendall(f"ERROR: Invalid command - {e}".encode('utf-8'))

        # 3. START SEARCH <File Name> END
        elif command.startswith("START SEARCH") and command.endswith("END"):
            try:
                parts = command.split()
                if len(parts) != 4:
                    raise ValueError("Invalid command format (length)")
                
                file_name_to_search = parts[2]
                
                providers_list = []
                registry_lock.acquire()
                try:
                    providers_list = file_registry.get(file_name_to_search, [])
                finally:
                    registry_lock.release()

                response = "START PROVIDERS "
                if not providers_list:
                    response += "END"
                else:
                    address_strings = [f"{ip}:{port}" for ip, port in providers_list]
                    response += " ".join(address_strings) + " END"
                
                print(f"Search query: '{file_name_to_search}'. Providers found: {providers_list}")
                connection_socket.sendall(response.encode('utf-8'))

            except (ValueError, IndexError) as e:
                print(f"[{client_ip}:{addr[1]}] Invalid START SEARCH command: {command} - Error: {e}")
                connection_socket.sendall(f"ERROR: Invalid command - {e}".encode('utf-8'))

        else:
            print(f"[{client_ip}:{addr[1]}] Unknown command: {command}")
            connection_socket.sendall("ERROR: Unknown command".encode('utf-8'))

    except Exception as e:
        print(f"Error [{client_ip}:{addr[1]}]: {e}")
    finally:
        connection_socket.close()
        print(f"Connection [{client_ip}:{addr[1]}] closed.")


if __name__ == "__main__":
    main()