import socket
import threading
import sys
import os 
import time 

def main():
    """
    Main entry point for the Peer program.
    Parses command-line arguments and starts the peer.
    """
    if len(sys.argv) != 4:
        print("Usage: python P2PFileSharingPeer.py <Server IP>:<Server Port> <File Repository> <Schedule File>")
        sys.exit(1)
        
    try:
        server_addr_str = sys.argv[1]
        server_ip, server_port_str = server_addr_str.split(':')
        server_port = int(server_port_str)
        server_address = (server_ip, server_port) 

        repository_path = sys.argv[2]
        schedule_file_path = sys.argv[3]

        if not os.path.isdir(repository_path):
            print(f"Error: Repository folder not found: {repository_path}")
            sys.exit(1)
        
        if not os.path.isfile(schedule_file_path):
            print(f"Error: Schedule file not found: {schedule_file_path}")
            sys.exit(1)
            
        print("Peer starting...")
        print(f"  Central Server Address: {server_address}")
        print(f"  File Repository: {repository_path}")
        print(f"  Schedule File: {schedule_file_path}")
        
        start_peer(server_address, repository_path, schedule_file_path)
        
    except ValueError:
        print("Error: Invalid Server address format. Expected: <IP>:<Port>")
        sys.exit(1)
    except Exception as e:
        print(f"An error occurred: {e}")
        sys.exit(1)


def send_command_to_server(server_address, command):
    """
    Helper function to send a single command to the Central Server
    and receive a response.
    """
    response = ""
    try:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.connect(server_address)
        client_socket.sendall(command.encode('utf-8'))
        response_data = client_socket.recv(1024)
        response = response_data.decode('utf-8').strip()
        
    except socket.error as e:
        print(f"[Error] Could not connect to server ({server_address}): {e}")
        return None # Return None on failure
    except Exception as e:
        print(f"[Error] Unexpected error in server communication: {e}")
        return None
    finally:
        if 'client_socket' in locals():
            client_socket.close()
            
    return response


def download_file_part(peer_address_str, file_name, start_byte, end_byte, output_file_path):
    """
    Connects to a single peer (provider) to download a file part.
    Sends 'START DOWNLOAD' command and writes the received binary data
    directly to the correct position in the 'output_file_path'.
    """
    try:
        peer_ip, peer_port_str = peer_address_str.split(':')
        peer_port = int(peer_port_str)
        peer_address = (peer_ip, peer_port)

        print(f"[Download Thread {peer_address}] Connecting for '{file_name}' [{start_byte}-{end_byte}]...")
        
        download_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        download_socket.connect(peer_address)
        
        command = f"START DOWNLOAD {file_name} {start_byte} {end_byte} END"
        download_socket.sendall(command.encode('utf-8'))
        
        # Receive the binary data
        total_bytes_to_receive = (end_byte - start_byte) + 1
        received_data = b"" 
        
        # Loop recv until all expected data is received
        while len(received_data) < total_bytes_to_receive:
            buffer_size = min(4096, total_bytes_to_receive - len(received_data))
            chunk = download_socket.recv(buffer_size)
            if not chunk:
                raise Exception("Connection closed prematurely, file part is incomplete.")
            received_data += chunk
            
        print(f"[Download Thread {peer_address}] Received {len(received_data)} bytes.")

        # Write the received data chunk to the correct position on disk
        try:
            with open(output_file_path, 'r+b') as f: # 'r+b' = read/write binary
                f.seek(start_byte) # Go to the correct position
                f.write(received_data) # Write the data
            print(f"[Download Thread {peer_address}] Wrote bytes [{start_byte}-{end_byte}] of '{file_name}' to disk.")
        except IOError as e:
            print(f"[Download Thread {peer_address}] Error: File write error {output_file_path} - {e}")
            
    except (socket.error, ValueError) as e:
        print(f"[Download Thread Error] Connection to {peer_address_str}: {e}")
    except Exception as e:
        print(f"[Download Thread Error] Unexpected: {e}")
    finally:
        if 'download_socket' in locals():
            download_socket.close()


