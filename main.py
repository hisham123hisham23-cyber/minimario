from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle

VIEW_H = 360
GRAVITY = 1000
SPEED = 180
JUMP = 460
LEVEL_W = 2150

SOLIDS = [
    (0, 0, 600, 40), (700, 0, 500, 40), (1300, 0, 850, 40),
    (250, 120, 100, 16), (450, 180, 100, 16),
    (800, 110, 120, 16), (950, 170, 100, 16),
    (1400, 120, 100, 16), (1550, 180, 100, 16), (1750, 120, 120, 16),
]
COINS = [(285, 150), (485, 210), (835, 140), (985, 200), (1435, 150),
         (1585, 210), (1785, 150), (150, 60), (1000, 60), (1900, 60)]
ENEMIES = [(400, 300, 560), (900, 720, 1150), (1600, 1320, 2050)]
FLAG_X = 2080


def hit(a, b):
    return (a[0] < b[0] + b[2] and a[0] + a[2] > b[0] and
            a[1] < b[1] + b[3] and a[1] + a[3] > b[1])


class Game(Widget):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.touches = {}
        self.keys = set()
        self.score = Label(text="", font_size="22sp", size_hint=(None, None),
                           pos_hint={}, color=(1, 1, 1, 1))
        self.msg = Label(text="", font_size="40sp", color=(1, 1, 0, 1))
        self.add_widget(self.score)
        self.add_widget(self.msg)
        Window.bind(on_key_down=self.kd, on_key_up=self.ku)
        self.reset()
        Clock.schedule_interval(self.update, 1 / 60)

    def kd(self, w, key, *a):
        self.keys.add(key)

    def ku(self, w, key, *a):
        self.keys.discard(key)

    def reset(self):
        self.px, self.py = 40.0, 60.0
        self.vx = self.vy = 0.0
        self.pw, self.ph = 24, 32
        self.ground = False
        self.coins = list(COINS)
        self.enemies = [[x, 40.0, lo, hi, 1] for x, lo, hi in ENEMIES]
        self.points = 0
        self.state = "play"
        self.touches.clear()
        self.msg.text = ""

    # ---------- input ----------
    def btn_rects(self):
        b = self.height * 0.22
        m = b * 0.3
        return {"left": (m, m, b, b), "right": (m * 2 + b, m, b, b),
                "jump": (self.width - b - m, m, b, b)}

    def pressed(self, name):
        x, y, w, h = self.btn_rects()[name]
        pad = w * 0.25
        for (tx, ty) in self.touches.values():
            if x - pad < tx < x + w + pad and y - pad < ty < y + h + pad * 3:
                return True
        k = {"left": (276, 97), "right": (275, 100), "jump": (32, 273, 119)}[name]
        return any(c in self.keys for c in k)

    def on_touch_down(self, t):
        if self.state != "play":
            self.reset()
            return True
        self.touches[t.uid] = (t.x, t.y)
        return True

    def on_touch_move(self, t):
        if t.uid in self.touches:
            self.touches[t.uid] = (t.x, t.y)

    def on_touch_up(self, t):
        self.touches.pop(t.uid, None)

    # ---------- logic ----------
    def update(self, dt):
        dt = min(dt, 1 / 30)
        if self.state == "play":
            self.step(dt)
        self.draw()

    def step(self, dt):
        self.vx = (self.pressed("right") - self.pressed("left")) * SPEED
        if self.pressed("jump") and self.ground:
            self.vy = JUMP
            self.ground = False
        self.vy -= GRAVITY * dt

        self.px += self.vx * dt
        self.px = max(0, self.px)
        for s in SOLIDS:
            if hit((self.px, self.py, self.pw, self.ph), s):
                if self.vx > 0:
                    self.px = s[0] - self.pw
                elif self.vx < 0:
                    self.px = s[0] + s[2]

        self.py += self.vy * dt
        self.ground = False
        for s in SOLIDS:
            if hit((self.px, self.py, self.pw, self.ph), s):
                if self.vy <= 0:
                    self.py = s[1] + s[3]
                    self.ground = True
                else:
                    self.py = s[1] - self.ph
                self.vy = 0

        # coins
        pr = (self.px, self.py, self.pw, self.ph)
        for c in self.coins[:]:
            if hit(pr, (c[0] - 8, c[1] - 8, 16, 16)):
                self.coins.remove(c)
                self.points += 10

        # enemies
        for e in self.enemies[:]:
            e[0] += e[4] * 60 * dt
            if e[0] < e[2] or e[0] > e[3]:
                e[4] *= -1
            er = (e[0], e[1], 24, 24)
            if hit(pr, er):
                if self.vy < 0 and self.py > e[1] + 8:
                    self.enemies.remove(e)
                    self.vy = 300
                    self.points += 50
                else:
                    self.state = "dead"
                    self.msg.text = "GAME OVER\ntap to restart"

        if self.py < -80:
            self.state = "dead"
            self.msg.text = "GAME OVER\ntap to restart"
        if self.px > FLAG_X - 10 and self.state == "play":
            self.state = "win"
            self.msg.text = "YOU WIN!\nScore: %d\ntap to restart" % self.points

    # ---------- drawing ----------
    def draw(self):
        s = self.height / VIEW_H
        camx = max(0, min(self.px - 150, LEVEL_W - self.width / s))

        def R(x, y, w, h):
            Rectangle(pos=((x - camx) * s, y * s), size=(w * s, h * s))

        self.canvas.before.clear()
        with self.canvas.before:
            Color(0.4, 0.7, 1)
            Rectangle(pos=self.pos, size=self.size)
            Color(0.45, 0.25, 0.1)
            for sd in SOLIDS:
                R(*sd)
            Color(0.2, 0.7, 0.2)
            for sd in SOLIDS:
                R(sd[0], sd[1] + sd[3] - 6, sd[2], 6)
            Color(1, 0.85, 0)
            for c in self.coins:
                R(c[0] - 8, c[1] - 8, 16, 16)
            Color(0.6, 0.3, 0.1)
            for e in self.enemies:
                R(e[0], e[1], 24, 24)
            Color(0, 0, 0)
            for e in self.enemies:
                R(e[0] + 5, e[1] + 14, 5, 5)
                R(e[0] + 14, e[1] + 14, 5, 5)
            Color(0.9, 0.9, 0.9)
            R(FLAG_X, 40, 4, 100)
            Color(0.9, 0.1, 0.1)
            R(FLAG_X + 4, 110, 30, 30)
            Color(0.9, 0.1, 0.1)
            R(self.px, self.py, self.pw, self.ph * 0.6)
            Color(0.1, 0.2, 0.9)
            R(self.px, self.py, self.pw, self.ph * 0.4)
            Color(1, 0.8, 0.6)
            R(self.px + 4, self.py + self.ph * 0.6, self.pw - 8, self.ph * 0.4)
            # buttons
            for name, (x, y, w, h) in self.btn_rects().items():
                Color(1, 1, 1, 0.55 if self.pressed(name) else 0.25)
                Rectangle(pos=(x, y), size=(w, h))

        self.score.text = "Score: %d" % self.points
        self.score.texture_update()
        self.score.size = self.score.texture_size
        self.score.pos = (10, self.height - self.score.height - 10)
        self.msg.center = self.center


class MarioApp(App):
    def build(self):
        self.title = "Mini Mario"
        return Game()


if __name__ == "__main__":
    MarioApp().run()
