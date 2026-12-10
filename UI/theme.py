import pygame

MIDNIGHT = (16, 24, 34)
SLATE = (51, 60, 64)
GOLD = (229, 186, 105)
IVORY = (244, 242, 235)
MUTED = (153, 164, 170)
PANEL = (25, 35, 46)
BORDER = (65, 77, 83)


class Theme:
    def __init__(self, display):
        self.display = display
        self.width, self.height = display.get_size()

        self.title = pygame.font.Font(None, 112)
        self.heading = pygame.font.Font(None, 64)
        self.body = pygame.font.Font(None, 32)
        self.small = pygame.font.Font(None, 24)
        self.label = pygame.font.Font(None, 20)

        self.background = pygame.Surface(display.get_size())
        self.build_background()
        self._text_cache = {}

    def render_text(self, text, font, color):
        key = (font, str(text), tuple(color))

        if key not in self._text_cache:
            if len(self._text_cache) >= 256:
                self._text_cache.clear()

            self._text_cache[key] = font.render(
                str(text), True, color
            ).convert_alpha()

        return self._text_cache[key]

    def build_background(self):
        for y in range(self.height):
            t = y / self.height
            color = (
                int(25 - 9 * t),
                int(37 - 13 * t),
                int(48 - 14 * t)
            )
            pygame.draw.line(
                self.background, color,
                (0, y), (self.width, y)
            )

        for x in range(0, self.width, 80):
            pygame.draw.line(
                self.background, (29, 40, 49),
                (x, 0), (x, self.height)
            )

        for y in range(0, self.height, 80):
            pygame.draw.line(
                self.background, (29, 40, 49),
                (0, y), (self.width, y)
            )

    def text(self, text, position, font=None, color=IVORY):
        font = font or self.body
        image = self.render_text(text, font, color)
        self.display.blit(image, position)

    def centered(self, text, center, font=None, color=IVORY):
        font = font or self.body
        image = self.render_text(text, font, color)
        self.display.blit(image, image.get_rect(center=center))

    def draw_background(self):
        self.display.blit(self.background, (0, 0))

    def panel(self, rect):
        pygame.draw.rect(self.display, PANEL, rect, border_radius=4)
        pygame.draw.rect(self.display, BORDER, rect, 1, border_radius=4)

    def button(self, rect, text, primary=False, enabled=True):
        hovered = enabled and rect.collidepoint(pygame.mouse.get_pos())

        if not enabled:
            fill, color = SLATE, MUTED
        elif primary:
            fill = (245, 207, 137) if hovered else GOLD
            color = MIDNIGHT
        else:
            fill = SLATE if hovered else PANEL
            color = GOLD if hovered else IVORY

        pygame.draw.rect(self.display, fill, rect, border_radius=4)

        if not primary:
            pygame.draw.rect(
                self.display,
                GOLD if hovered else BORDER,
                rect, 1, border_radius=4
            )

        self.centered(text, rect.center, self.body, color)

    def nav_button(self, rect, text, progress=0):
        progress = max(0, min(1, progress))

        if progress > 0.01:
            highlight = pygame.Surface(rect.size, pygame.SRCALPHA)
            highlight.fill((229, 186, 105, int(24 * progress)))
            self.display.blit(highlight, rect.topleft)

            pygame.draw.rect(
                self.display, GOLD,
                (rect.x, rect.y + 8, 3, rect.height - 16)
            )

        color = tuple(
            int(a + (b - a) * progress)
            for a, b in zip(IVORY, GOLD)
        )

        self.text(
            text,
            (rect.x + 18 + int(10 * progress), rect.y + 14),
            self.body,
            color
        )

    def footer(self, left="CAMPUS CAPERS", right="CAMPUS ADVENTURE"):
        y = self.height - 48
        pygame.draw.line(
            self.display, BORDER,
            (64, y), (self.width - 64, y)
        )
        self.text(left, (64, y + 15), self.label, MUTED)

        image = self.label.render(right, True, MUTED)
        self.display.blit(
            image,
            (self.width - 64 - image.get_width(), y + 15)
        )


    def draw_background(self):
        if not hasattr(self, "_cinematic_background"):
            from pathlib import Path

            path = (
                Path(__file__).resolve().parent.parent
                / "assets"
                / "cinematic_campus.png"
            )

            background = self.background.copy()

            if path.exists():
                image = pygame.image.load(str(path)).convert()

                background = pygame.transform.smoothscale(
                    image, (self.width, self.height)
                )

            shade = pygame.Surface(
                (self.width, self.height),
                pygame.SRCALPHA
            )

            shade.fill((7, 12, 19, 165))
            background.blit(shade, (0, 0))

            self._cinematic_background = background

        self.display.blit(
            self._cinematic_background, (0, 0)
        )

    def panel(self, rect):
        surface = pygame.Surface(
            rect.size, pygame.SRCALPHA
        )

        surface.fill((12, 19, 28, 235))

        self.display.blit(surface, rect.topleft)

        pygame.draw.rect(
            self.display, (117, 99, 65), rect, 1
        )

        length = 22

        for x, y, dx, dy in [
            (rect.left, rect.top, 1, 1),
            (rect.right - 1, rect.top, -1, 1),
            (rect.left, rect.bottom - 1, 1, -1),
            (rect.right - 1, rect.bottom - 1, -1, -1)
        ]:
            pygame.draw.line(
                self.display, GOLD,
                (x, y), (x + dx * length, y), 2
            )

            pygame.draw.line(
                self.display, GOLD,
                (x, y), (x, y + dy * length), 2
            )

    def button(self, rect, text, primary=False, enabled=True):
        hovered = enabled and rect.collidepoint(
            pygame.mouse.get_pos()
        )

        points = [
            (rect.left + 15, rect.top),
            (rect.right, rect.top),
            (rect.right - 15, rect.bottom),
            (rect.left, rect.bottom)
        ]

        if not enabled:
            fill = (25, 30, 37)
            border = (65, 70, 76)
            color = MUTED

        elif hovered:
            fill = (105, 76, 35)
            border = (255, 215, 130)
            color = IVORY

        elif primary:
            fill = (65, 49, 28)
            border = GOLD
            color = IVORY

        else:
            fill = (20, 27, 36)
            border = (117, 99, 65)
            color = IVORY

        if hovered:
            glow = pygame.Surface(
                (rect.width + 16, rect.height + 16),
                pygame.SRCALPHA
            )

            glow.fill((229, 186, 105, 18))

            self.display.blit(
                glow, (rect.x - 8, rect.y - 8)
            )

        pygame.draw.polygon(
            self.display, fill, points
        )

        pygame.draw.polygon(
            self.display, border, points, 2
        )

        if not hasattr(self, "_button_font"):
            self._button_font = pygame.font.SysFont(
                "georgia,dejavuserif,serif",
                26, bold=True
            )

        self.centered(
            text, rect.center,
            self._button_font, color
        )

    def footer(self, left="CAMPUS CAPERS", right="CAMPUS ADVENTURE"):
        y = self.height - 48
        center = self.width // 2

        pygame.draw.line(
            self.display, GOLD,
            (64, y), (center - 15, y)
        )

        pygame.draw.line(
            self.display, GOLD,
            (center + 15, y),
            (self.width - 64, y)
        )

        pygame.draw.polygon(
            self.display, GOLD,
            [
                (center, y - 7),
                (center + 7, y),
                (center, y + 7),
                (center - 7, y)
            ], 1
        )

        self.text(left, (64, y + 15), self.label, MUTED)

        image = self.label.render(
            right, True, IVORY
        )

        self.display.blit(
            image,
            (
                self.width - 64 - image.get_width(),
                y + 15
            )
        )
