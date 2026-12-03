from cryptography.fernet import Fernet


def main() -> None:
    key = Fernet.generate_key().decode()
    print(key)
    print()
    print("Add to .env:")
    print(f"APP_CONFIG__CRYPTO__KEY={key}")


if __name__ == "__main__":
    main()
