import argparse
import json
from getpass import getpass

from requests import RequestException

from client.api.session import API


def main():
    parser = argparse.ArgumentParser(description="Клиент АРМ учёта задач")
    parser.add_argument("command", choices=["me", "tasks", "board", "history"])
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--task", type=int)
    args = parser.parse_args()
    if args.command == "history" and not args.task:
        parser.error("Укажите --task ID")
    paths = {
        "me": "auth/me",
        "tasks": "tasks",
        "board": "board",
        "history": f"tasks/{args.task}/history",
    }
    with API(args.url) as client:
        try:
            client.login(input("Логин: "), getpass("Пароль: "))
            response = client.get("/api/v2/" + paths[args.command])
            response.raise_for_status()
            print(json.dumps(response.json(), ensure_ascii=False, indent=2))
        except RequestException as error:
            parser.exit(1, f"Ошибка API: {error}\n")


if __name__ == "__main__":
    main()
