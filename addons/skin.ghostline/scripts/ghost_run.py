# GHOSTLINE // NEON RUN  (secret: type "cyberpunk" on the home screen)
# Endless runner in the spirit of the no-internet dino game.
#   JUMP = SELECT / SPACE / click   HIGH JUMP = UP   (every jump needs its own press: holding never auto-jumps)
#   Jump the futuristic cars, duck under the ships and sky ambulances.
#   DOWN = duck on the ground, slam down fast in the air          BACK = quit
# Smoothness: everything that just moves sideways (city, ships, ground, obstacles) is handed to Kodi's own
# animation engine, which draws it at the screen's full refresh rate. The script only moves the runner up/down
# and does the maths for collisions, so there's almost no per-frame work to stutter.
import json, random, time
import xbmc, xbmcgui, xbmcvfs

TEX = 'special://skin/media/ghost/white.png'
NEON = 'special://skin/media/ghost/neon/'
PREFS = 'special://profile/addon_data/plugin.video.ghostline/prefs.json'
CYAN, PINK = '0xFF00ECFF', '0xFFFF2A6D'
GROUND = 560                       # (1280x720 canvas)
PX, PW, PH = 150, 60, 74           # runner standing
DW, DH = 76, 40                    # runner ducking
SPAWN_X, TRAVEL = 1290, 1420       # obstacles start off the right edge and slide this far
JUMP = ('7', '100', '12', '79', '13', '122')
JUMP_HI = ('3',)
DUCK = ('4', '101', '105', '6')
QUIT = ('10', '92', '9')


def load_best():
    try:
        f = xbmcvfs.File(PREFS); s = f.read(); f.close(); return int(json.loads(s or '{}').get('neonbest', 0))
    except Exception:
        return 0


def save_best(v):
    try:
        f = xbmcvfs.File(PREFS); s = f.read(); f.close(); p = json.loads(s or '{}')
    except Exception:
        p = {}
    p['neonbest'] = v
    f = xbmcvfs.File(PREFS, 'w'); f.write(json.dumps(p)); f.close()


HOME = xbmcgui.Window(10000)
_tok = [0]


def trigger(ctrl, prop, anims):
    """(Re)start one-shot animations on a control: each start gets a fresh condition token, so Kodi runs them anew."""
    _tok[0] += 1
    cond = 'String.IsEqual(Window(Home).Property(%s),%d)' % (prop, _tok[0])
    ctrl.setAnimations([('conditional', a + ' condition=' + cond) for a in anims])
    HOME.setProperty(prop, str(_tok[0]))
    ctrl.setVisible(True)


def loop_slide(ctrl, dist, ms, delay=0):
    ctrl.setVisible(False)
    ctrl.setAnimations([('conditional', 'effect=slide start=0,0 end=-%d,0 time=%d delay=%d tween=linear condition=true loop=true' % (dist, max(200, int(ms)), delay))])
    ctrl.setVisible(True)


