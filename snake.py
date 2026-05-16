#!/usr/bin/env python3
import curses
import random
import json
import os
import time

SCORES_FILE = os.path.join(os.path.dirname(__file__), "highscores.json")

# Colors
COLOR_SNAKE_HEAD = 1
COLOR_SNAKE_BODY = 2
COLOR_FOOD       = 3
COLOR_BORDER     = 4
COLOR_HUD        = 5
COLOR_DEATH      = 6

DIRS = {
    curses.KEY_UP:    (-1, 0),
    curses.KEY_DOWN:  ( 1, 0),
    curses.KEY_LEFT:  ( 0,-1),
    curses.KEY_RIGHT: ( 0, 1),
    ord('w'): (-1, 0),
    ord('s'): ( 1, 0),
    ord('a'): ( 0,-1),
    ord('d'): ( 0, 1),
}

OPPOSITES = {(-1,0):(1,0),(1,0):(-1,0),(0,-1):(0,1),(0,1):(0,-1)}


def load_high_score():
    if os.path.exists(SCORES_FILE):
        try:
            with open(SCORES_FILE) as f:
                return json.load(f).get("high_score", 0)
        except Exception:
            pass
    return 0


def save_high_score(score):
    current = load_high_score()
    if score > current:
        with open(SCORES_FILE, "w") as f:
            json.dump({"high_score": score}, f)
        return True
    return False