def start_peer(server_address, repo_path, schedule_path):
    """
    Main function that manages the Peer's logic.
    Starts the two main roles (threads): Server and Client.
    """
    
    # --- 1. Start the "Server Role" Thread ---
    peer_server_socket = None
    my_listening_port = -1
    try:
        peer_server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        peer_server_socket.bind(('0.0.0.0', 0)) # Port 0 lets OS pick a free port
        my_listening_port = peer_server_socket.getsockname()[1]
        print(f"[Main Thread] Selected Port {my_listening_port} for server role.")
        
        server_thread = threading.Thread(
            target=start_peer_server_role, 
            args=(peer_server_socket, repo_path)
        )
        
        # This thread is NOT a daemon. This ensures that the program
        # does not exit even if the main (client) thread finishes its tasks.
        # The program will keep running as long as this server thread is alive.
        server_thread.daemon = False 
        server_thread.start()

    except OSError as e:
        print(f"[Main Thread] Could not start server role: {e}")
        if peer_server_socket: peer_server_socket.close()
        sys.exit(1)

    # --- 2. "Client Role" (Main Thread) - REGISTRATION PHASE ---
    print(f"[Main Thread] Client role starting.")
    serve_command = f"START SERVING {my_listening_port} END"
    response = send_command_to_server(server_address, serve_command)
    
    if response != "SERVING_OK":
        print(f"[Error] Server did not accept 'START SERVING'. Response: {response}")
        return 
    print(f"[Main Thread] Server response: {response}. Registered successfully.")
    
    # Register initial files in the repository
    try:
        initial_files = [f for f in os.listdir(repo_path) if os.path.isfile(os.path.join(repo_path, f))]
    except OSError as e:
        print(f"[Error] Could not read repository folder: {e}")
        return

    if not initial_files:
        print(f"[Main Thread] Repository ({repo_path}) is empty.")
    else:
        file_list_str = " ".join(initial_files)
        num_files = len(initial_files)
        provide_command = f"START PROVIDING {my_listening_port} {num_files} {file_list_str} END"
        print(f"[Main Thread] Registering {num_files} file(s) with server: {file_list_str}")
        response = send_command_to_server(server_address, provide_command)
        
        if response != "PROVIDING_OK":
            print(f"[Error] Server did not accept 'START PROVIDING'. Response: {response}")
            return
        print(f"[Main Thread] Server response: {response}. Files registered successfully.")
        
    print("[Main Thread] Initial registration complete.")
    
    # --- 3. "Client Role" (Main Thread) - SCHEDULE (TASK) PHASE ---
    print(f"[Main Thread] Processing schedule file: {schedule_path}")
    files_to_download = []
    
    try:
        with open(schedule_path, 'r') as f:
            for line in f:
                line = line.strip()
                if not line: continue
                
                if line.startswith("wait"):
                    parts = line.split()
                    if len(parts) == 2:
                        wait_ms = int(parts[1])
                        print(f"[Main Thread] Waiting for {wait_ms} milliseconds...")
                        time.sleep(wait_ms / 1000.0) # time.sleep is in seconds
                else:
                    parts = line.split(':')
                    if len(parts) == 2:
                        files_to_download.append( (parts[0], int(parts[1])) )
                    
    except (IOError, ValueError) as e:
        print(f"[Error] Could not read or parse schedule file: {e}")
        return

    print(f"[Main Thread] Found {len(files_to_download)} file(s) to download.")
    
    for file_name, file_size in files_to_download:
        print(f"[Main Thread] Searching providers for '{file_name}' (Size: {file_size})...")
        
        search_command = f"START SEARCH {file_name} END"
        response = send_command_to_server(server_address, search_command)
        
        if response is None:
            print(f"[Error] Could not contact server while searching for '{file_name}'.")
            continue 
        
        if not response.startswith("START PROVIDERS") or not response.endswith("END"):
            print(f"[Error] Invalid search response from server: {response}")
            continue

        provider_part = response[len("START PROVIDERS "):-len(" END")]
        
        if not provider_part:
            print(f"[Main Thread] No providers found for '{file_name}'.")
            continue
            
        provider_addresses = provider_part.split()
        print(f"[Main Thread] Found {len(provider_addresses)} provider(s) for '{file_name}': {provider_addresses}")

        # Parallel Download Logic
        num_providers = len(provider_addresses)
        chunk_size = file_size // num_providers
        download_threads = []
        start_byte = 0
        
        # Create the empty destination file before starting threads
        output_path = os.path.join(repo_path, file_name)
        try:
            with open(output_path, 'wb') as f: 
                pass 
            # Pre-allocate file size for safe parallel writing
            if os.name != 'nt': # 'truncate' is problematic on Windows
                os.truncate(output_path, file_size)
        except OSError as e:
            print(f"[Error] Could not create download file: {output_path} - {e}")
            continue
            
        for i in range(num_providers):
            end_byte = start_byte + chunk_size - 1
            if i == num_providers - 1:
                end_byte = file_size - 1 # Last chunk gets the remainder
                
            provider_addr = provider_addresses[i]
            
            dl_thread = threading.Thread(
                target=download_file_part,
                args=(provider_addr, file_name, start_byte, end_byte, output_path)
            )
            dl_thread.start()
            download_threads.append(dl_thread)
            
            start_byte = end_byte + 1
            
        print(f"[Main Thread] Started {len(download_threads)} download thread(s) for '{file_name}'. Waiting for completion...")
        for t in download_threads:
            t.join() # Wait for this specific download thread to finish

        print(f"[Main Thread] Download complete for '{file_name}'.")
        
        # Notify the server about the newly downloaded file
        provide_command = f"START PROVIDING {my_listening_port} 1 {file_name} END"
        response = send_command_to_server(server_address, provide_command)
        if response != "PROVIDING_OK":
            print(f"[Error] Server did not accept post-download 'START PROVIDING': {response}")
        else:
            print(f"[Main Thread] Notified server of newly downloaded file: '{file_name}'.")

    
    print("[Main Thread] All schedule tasks completed.")

    # Create the 'done' file in the working directory
    try:
        with open('done', 'w') as f:
            pass
        print("[Main Thread] 'done' file created successfully.")
    except IOError as e:
        print(f"[Error] Could not create 'done' file: {e}")
    
    print("[Main Thread] Client (task) thread finished.")
    print("[Main Thread] Server thread continues to run in background (Press Ctrl+C to exit).")


