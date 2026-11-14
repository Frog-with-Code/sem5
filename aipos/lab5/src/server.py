from socket import SOL_SOCKET, socket, AF_INET, SOCK_STREAM, SO_REUSEADDR

from . import config


def _parse_http(message: str) -> str:
    request_line = message.splitlines()[0]
    parts = request_line.split()

    raw_path = parts[1].lstrip("/")
    return raw_path if raw_path else "index.html"


def _create_http_answer_success(content: bytes) -> bytes:
    header = (
        "HTTP/1.1 200 OK\r\n"
        f"Content-Length: {len(content)}\r\n"
        "Content-Type: text/html; charset=utf-8\r\n"
        "Connection: close\r\n\r\n"
    )

    return header.encode("utf-8") + content


def _create_http_answer_failure() -> bytes:
    body = (
        "<html>"
        "<head><title>404 Not Found</title></head>"
        "<body><h1>404 Not Found</h1><p>The requested file was not found on this server.</p></body>"
        "</html>"
    )

    header = (
        "HTTP/1.1 404 Not Found\r\n"
        f"Content-Length: {len(body)}\r\n"
        "Content-Type: text/html; charset=utf-8\r\n"
        "Connection: close\r\n\r\n"
    )

    return header.encode("utf-8") + body.encode("utf-8")


def _config_socket(server_socket: socket):
    server_socket.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
    server_socket.settimeout(config.TIMEOUT)
    server_socket.bind((config.LISTEN_IP, config.SERVER_PORT))
    server_socket.listen(128)


def run() -> None:
    with socket(AF_INET, SOCK_STREAM) as server_socket:
        _config_socket(server_socket)

        print(
            f"Сервер запущен на порту {config.SERVER_PORT}. Ожидание 3 HTTP-запросов...\n"
        )

        for i in range(1, 4):
            print(f"[{i}/3] Ожидание подключения...")
            try:
                connection_socket, addr = server_socket.accept()
            except TimeoutError:
                print("За 5 минут подключений не обнаружено, идем дальше...")
            print(f"Подключен клиент: {addr}")

            filename = ""
            try:
                message = connection_socket.recv(config.BUFFER_SIZE).decode(
                    "utf-8", errors="ignore"
                )

                if not message:
                    connection_socket.close()
                    continue

                filename = _parse_http(message)
                print(f"Запрошен файл: '{filename}'")

                full_name = f"{config.FILE_DIR}/{filename}"
                with open(full_name, "rb") as f:
                    content = f.read()

                connection_socket.sendall(_create_http_answer_success(content))
                print(f"Файл '{filename}' успешно отправлен (200 OK)\n")

            except (FileNotFoundError, IOError):
                connection_socket.sendall(_create_http_answer_failure())
                print(f"Файл '{filename}' не найден (404 Not Found)\n")

            finally:
                connection_socket.close()

        server_socket.close()
        print("Обработано 3 запроса. Работа сервера завершена.")


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        print("\n\nСервер остановлен вручную через Ctrl+C.")
