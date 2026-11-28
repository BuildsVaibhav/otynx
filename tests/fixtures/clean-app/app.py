import os

# The key is loaded from the environment, not written in the code.
API_KEY = os.environ["PAYMENTS_API_KEY"]
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///local.db")


def main():
    print("Hello from a clean app")


if __name__ == "__main__":
    main()
