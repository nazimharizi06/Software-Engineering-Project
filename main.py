import asyncio
import pygame
import traceback
import sys

WIDTH = 1280
HEIGHT = 720

MIDNIGHT = (16, 24, 34)
GOLD = (229, 186, 105)
IVORY = (244, 242, 235)
MUTED = (153, 164, 170)

def draw_loading(screen):
    screen.fill(MIDNIGHT)

    title_font = pygame.font.SysFont(
        "georgia,dejavuserif,serif", 80, bold=True
    )
    small_font = pygame.font.Font(None, 28)

    title = title_font.render(
        "CAMPUS CAPERS", True, GOLD
    )

    subtitle = small_font.render(
        "PREPARING YOUR CAMPUS ADVENTURE",
        True,
        MUTED
    )

    screen.blit(
        title,
        title.get_rect(center=(WIDTH // 2, 310))
    )

    pygame.draw.line(
        screen, GOLD, (440, 380), (840, 380), 1
    )

    pygame.draw.polygon(
        screen,
        GOLD,
        [(640, 374), (646, 380),
         (640, 386), (634, 380)]
    )

    screen.blit(
        subtitle,
        subtitle.get_rect(center=(WIDTH // 2, 420))
    )

    pygame.display.flip()

async def show_error():
    if not pygame.get_init():
        pygame.init()

    screen = pygame.display.get_surface()

    if screen is None:
        screen = pygame.display.set_mode((WIDTH, HEIGHT))

    heading_font = pygame.font.Font(None, 54)
    body_font = pygame.font.Font(None, 28)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return

        screen.fill(MIDNIGHT)

        heading = heading_font.render(
            "Unable to launch Campus Capers",
            True,
            GOLD
        )

        screen.blit(
            heading,
            heading.get_rect(center=(640, 290))
        )

        messages = [
            "An unexpected error occurred.",
            "Please restart the game and try again.",
            "Browser users: refresh the page.",
            "Technical details are available in the console."
        ]

        for i, message in enumerate(messages):
            text = body_font.render(message, True, IVORY)

            screen.blit(
                text,
                text.get_rect(center=(640, 355 + i * 35))
            )

        pygame.display.flip()
        await asyncio.sleep(0.1)

async def main():
    try:
        pygame.init()

        screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Campus Capers")

        draw_loading(screen)

        # Allow the browser to render the loading screen.
        await asyncio.sleep(0.1)

        from game import Game

        game = Game()

        await game.run()

    except Exception:
        traceback.print_exc()
        await show_error()

    finally:
        pygame.quit()

if __name__ == "__main__":
    asyncio.run(main())