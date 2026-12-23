"""Entry point for launching the Modern Neon Snake Game."""

from game import SnakeGame


def main() -> None:
    game = SnakeGame()
    game.run()


if __name__ == "__main__":
    main()