class Game(xbmcgui.WindowDialog):
    def __init__(self):
        self.alive = True
        self.jump_req = self.duck_req = False
        img = lambda x, y, w, h, t, c='0xFFFFFFFF': self._add(xbmcgui.ControlImage(x, y, w, h, t, colorDiffuse=c))
        img(0, 0, 1280, 720, TEX, '0xFF04050C')
        img(0, 0, 1280, GROUND, NEON + 'sky.png')
        # twinkling stars
        for _ in range(34):
            sz = random.choice((8, 10, 12, 16))
            c = img(random.randint(0, 1270), random.randint(0, 300), sz, sz, NEON + 'star.png')
            c.setAnimations([('conditional', 'effect=fade start=100 end=%d time=%d delay=%d pulse=true condition=true' % (random.randint(5, 40), random.randint(700, 2600), random.randint(0, 2000)))])
        # ships cross the sky on their own loops
        for tex, w, h, y, ms, dl in (('ship_barge.png', 220, 60, 210, 26000, 0), ('ship_fighter.png', 120, 40, 90, 9000, 3000),
                                     ('ship_car.png', 90, 34, 300, 14000, 7000), ('ship_car.png', 70, 26, 150, 18000, 11000)):
            loop_slide(img(1300, y, w, h, NEON + tex), 1300 + w + 40, ms, dl)
        # night city: far + near skyline (each picture is two copies wide, so a 1280 px slide loops seamlessly)
        loop_slide(img(0, GROUND - 300, 2560, 300, NEON + 'city_far2.png'), 1280, 36000)
        loop_slide(img(0, GROUND - 260, 2560, 260, NEON + 'city_near2.png'), 1280, 10500)
        img(0, GROUND, 1280, 3, TEX, CYAN)
        img(0, GROUND + 3, 1280, 157, TEX, '0x2205080D')
        self.runner = img(PX, GROUND - PH, PW, PH, NEON + 'runner.gif')
        # obstacle pools, one picture per obstacle
        # obstacle pools, one picture per obstacle: (texture, width, height) - pictures carry 6 px of glow padding
        self.kinds = {'car': [('car_hover.png', 122, 52), ('car_muscle.png', 142, 60), ('car_bike.png', 96, 52)],
                      'fly': [('fly_ambulance.png', 162, 78), ('fly_patrol.png', 142, 72), ('fly_courier.png', 124, 70)]}
        self.pool = {}
        for kind, looks in self.kinds.items():
            for tex, w, h in looks:
                self.pool[tex] = [img(SPAWN_X, 0, w, h, NEON + tex) for _ in range(2)]
        for lst in self.pool.values():
            for c in lst:
                c.setVisible(False)
        self.live = []
        self.panel = img(390, 250, 500, 230, TEX, '0xE605080D')
        self.panel_line = img(390, 250, 500, 3, TEX, PINK)
        self.retry = self._add(xbmcgui.ControlButton(440, 390, 190, 56, 'RETRY', focusTexture='special://skin/media/ghost/pill38_fill.png',
                                                     noFocusTexture='special://skin/media/ghost/pill38_line.png', alignment=6, font='font13',
                                                     textColor='0xFFE6FBFF', focusedColor='0xFF05080D'))
        self.quit = self._add(xbmcgui.ControlButton(650, 390, 190, 56, 'QUIT', focusTexture='special://skin/media/ghost/pill38_fill.png',
                                                    noFocusTexture='special://skin/media/ghost/pill38_line.png', alignment=6, font='font13',
                                                    textColor='0xFFE6FBFF', focusedColor='0xFF05080D'))
        self.retry.controlRight(self.quit); self.quit.controlLeft(self.retry)
        self.retry.controlLeft(self.quit); self.quit.controlRight(self.retry)
        self.title = self._add(xbmcgui.ControlLabel(60, 40, 600, 50, '[COLOR FFFF2A6D]//[/COLOR] NEON RUN', 'font30_title', '0xFF00ECFF'))
        self.sector = self._add(xbmcgui.ControlLabel(60, 84, 600, 30, '', 'font10', '0x8800ECFF'))
        self.score_l = self._add(xbmcgui.ControlLabel(680, 40, 540, 50, '', 'font30_title', '0xFFE6FBFF', alignment=1))
        self.msg = self._add(xbmcgui.ControlLabel(0, 290, 1280, 60, '', 'font30_title', '0xFFE6FBFF', alignment=2))
        self.msg2 = None
        self.sub = self._add(xbmcgui.ControlLabel(0, 350, 1280, 40, '', 'font13', '0xAAE6FBFF', alignment=2))
        self.best = load_best()
        self.ground_speed = 0
        self.dead_at = 0.0
        self.show_panel(False)
        self.reset()
        self.state = 'ready'
        self.msg.setLabel('JACK IN')
        self.sub.setLabel('JUMP: SPACE / SELECT / CLICK    HIGH JUMP: UP    DUCK / SLAM: DOWN    BACK: quit')
        self.last_jump_ev = 0.0

    def _add(self, c):
        self.addControl(c); return c

    def show_panel(self, on):
        for c in (self.panel, self.panel_line, self.retry, self.quit):
            c.setVisible(on)
        if on:
            self.setFocus(self.retry)

    def reset(self):
        self.y, self.vy, self.speed, self.dist, self.next_gap = 0.0, 0.0, 430.0, 0.0, 1.2
        self.duck_until, self.ducked, self.level, self.last_label = 0.0, False, 1, 0.0
        self.takeoff, self.boosted, self.ry = 0.0, True, None
        for o in self.live:
            o['c'].setVisible(False)
        self.live = []
        self.set_duck(False)
        self.set_ground(430.0)

    def set_ground(self, v):
        pass

    def onAction(self, action):
        a = str(action.getId())
        if a in QUIT:
            self.alive = False
        elif a in JUMP or a in JUMP_HI:
            t = time.time()
            if t - self.last_jump_ev > 0.18:      # a held key repeats every few ms: only a fresh press jumps
                self.jump_req = 'hi' if a in JUMP_HI else 'lo'
            self.last_jump_ev = t
        elif a in DUCK:
            self.duck_req = True

    def onControl(self, control):
        if control == self.quit:
            self.alive = False
        elif control == self.retry and self.state == 'dead' and time.time() - self.dead_at > 0.6:
            self.jump_req = 'lo'

    def set_duck(self, on):
        if on == getattr(self, 'ducked_shown', None):
            return
        self.ducked_shown = on
        self.ducked = on
        if on:
            self.runner.setWidth(DW); self.runner.setHeight(DH)
        else:
            self.runner.setWidth(PW); self.runner.setHeight(PH)

    def spawn(self, kind, extra=0.0, now=0.0):
        tex, w, h = random.choice(self.kinds[kind])
        free = [c for c in self.pool[tex] if not any(o['c'] is c for o in self.live)]
        if not free:
            return
        c = free[0]
        o = {'c': c, 'kind': kind}
        if kind == 'car':                        # on the road: jump it
            y = GROUND - h + 6
            o['top'], o['bot'] = y + 14, GROUND
        else:                                    # hovering just above a ducked runner: duck under it
            bot = GROUND - DH - 8
            y = bot - h + 6
            o['top'], o['bot'] = y + 10, bot
        o['l'], o['r'] = 14, w - 14              # hitbox inset from the picture's edges
        o['x0'] = SPAWN_X + extra
        o['dist'] = TRAVEL + extra
        o['T'] = o['dist'] / self.speed          # this obstacle keeps the speed it spawned with
        o['t0'] = now
        c.setPosition(int(o['x0']), int(y))
        trigger(c, 'ghost.nr.o%d' % id(c), ['effect=slide start=0,0 end=-%d,0 time=%d tween=linear' % (int(o['dist']), int(o['T'] * 1000))])
        self.live.append(o)

    def wave(self, now):
        sc = self.dist / 40
        choices = ['car', 'car', 'car']
        if sc > 200: choices += ['fly', 'fly']
        if sc > 500: choices += ['fly', 'flycar']
        if sc > 850: choices += ['pair', 'carfly']
        k = random.choice(choices)
        if k == 'pair':
            self.spawn('car', 0, now); self.spawn('car', random.choice((190, 230)) * self.speed / 600, now)
        elif k == 'flycar':
            self.spawn('fly', 0, now); self.spawn('car', 300 * self.speed / 600, now)
        elif k == 'carfly':
            self.spawn('car', 0, now); self.spawn('fly', 320 * self.speed / 600, now)
        else:
            self.spawn(k, 0, now)

    def step(self, dt, now):
        if self.jump_req:
            self.jump_req_kind = self.jump_req
            self.jump_req = False
            if self.state == 'dead' and now - self.dead_at < 0.6:
                return                             # short freeze after a crash so a mashed key doesn't restart instantly
            if self.state != 'run':
                if self.state == 'dead':
                    self.reset()
                    self.show_panel(False)
                self.state = 'run'; self.msg.setLabel(''); self.sub.setLabel('')
            elif self.y == 0 and self.vy == 0:
                self.duck_until = 0; self.set_duck(False)
                hi = self.jump_req_kind == 'hi'
                self.vy = 900.0 if hi else 720.0   # UP = high jump (can clear a flyer if timed right), others = normal
        if self.duck_req:
            self.duck_req = False
            if self.state == 'run':
                self.duck_until = now + 0.55
                if self.y > 0:
                    self.vy = min(self.vy, -1900.0)
        if self.state != 'run':
            return
        sc = self.dist / 40
        self.level = 1 + int(sc // 250)
        self.speed = min(1350.0, 430.0 + sc * 0.62)
        self.dist += self.speed * dt
        self.set_ground(self.speed)
        if self.y > 0 or self.vy > 0:
            self.vy -= 2700.0 * dt
            self.y = max(0.0, self.y + self.vy * dt)
            if self.y == 0:
                self.vy = 0.0
        self.set_duck(self.y == 0 and now < self.duck_until)
        h = DH if self.ducked else PH
        ry = int(GROUND - h - self.y)
        if ry != self.ry:
            self.ry = ry
            self.runner.setPosition(PX, ry)
        self.next_gap -= dt
        if self.next_gap <= 0:
            self.wave(now)
            tight = max(0.55, 1.0 - sc / 2600.0)
            self.next_gap = random.uniform(0.8, 1.6) * tight * (560.0 / self.speed) + 0.32
        w = DW if self.ducked else PW
        rl, rr = PX + 12, PX + w - 12
        rt, rb = GROUND - h - self.y + 6, GROUND - self.y - 4
        keep = []
        for o in self.live:
            p = (now - o['t0']) / o['T']
            if p >= 1.0:
                o['c'].setVisible(False); continue
            x = o['x0'] - o['dist'] * p
            keep.append(o)
            if rr > x + o['l'] and rl < x + o['r'] and rb > o['top'] and rt < o['bot'] - 2:
                self.live = keep + [q for q in self.live if q not in keep and q is not o] + [o]
                self.die()
                return
        self.live = keep
        if now - self.last_label > 0.1:
            self.last_label = now
            self.score_l.setLabel('[COLOR 88E6FBFF]BEST %05d[/COLOR]   %05d' % (max(self.best, int(sc)), int(sc)))
            self.sector.setLabel('SECTOR %02d  ::  %d KM/H' % (self.level, int(self.speed / 4)))

    def die(self):
        self.state = 'dead'
        self.dead_at = time.time()
        for o in self.live:                    # freeze the scene where you crashed
            o['c'].setVisible(False)
        sc = int(self.dist / 40)
        if sc > self.best:
            self.best = sc; save_best(sc)
            self.msg.setLabel('[COLOR FFFF2A6D]FLATLINED[/COLOR]  ::  NEW BEST %d' % sc)
        else:
            self.msg.setLabel('[COLOR FFFF2A6D]FLATLINED[/COLOR]  ::  %d' % sc)
        self.sub.setLabel('')
        self.show_panel(True)


xbmc.log('GHOSTLINE: neon run starting', xbmc.LOGINFO)
try:
    g = Game()
except Exception:
    import traceback; xbmc.log('GHOSTLINE neon run failed to start: ' + traceback.format_exc(), xbmc.LOGWARNING); raise
g.show()
mon = xbmc.Monitor()
last = time.time()
while g.alive and not mon.abortRequested():
    now = time.time(); dt = min(0.05, now - last); last = now
    try:
        g.step(dt, now)
    except Exception:
        import traceback; xbmc.log('GHOSTLINE neon run error: ' + traceback.format_exc(), xbmc.LOGWARNING)
        break
    xbmc.sleep(5)
g.close()
del g
