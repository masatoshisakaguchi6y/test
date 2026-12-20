"""Relay Zero - a small raycasting FPS with procedural graphics."""
import math
import pygame as pg

W, H = 480, 270
FOCAL = 310
GRID = (
    "###############",
    "#.......#.....#",
    "#.###.#.#.###.#",
    "#...#.#...#...#",
    "###.#.#####.#.#",
    "#...#.......#.#",
    "#.#####.###.#.#",
    "#.....#...#...#",
    "#.###.###.###.#",
    "#.#...#...#...#",
    "#.#.###.#.#.###",
    "#.......#.....#",
    "###############",
)
V = pg.Vector2
WHITE, CYAN, RED = "#e7f8ff", "#50fadd", "#ff5265"


def cast(p, ray):
    """DDA grid traversal. Return ray parameter, wall orientation and texture u."""
    x, y = int(p.x), int(p.y)
    sx, sy = (1 if v >= 0 else -1 for v in ray)
    dx, dy = (1 / abs(v) if v else math.inf for v in ray)
    tx = (x + 1 - p.x if sx > 0 else p.x - x) * dx if ray.x else math.inf
    ty = (y + 1 - p.y if sy > 0 else p.y - y) * dy if ray.y else math.inf
    while True:
        side = ty < tx
        if side:
            y += sy
            t = ty
            ty += dy
        else:
            x += sx
            t = tx
            tx += dx
        if GRID[y][x] == "#":
            u = p.x + t * ray.x if side else p.y + t * ray.y
            return t, side, u % 1


def move(p, delta):
    # Resolve axes separately to slide along walls.
    for axis in (0, 1):
        q = p.copy()
        q[axis] += delta[axis]
        if all(GRID[int(q.y + b)][int(q.x + a)] == "."
               for a in (-.18, .18) for b in (-.18, .18)):
            p[axis] = q[axis]


def make_drone():
    s = pg.Surface((32, 32), pg.SRCALPHA)
    for x in (0, 24):
        pg.draw.rect(s, "#381936", (x, 10, 8, 12), border_radius=3)
        pg.draw.rect(s, RED, (x + 1, 11, 6, 6))
        pg.draw.rect(s, "#ffc075", (x + 2, 22, 4, 3))
    pg.draw.polygon(s, "#641e3b", [(4, 10), (11, 4), (21, 4), (28, 10),
                                    (26, 21), (16, 29), (6, 21)])
    pg.draw.polygon(s, RED, [(4, 10), (11, 4), (21, 4), (28, 10), (16, 23)])
    pg.draw.line(s, "#ffc6aa", (11, 5), (21, 5))
    for radius, color in [(8, "#210f24"), (5, "#ff762e"), (3, "#fff6be")]:
        pg.draw.circle(s, color, (16, 15), radius)
    return s


