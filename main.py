import asyncio

import pygame  # Keep visible to Pygbag's entrypoint dependency scanner.

from game import main


if __name__ == "__main__":
    asyncio.run(main())
