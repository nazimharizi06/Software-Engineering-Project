import math
import random
import pygame

from UI.theme import GOLD, IVORY, MUTED


class Cinematic:
    def __init__(self, display):
        self.display = display
        self.width, self.height = display.get_size()

        self.title_font = pygame.font.SysFont(
            "georgia,dejavuserif,serif", 100, bold=True
        )

        self.button_font = pygame.font.SysFont(
            "georgia,dejavuserif,serif", 28, bold=True
        )

        self.small_font = pygame.font.Font(None, 23)

        self.particles = []
        rng = random.Random(42)

        for _ in range(45):
            self.particles.append([
                rng.uniform(0, self.width),
                rng.uniform(0, self.height),
                rng.uniform(5, 20),
                rng.uniform(0, 6.28),
                rng.randint(1, 2)
            ])

        self.title_cache = {}
        self.shadow_cache = {}
        self.label_cache = {}
        self.last_time = pygame.time.get_ticks()

        self.shade = pygame.Surface(
            display.get_size(), pygame.SRCALPHA
        )

        for x in range(self.width):
            alpha = int(225 * max(0, 1 - x / 850))
            pygame.draw.line(
                self.shade, (7, 12, 19, alpha),
                (x, 0), (x, self.height)
            )

        self.background = self.make_background()

    def make_background(self):
        surface = pygame.Surface(
            (self.width, self.height)
        )

        for y in range(self.height):
            t = y / self.height
            color = (
                int(12 + 9 * t),
                int(21 + 12 * t),
                int(34 + 12 * t)
            )
            pygame.draw.line(
                surface, color,
                (0, y), (self.width, y)
            )

        glow = pygame.Surface(
            (self.width, self.height),
            pygame.SRCALPHA
        )

        for radius in range(400, 0, -10):
            pygame.draw.circle(
                glow, (65, 94, 130, 3),
                (1030, 240), radius
            )

        surface.blit(glow, (0, 0))
        return surface

    def metallic_text(self, text, position):
        if text not in self.title_cache:
            mask = self.title_font.render(
                text, True, (255, 255, 255)
            )

            width, height = mask.get_size()

            gradient = pygame.Surface(
                (width, height), pygame.SRCALPHA
            )

            stops = [
                (0.0, (255, 244, 210)),
                (0.35, (211, 183, 128)),
                (0.5, (143, 103, 49)),
                (0.75, (242, 198, 111)),
                (1.0, (160, 112, 48))
            ]

            for y in range(height):
                t = y / max(1, height - 1)

                for i in range(len(stops) - 1):
                    a, c1 = stops[i]
                    b, c2 = stops[i + 1]

                    if a <= t <= b:
                        p = (t - a) / (b - a)

                        color = tuple(
                            int(v1 + (v2 - v1) * p)
                            for v1, v2 in zip(c1, c2)
                        )

                        pygame.draw.line(
                            gradient, (*color, 255),
                            (0, y), (width, y)
                        )
                        break

            gradient.blit(
                mask, (0, 0),
                special_flags=pygame.BLEND_RGBA_MULT
            )

            self.title_cache[text] = gradient

        if text not in self.shadow_cache:
            self.shadow_cache[text] = self.title_font.render(
                text, True, (5, 7, 10)
            ).convert_alpha()

        shadow = self.shadow_cache[text]

        x, y = position

        self.display.blit(shadow, (x + 3, y + 5))
        self.display.blit(
            self.title_cache[text], position
        )

    def ornament(self, x, y, width):
        center = x + width // 2

        pygame.draw.line(
            self.display, GOLD,
            (x, y), (center - 15, y)
        )

        pygame.draw.line(
            self.display, GOLD,
            (center + 15, y), (x + width, y)
        )

        pygame.draw.polygon(
            self.display, GOLD,
            [
                (center, y - 8),
                (center + 8, y),
                (center, y + 8),
                (center - 8, y)
            ], 2
        )

    def icon(self, name, x, y, color):
        if name == "play":
            pygame.draw.circle(
                self.display, color, (x, y - 8), 7
            )
            pygame.draw.circle(
                self.display, color, (x - 13, y - 4), 5
            )
            pygame.draw.circle(
                self.display, color, (x + 13, y - 4), 5
            )
            pygame.draw.ellipse(
                self.display, color,
                (x - 10, y, 20, 17)
            )
            pygame.draw.ellipse(
                self.display, color,
                (x - 21, y + 2, 13, 12)
            )
            pygame.draw.ellipse(
                self.display, color,
                (x + 8, y + 2, 13, 12)
            )

        elif name == "rules":
            pygame.draw.rect(
                self.display, color,
                (x - 17, y - 12, 16, 25), 2
            )
            pygame.draw.rect(
                self.display, color,
                (x + 1, y - 12, 16, 25), 2
            )
            for offset in (-5, 1, 7):
                pygame.draw.line(
                    self.display, color,
                    (x - 13, y + offset),
                    (x - 5, y + offset)
                )
                pygame.draw.line(
                    self.display, color,
                    (x + 5, y + offset),
                    (x + 13, y + offset)
                )

        elif name == "quit":
            pygame.draw.arc(
                self.display, color,
                (x - 14, y - 14, 28, 28),
                2.1, 7.3, 3
            )
            pygame.draw.line(
                self.display, color,
                (x, y - 17), (x, y - 2), 3
            )

    def button(self, rect, label, name, progress):
        p = max(0, min(1, progress))

        points = [
            (rect.x + 22, rect.y),
            (rect.right, rect.y),
            (rect.right - 22, rect.bottom),
            (rect.x, rect.bottom)
        ]

        if p > 0.01:
            glow = pygame.Surface(
                (rect.width + 24, rect.height + 24),
                pygame.SRCALPHA
            )

            for i in range(10, 0, -2):
                pygame.draw.rect(
                    glow,
                    (255, 184, 65, int(12 * p)),
                    (12 - i, 12 - i,
                     rect.width + i * 2,
                     rect.height + i * 2),
                    border_radius=5
                )

            self.display.blit(
                glow, (rect.x - 12, rect.y - 12)
            )

        fill = (
            int(22 + 65 * p),
            int(29 + 33 * p),
            int(38 + 5 * p)
        )

        border = tuple(
            int(a + (b - a) * p)
            for a, b in zip((90, 94, 98), GOLD)
        )

        pygame.draw.polygon(
            self.display, fill, points
        )

        pygame.draw.polygon(
            self.display, border, points, 2
        )

        pygame.draw.line(
            self.display, border,
            (rect.x + 25, rect.y + 5),
            (rect.right - 10, rect.y + 5)
        )

        self.icon(
            name, rect.x + 52, rect.centery, GOLD
        )

        if label not in self.label_cache:
            self.label_cache[label] = self.button_font.render(
                label, True, IVORY
            ).convert_alpha()

        image = self.label_cache[label]

        self.display.blit(
            image,
            (rect.x + 95 + int(6 * p),
             rect.centery - image.get_height() // 2)
        )

        x = rect.right - 38
        y = rect.centery

        pygame.draw.lines(
            self.display, border, False,
            [(x - 5, y - 8),
             (x + 3, y),
             (x - 5, y + 8)], 2
        )

    def draw_particles(self):
        now = pygame.time.get_ticks()
        dt = min((now - self.last_time) / 1000, 0.05)
        self.last_time = now

        for particle in self.particles:
            x, y, speed, phase, size = particle

            x += math.sin(now / 1800 + phase) * dt * 9
            y -= speed * dt

            if y < -5:
                y = self.height + 5

            x %= self.width

            brightness = (
                math.sin(now / 800 + phase) + 1
            ) / 2

            color = (
                int(90 + 130 * brightness),
                int(55 + 90 * brightness),
                int(25 + 35 * brightness)
            )

            pygame.draw.circle(
                self.display, color,
                (int(x), int(y)), size
            )

            particle[0] = x
            particle[1] = y