class Game:
    def __init__(self):
        self.pos = V(1.5, 1.5)
        self.enemies = [V(x + .5, y + .5) for x, y in
                        [(6, 1), (11, 1), (7, 5), (3, 7), (5, 11), (13, 9)]]
        self.hp, self.score = 100, 0
        self.angle = self.pitch = self.flash = self.hurt = 0
        self.drone = make_drone()

    def update(self, dt, keys, mouse):
        self.angle += mouse[0] * .003
        self.pitch = max(-85, min(85, self.pitch - mouse[1] * .6))
        self.front = V(math.cos(self.angle), math.sin(self.angle))
        self.right = V(-self.front.y, self.front.x)
        direction = (self.front * (keys[pg.K_w] - keys[pg.K_s])
                     + self.right * (keys[pg.K_d] - keys[pg.K_a]))
        if direction:
            move(self.pos, direction.normalize() * 2.6 * dt)
        self.flash -= dt
        self.hurt -= dt
        for e in self.enemies:
            diff = self.pos - e
            distance = diff.length()
            if distance < .64:
                if self.hurt <= 0:
                    self.hp -= 10
                    self.hurt = .75
            elif distance < 8 and cast(e, diff)[0] > 1:
                move(e, diff * (.83 * dt / distance))

    def scene(self, screen, shoot):
        mid = H // 2 + int(self.pitch)
        for y in range(H):
            k = abs(mid - y) // 5
            color = (10+k, 18+k, 32+k) if y < mid else (14+k, 24+k, 36+k)
            pg.draw.line(screen, color, (0, y), (W, y))
        depth = []
        for x in range(W):
            # Unnormalized rays give perpendicular depth without fisheye.
            ray = self.front + self.right * ((x - W // 2) / FOCAL)
            z, side, u = cast(self.pos, ray)
            depth.append(z)
            h = int(FOCAL / z)
            top = mid - h // 2
            light = (.75 if side else 1) / (1 + z * .18)
            if u < .025 or u > .975:
                light *= .48
            def strip(a, b, rgb):
                color = tuple(int(c * light) for c in rgb)
                pg.draw.line(screen, color, (x, top + int(h*a)), (x, top + int(h*b)))
            strip(0, 1, (93, 137, 161))
            strip(0, .08, (31, 54, 78))
            strip(.82, 1, (42, 74, 96))
            strip(.82, .84, (51, 224, 202))
            if .2 < u < .8:
                strip(.12, .15, (161, 255, 249))

        target = None
        for e in sorted(self.enemies, key=lambda p: (p-self.pos).dot(self.front), reverse=True):
            diff = e - self.pos
            z = diff.dot(self.front)
            if z <= .1:
                continue
            size = int(.58 * FOCAL / z)
            left = W//2 + int(FOCAL * diff.dot(self.right) / z) - size//2
            top = mid - size//2
            if left >= W or left + size <= 0:
                continue
            sprite = pg.transform.scale(self.drone, (size, size))
            for x in range(max(0, left), min(W, left + size)):
                if z >= depth[x]:
                    continue
                screen.blit(sprite, (x, top), (x-left, 0, 1, size))
                if x == W//2 and 0 <= H//2-top < size:
                    if sprite.get_at((x-left, H//2-top)).a:
                        target = e
        if shoot and self.flash <= 0:
            self.flash = .18
            if target is not None:
                self.enemies.remove(target)
                self.score += 100

    def hud(self, s, font):
        if self.hurt > .55:
            pg.draw.rect(s, RED, s.get_rect(), 5)
        for i, row in enumerate(GRID):
            for j, tile in enumerate(row):
                pg.draw.rect(s, "#547286" if tile == "#" else "#0b1422",
                             (9+j*5, 9+i*5, 5, 5))
        for e in self.enemies:
            pg.draw.circle(s, RED, V(9, 9) + e*5, 2)
        p = V(9, 9) + self.pos*5
        pg.draw.line(s, WHITE, p, p+self.front*6, 2)
        pg.draw.circle(s, CYAN, p, 2)
        s.blit(font.render(f"SCORE  {self.score:04d}", True, WHITE), (380, 10))
        s.blit(font.render(f"HP  {self.hp}", True, WHITE), (10, 233))
        for i in range(10):
            pg.draw.rect(s, CYAN if i*10 < self.hp else "#152235", (10+i*10, 251, 8, 9))
        if self.flash > .1:
            pg.draw.polygon(s, "#ffcd66", [(228, 212), (215, 177), (235, 188),
                                            (240, 158), (246, 188), (264, 177), (252, 212)])
        y = 202 + (6 if self.flash > .1 else 0)
        pg.draw.polygon(s, "#0a1221", [(196, H), (222, y), (258, y), (284, H)])
        pg.draw.polygon(s, "#627e90", [(211, 251), (225, y), (255, y), (269, 251)])
        pg.draw.rect(s, "#23354b", (226, y+4, 28, 72))
        pg.draw.rect(s, CYAN, (232, y+14, 16, 3))
        for d in (V(1, 0), V(-1, 0), V(0, 1), V(0, -1)):
            center = V(W//2, H//2)
            pg.draw.line(s, WHITE, center+d*3, center+d*7, 2)


def capture_mouse(active):
    pg.event.set_grab(active)
    pg.mouse.set_visible(not active)
    pg.mouse.get_rel()


def main():
    pg.init()
    window = pg.display.set_mode((960, 540))
    pg.display.set_caption("RELAY ZERO  |  WASD + Mouse  |  ESC Pause")
    screen = pg.Surface((W, H))
    font = pg.font.Font(None, 20)
    clock = pg.time.Clock()
    game = Game()
    paused = False
    capture_mouse(True)
    while True:
        dt = min(clock.tick(60) / 1000, .05)
        shoot = False
        for event in pg.event.get():
            if event.type == pg.QUIT or (paused and event.type == pg.KEYDOWN and event.key == pg.K_q):
                pg.quit()
                return
            if event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE:
                paused = not paused
                capture_mouse(not paused)
                shoot = False
            if paused:
                continue
            if event.type == pg.KEYDOWN and event.key == pg.K_r:
                game = Game()
            if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                shoot = True
        mouse = pg.mouse.get_rel()
        if not paused and game.hp and game.enemies:
            game.update(dt, pg.key.get_pressed(), mouse)
            game.scene(screen, shoot and game.hp > 0)
            game.hud(screen, font)
        if paused or not game.hp or not game.enemies:
            if paused:
                msg = "PAUSED     [ESC] RESUME     [Q] QUIT"
            else:
                msg = ("AREA CLEAR" if game.hp else "GAME OVER") + "     [R] RESTART     [ESC] MENU"
            pg.draw.rect(screen, "#0a1422", (0, 112, W, 46))
            label = font.render(msg, True, WHITE)
            screen.blit(label, label.get_rect(center=(W//2, H//2)))
        pg.transform.scale(screen, window.get_size(), window)
        pg.display.flip()


if __name__ == "__main__":
    main()

