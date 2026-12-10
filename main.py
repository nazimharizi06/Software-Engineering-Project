import asyncio
import pygame
import traceback

async def main():
    pygame.init()
    pygame.display.set_mode((1280, 720))
    font = pygame.font.Font(None, 26)

    def display(lines):
        screen = pygame.display.get_surface()
        screen.fill((20, 40, 80))

        for i, line in enumerate(lines[-25:]):
            text = font.render(
                line[:110], True, (255, 255, 255)
            )
            screen.blit(text, (20, 20 + i * 26))

        pygame.display.flip()

    try:
        display(["STEP 1: Importing Game"])
        await asyncio.sleep(1)

        from game import Game

        display([
            "STEP 1: SUCCESS",
            "STEP 2: Creating Game object"
        ])
        await asyncio.sleep(1)

        game = Game()

        display([
            "STEP 1: SUCCESS",
            "STEP 2: SUCCESS",
            "STEP 3: Starting game loop"
        ])
        await asyncio.sleep(2)

        await game.run()

    except Exception:
        errors = traceback.format_exc().splitlines()
        print(traceback.format_exc())

        if not pygame.get_init():
            pygame.init()

        if pygame.display.get_surface() is None:
            pygame.display.set_mode((1280, 720))

        font = pygame.font.Font(None, 26)

        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return

            display(["GAME ERROR"] + errors)
            await asyncio.sleep(0.1)

if __name__ == "__main__":
    asyncio.run(main())