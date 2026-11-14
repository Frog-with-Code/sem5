import sys
from socket import AF_INET, SOCK_STREAM, socket

from .config import BUFFER_SIZE, SERVER_HOST, SERVER_PORT


def _create_http_request(request_path: str, host: str, port: int) -> str:
    return (
        f"GET {request_path} HTTP/1.1\r\n"
        f"Host: {host}:{port}\r\n"
        "Connection: close\r\n\r\n"
    )


def _decode_response(client_socket: socket) -> str:
    response_data = bytearray()
    while True:
        chunk = client_socket.recv(BUFFER_SIZE)
        if not chunk:
            break
        response_data.extend(chunk)

    return response_data.decode("utf-8", errors="replace")


def send_http_request(host: str, port: int, filename: str) -> None:
    with socket(AF_INET, SOCK_STREAM) as client_socket:

        try:
            client_socket.connect((host, port))
            print(f"Подключение к {host}:{port} успешно установлено.")

            request_path = f"/{filename.lstrip('/')}"
            http_request = _create_http_request(request_path, host, port)

            client_socket.sendall(http_request.encode("utf-8"))
            print(f"Отправлен запрос:\n{http_request.strip()}")
            print("-" * 50)

            response_text = _decode_response(client_socket)
            print("Получен ответ от сервера:\n")
            print(response_text)
            print("=" * 50)

        except ConnectionRefusedError:
            print(f"Ошибка: Не удалось подключиться к серверу {host}:{port}.")
            print("Убедитесь, что сервер запущен и ожидает подключения.")
        except Exception as e:
            print(f"Произошла непредвиденная ошибка: {e}")
        finally:
            client_socket.close()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        target_file = sys.argv[1]
    else:
        target_file = input(
            "Введите имя запрашиваемого файла (например, index.html): "
        ).strip()
        if not target_file:
            target_file = "index.html"

    send_http_request(SERVER_HOST, SERVER_PORT, target_file)