def speed_for_score(score):
    # starts at 150ms, minimum 60ms
    return max(60, 150 - (score // 3) * 5) / 1000.0


def place_food(snake_set, height, width):
    while True:
        r = random.randint(1, height - 2)
        c = random.randint(1, width - 2)
        if (r, c) not in snake_set:
            return (r, c)


def draw_border(win, height, width, color):
    win.attron(curses.color_pair(color))
    for c in range(width):
        try:
            win.addch(0, c, '-')
            win.addch(height - 1, c, '-')
        except curses.error:
            pass
    for r in range(height):
        try:
            win.addch(r, 0, '|')
        except curses.error:
            pass
        try:
            win.addch(r, width - 1, '|')
        except curses.error:
            pass
    try:
        win.addch(0, 0, '+')
        win.addch(0, width - 1, '+')
        win.addch(height - 1, 0, '+')
        win.addch(height - 1, width - 1, '+')
    except curses.error:
        pass
    win.attroff(curses.color_pair(color))


def show_screen(stdscr, lines, title=None, subtitle=None, wait_key=True):
    stdscr.clear()
    h, w = stdscr.getmaxyx()
    start_row = h // 2 - len(lines) // 2
    if title:
        r = start_row - 2
        stdscr.attron(curses.color_pair(COLOR_FOOD) | curses.A_BOLD)
        stdscr.addstr(r, w // 2 - len(title) // 2, title)
        stdscr.attroff(curses.color_pair(COLOR_FOOD) | curses.A_BOLD)
    for i, line in enumerate(lines):
        stdscr.addstr(start_row + i, w // 2 - len(line) // 2, line)
    if subtitle:
        r = start_row + len(lines) + 1
        stdscr.attron(curses.color_pair(COLOR_HUD))
        stdscr.addstr(r, w // 2 - len(subtitle) // 2, subtitle)
        stdscr.attroff(curses.color_pair(COLOR_HUD))
    stdscr.refresh()
    if wait_key:
        stdscr.nodelay(False)
        while True:
            k = stdscr.getch()
            if k in (ord(' '), ord('\n'), ord('q'), 27):
                return k


def game_loop(stdscr):
    curses.curs_set(0)
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(COLOR_SNAKE_HEAD, curses.COLOR_GREEN,   -1)
    curses.init_pair(COLOR_SNAKE_BODY, curses.COLOR_CYAN,    -1)
    curses.init_pair(COLOR_FOOD,       curses.COLOR_RED,     -1)
    curses.init_pair(COLOR_BORDER,     curses.COLOR_YELLOW,  -1)
    curses.init_pair(COLOR_HUD,        curses.COLOR_WHITE,   -1)
    curses.init_pair(COLOR_DEATH,      curses.COLOR_MAGENTA, -1)

    # Welcome screen
    k = show_screen(stdscr,
        ["Usa las flechas o WASD para moverte.",
         "Come la comida (●) para crecer.",
         "No choques con las paredes ni contigo.",
         "",
         "Presiona ESPACIO para empezar  |  Q para salir"],
        title="🐍  SNAKE  🐍")
    if k == ord('q'):
        return

    while True:
        h, w = stdscr.getmaxyx()
        board_h = h - 2   # leave 2 rows for HUD
        board_w = w

        win = curses.newwin(board_h, board_w, 2, 0)
        win.keypad(True)
        win.nodelay(True)

        mid_r, mid_c = board_h // 2, board_w // 2
        snake = [(mid_r, mid_c), (mid_r, mid_c - 1), (mid_r, mid_c - 2)]
        snake_set = set(snake)
        direction = (0, 1)
        food = place_food(snake_set, board_h, board_w)
        score = 0
        high_score = load_high_score()
        is_new_record = False

        while True:
            delay = speed_for_score(score)

            # Input — collect last valid key in this frame
            new_dir = direction
            t0 = time.monotonic()
            while time.monotonic() - t0 < delay:
                k = win.getch()
                if k == ord('q'):
                    save_high_score(score)
                    return
                if k in DIRS:
                    candidate = DIRS[k]
                    if candidate != OPPOSITES.get(direction):
                        new_dir = candidate
                time.sleep(0.01)
            direction = new_dir

            # Move
            head = (snake[0][0] + direction[0], snake[0][1] + direction[1])

            # Collision
            if (head[0] <= 0 or head[0] >= board_h - 1 or
                    head[1] <= 0 or head[1] >= board_w - 1 or
                    head in snake_set):
                is_new_record = save_high_score(score)
                break

            snake.insert(0, head)
            snake_set.add(head)

            if head == food:
                score += 1
                food = place_food(snake_set, board_h, board_w)
                if score > high_score:
                    high_score = score
            else:
                tail = snake.pop()
                snake_set.discard(tail)

            # Draw
            win.erase()
            draw_border(win, board_h, board_w, COLOR_BORDER)

            # Food
            win.attron(curses.color_pair(COLOR_FOOD) | curses.A_BOLD)
            try:
                win.addch(food[0], food[1], '*')
            except curses.error:
                pass
            win.attroff(curses.color_pair(COLOR_FOOD) | curses.A_BOLD)

            # Snake body
            win.attron(curses.color_pair(COLOR_SNAKE_BODY))
            for r, c in snake[1:]:
                try:
                    win.addch(r, c, 'o')
                except curses.error:
                    pass
            win.attroff(curses.color_pair(COLOR_SNAKE_BODY))

            # Snake head
            win.attron(curses.color_pair(COLOR_SNAKE_HEAD) | curses.A_BOLD)
            try:
                win.addch(snake[0][0], snake[0][1], '>' if direction == (0,1) else
                                                     '<' if direction == (0,-1) else
                                                     '^' if direction == (-1,0) else 'v')
            except curses.error:
                pass
            win.attroff(curses.color_pair(COLOR_SNAKE_HEAD) | curses.A_BOLD)

            win.refresh()

            # HUD
            speed_label = ["lento","normal","rápido","muy rápido","veloz"][min(4, score // 5)]
            hud = f" Puntos: {score}   High score: {high_score}   Velocidad: {speed_label}   [Q] salir "
            stdscr.attron(curses.color_pair(COLOR_HUD))
            stdscr.addstr(0, 0, hud.ljust(w - 1))
            stdscr.addstr(1, 0, "─" * (w - 1))
            stdscr.attroff(curses.color_pair(COLOR_HUD))
            stdscr.refresh()

        # Death screen
        record_line = "¡NUEVO RÉCORD! 🏆" if is_new_record else f"High score: {high_score}"
        k = show_screen(stdscr,
            [f"Puntuación final: {score}",
             record_line,
             "",
             "ESPACIO  →  jugar de nuevo",
             "   Q     →  salir"],
            title="  GAME OVER  ",
            subtitle=None)
        if k == ord('q') or k == 27:
            return


def main():
    try:
        curses.wrapper(game_loop)
    except KeyboardInterrupt:
        pass
    print("¡Hasta la próxima! 🐍")


if __name__ == "__main__":
    main()

