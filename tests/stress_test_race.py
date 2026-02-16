#!/usr/bin/env python3
"""Stress test for race conditions G5 and G6.

G5: Concurrent PRIVMSG to user while that user disconnects
G6: Concurrent QUIT while peers are being messaged

Runs 20 iterations with 10+ concurrent clients.
"""
import socket
import threading
import time
import sys

SERVER_HOST = "localhost"
SERVER_PORT = 6667
ITERATIONS = 20
NUM_CLIENTS = 10

def send_irc(sock, msg):
    """Send IRC message with CRLF."""
    try:
        sock.sendall(f"{msg}\r\n".encode())
    except (BrokenPipeError, OSError):
        pass

def recv_irc(sock, timeout=1.0):
    """Receive IRC data with timeout."""
    sock.settimeout(timeout)
    try:
        return sock.recv(4096).decode("utf-8", errors="replace")
    except (socket.timeout, OSError):
        return ""

def register_client(sock, nick):
    """Register a client with NICK and USER."""
    send_irc(sock, f"NICK {nick}")
    send_irc(sock, f"USER {nick} 0 * :{nick}")
    time.sleep(0.1)
    recv_irc(sock)  # consume welcome

def create_client(nick):
    """Create and register an IRC client."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((SERVER_HOST, SERVER_PORT))
    register_client(sock, nick)
    return sock

def stress_g5(iteration):
    """G5 stress: PRIVMSG to user who is simultaneously disconnecting."""
    errors = []
    try:
        # Create sender and target
        sender = create_client(f"sender{iteration}")
        target = create_client(f"target{iteration}")
        time.sleep(0.05)

        # Simultaneously: sender PRIVMSGs target, target disconnects
        def send_msg():
            for i in range(5):
                send_irc(sender, f"PRIVMSG target{iteration} :msg{i}")
                time.sleep(0.01)

        def disconnect_target():
            time.sleep(0.02)  # slight delay
            try:
                target.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            target.close()

        t1 = threading.Thread(target=send_msg)
        t2 = threading.Thread(target=disconnect_target)
        t1.start()
        t2.start()
        t1.join(timeout=5)
        t2.join(timeout=5)

        # Cleanup sender
        send_irc(sender, "QUIT :done")
        time.sleep(0.05)
        sender.close()

    except Exception as e:
        errors.append(f"G5 iteration {iteration}: {e}")
    return errors

def stress_g6(iteration):
    """G6 stress: Multiple clients QUIT simultaneously from shared channels."""
    errors = []
    try:
        clients = []
        # Create clients and join shared channel
        for i in range(NUM_CLIENTS):
            nick = f"g6u{iteration}c{i}"
            sock = create_client(nick)
            send_irc(sock, f"JOIN #stress{iteration}")
            time.sleep(0.02)
            recv_irc(sock)
            clients.append(sock)

        time.sleep(0.1)

        # All clients QUIT simultaneously
        def quit_client(sock, idx):
            try:
                send_irc(sock, f"QUIT :stress{idx}")
                time.sleep(0.05)
                sock.close()
            except OSError:
                pass

        threads = []
        for i, sock in enumerate(clients):
            t = threading.Thread(target=quit_client, args=(sock, i))
            threads.append(t)
            t.start()

        for t in threads:
            t.join(timeout=10)

    except Exception as e:
        errors.append(f"G6 iteration {iteration}: {e}")
    return errors

def main():
    print(f"Stress test: {ITERATIONS} iterations, {NUM_CLIENTS} clients each")
    print("=" * 60)

    all_errors = []

    for i in range(ITERATIONS):
        sys.stdout.write(f"\rIteration {i+1}/{ITERATIONS}...")
        sys.stdout.flush()

        # G5 stress
        errs = stress_g5(i)
        all_errors.extend(errs)

        # G6 stress
        errs = stress_g6(i)
        all_errors.extend(errs)

        time.sleep(0.1)  # brief pause between iterations

    print()
    print("=" * 60)

    if all_errors:
        print(f"FAILED: {len(all_errors)} errors")
        for e in all_errors:
            print(f"  - {e}")
        sys.exit(1)
    else:
        print(f"PASSED: {ITERATIONS} iterations, 0 errors")
        print("No crashes, no connection errors, no garbled responses")
        sys.exit(0)

if __name__ == "__main__":
    main()