def start_peer_server_role(server_socket, repo_path):
    """
    Function that manages the Peer's "Server Role" (listening for other peers).
    This runs in a separate, non-daemon thread.
    """
    try:
        server_socket.listen(5)
        print(f"[Peer Server Thread] Listening for file requests from other peers...")
        
        while True:
            download_socket, addr = server_socket.accept()
            print(f"[Peer Server Thread] Accepted new download request from: {addr}")
            
            # Spawn a new worker thread to handle this download request
            download_thread = threading.Thread(
                target=handle_download_request,
                args=(download_socket, addr, repo_path)
            )
            download_thread.daemon = True # Download threads can be daemons
            download_thread.start()
            
    except OSError as e:
        print(f"[Peer Server Thread] Listening error: {e}")
    except KeyboardInterrupt:
        # This will be triggered when Ctrl+C is pressed in the main thread
        print("\n[Peer Server Thread] Shutting down.")
    finally:
        server_socket.close()
        print("[Peer Server Thread] Closed.")


def handle_download_request(connection_socket, addr, repo_path):
    """
    Function that handles a single 'START DOWNLOAD' request from another peer.
    This runs in a worker thread.
    """
    print(f"[Download Request Thread {addr}] Started.")
    try:
        # 1. Receive the command
        data = connection_socket.recv(1024)
        if not data:
            print(f"[Download Request Thread {addr}] No data received.")
            return

        command = data.decode('utf-8').strip()
        print(f"[Download Request Thread {addr}] Received command: {command}")
        
        # 2. Parse the command
        if not (command.startswith("START DOWNLOAD") and command.endswith("END")):
            raise ValueError("Invalid DOWNLOAD command")
            
        parts = command.split()
        if len(parts) != 6:
            raise ValueError("Invalid DOWNLOAD command format (length)")
            
        file_name = parts[2]
        start_byte = int(parts[3])
        end_byte = int(parts[4])
        bytes_to_read = (end_byte - start_byte) + 1
        
        # 3. Find the requested file in the repository
        file_path = os.path.join(repo_path, file_name)
        
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"File not found in repository: {file_name}")
            
        # 4. Read the requested byte range from the file
        print(f"[Download Request Thread {addr}] Reading bytes [{start_byte}-{end_byte}] of '{file_name}'...")
        
        with open(file_path, 'rb') as f:
            f.seek(start_byte) 
            file_data = f.read(bytes_to_read) 
            
        # 5. Send the binary data back to the requesting peer
        connection_socket.sendall(file_data)
        print(f"[Download Request Thread {addr}] Sent {len(file_data)} bytes.")

    except (ValueError, FileNotFoundError) as e:
        print(f"Error [Download Request Thread {addr}]: {e}")
    except Exception as e:
        print(f"Error [Download Request Thread {addr}]: Unexpected: {e}")
    finally:
        connection_socket.close()
        print(f"[Download Request Thread {addr}] Connection closed.")


if __name__ == "__main__":
    main()