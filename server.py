"""Run with: python server.py. No external image or sound assets required."""
import argparse
import math
import pygame

from game import Game, WIDTH, HEIGHT, BASKET_WIDTH, BASKET_HEIGHT, BALL_RADIUS
from network import ControllerServer

INK = (237, 247, 242)
MINT = (177, 255, 126)


def text(surface, font, value, position, color=INK, center=False):
    rendered = font.render(value, True, color)
    rect = rendered.get_rect(center=position) if center else rendered.get_rect(topleft=position)
    surface.blit(rendered, rect)


def soccer_ball(surface, ball):
    x, y = round(ball.x), round(ball.y)
    pygame.draw.circle(surface, (7, 28, 25), (x + 3, y + 5), BALL_RADIUS + 1)
    pygame.draw.circle(surface, (245, 248, 240), (x, y), BALL_RADIUS)
    points = []
    for i in range(5):
        angle = math.radians(ball.rotation + i * 72 - 90)
        points.append((x + math.cos(angle) * 7, y + math.sin(angle) * 7))
        outer = (x + math.cos(angle) * 17, y + math.sin(angle) * 17)
        pygame.draw.line(surface, (29, 47, 43), points[-1], outer, 2)
        pygame.draw.circle(surface, (29, 47, 43), outer, 4)
    pygame.draw.polygon(surface, (29, 47, 43), points)
    pygame.draw.circle(surface, (205, 222, 212), (x, y), BALL_RADIUS, 1)


def draw(screen, game, fonts, peer, local=False):
    small, medium, large = fonts
    screen.fill((13, 39, 34))
    for i in range(8):
        pygame.draw.rect(screen, (16, 46, 39) if i % 2 else (18, 50, 42),
                         (0, 96 + i * 74, WIDTH, 74))
    pygame.draw.rect(screen, (39, 76, 62), (28, 118, WIDTH - 56, HEIGHT - 140), 2)
    pygame.draw.line(screen, (39, 76, 62), (WIDTH // 2, 118), (WIDTH // 2, HEIGHT), 2)
    pygame.draw.circle(screen, (39, 76, 62), (WIDTH // 2, 390), 105, 2)
    pygame.draw.rect(screen, (9, 28, 26), (0, 0, WIDTH, 96))
    text(screen, medium, 'SOCCER CATCH', (28, 17), MINT)
    text(screen, small, 'ONE NET. EVERY BALL COUNTS.', (29, 55), (146, 180, 161))
    text(screen, small, f'LEVEL {game.level:02}', (576, 23))
    text(screen, small, 'SCORE', (768, 18), (146, 180, 161))
    text(screen, large, f'{game.score:02}', (842, 9), MINT)
    for ball in game.balls:
        soccer_ball(screen, ball)
    x, y = round(game.x), round(game.y)
    w, h = BASKET_WIDTH, BASKET_HEIGHT
    net = pygame.Surface((w + 8, h + 8), pygame.SRCALPHA)
    pygame.draw.polygon(net, (206, 246, 221, 35), [(0, 4), (w, 4), (w - 20, h), (20, h)])
    for row in range(12, h, 12):
        inset = int(20 * row / h)
        pygame.draw.line(net, (179, 218, 193, 160), (inset, row), (w - inset, row), 1)
    for col in range(0, w + 1, 14):
        bottom = 20 + col * (w - 40) / w
        pygame.draw.line(net, (179, 218, 193, 160), (col, 4), (bottom, h), 1)
    pygame.draw.lines(net, (216, 237, 223), False, [(0, 4), (20, h), (w - 20, h), (w, 4)], 3)
    screen.blit(net, (x, y))
    pygame.draw.line(screen, MINT, (x - 4, y), (x + w + 4, y), 6)
    pygame.draw.rect(screen, (9, 28, 26), (0, HEIGHT - 26, WIDTH, 26))
    status = 'LOCAL PLAY' if local else (f'CONTROLLER: {peer}' if peer else 'WAITING FOR CONTROLLER')
    text(screen, small, status, (16, HEIGHT - 23), (146, 180, 161))
    controls = 'WASD / ARROWS | R RESTART | ESC QUIT' if local else 'CLIENT CONTROLS GAME | ESC CLOSE SERVER'
    text(screen, small, controls, (510, HEIGHT - 23), (146, 180, 161))
    if game.over:
        veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        veil.fill((4, 17, 15, 205))
        screen.blit(veil, (0, 0))
        text(screen, small, 'FULL TIME', (WIDTH // 2, 243), MINT, True)
        text(screen, large, 'ONE BALL GOT AWAY', (WIDTH // 2, 292), center=True)
        text(screen, medium, f'{game.score} BALLS CAUGHT', (WIDTH // 2, 350), MINT, True)
        restart_hint = 'Press R to play again' if local else 'Press R on the client to play again'
        text(screen, small, restart_hint, (WIDTH // 2, 408), center=True)


def main():
    parser = argparse.ArgumentParser(description='Soccer Catch game and controller server')
    parser.add_argument('--host', default='0.0.0.0')
    parser.add_argument('--port', type=int, default=5000)
    parser.add_argument('--local', action='store_true', help='Play without opening a network socket')
    args = parser.parse_args()
    server = None
    if not args.local:
        try:
            server = ControllerServer(args.host, args.port)
        except OSError as error:
            parser.exit(1, f'Cannot start controller server: {error}\nTry --local or another --port.\n')
        print(f'Controller server listening on {args.host}:{server.port}', flush=True)
    try:
        pygame.init()
        screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption('Soccer Catch | Game Server')
        fonts = [pygame.font.SysFont('consolas', size, bold=size > 18) for size in (16, 28, 44)]
        clock = pygame.time.Clock()
        game = Game()
        running = True
        while running:
            dt = clock.tick(60) / 1000
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif args.local and event.key == pygame.K_r:
                        game.reset()
            keys = set()
            if args.local:
                pressed = pygame.key.get_pressed()
                for direction, codes in {'left': (pygame.K_a, pygame.K_LEFT),
                                         'right': (pygame.K_d, pygame.K_RIGHT),
                                         'up': (pygame.K_w, pygame.K_UP),
                                         'down': (pygame.K_s, pygame.K_DOWN)}.items():
                    if any(pressed[code] for code in codes):
                        keys.add(direction)
            peer = None
            if server:
                remote, restart, peer, quit_requested = server.snapshot()
                keys.update(remote)
                if restart:
                    game.reset()
                if quit_requested:
                    running = False
            game.update(dt, keys)
            draw(screen, game, fonts, peer, local=args.local)
            pygame.display.flip()
    finally:
        if server:
            server.close()
        pygame.quit()


if __name__ == '__main__':
    main()
