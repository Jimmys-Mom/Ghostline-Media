# GHOSTLINE // THERMAL PROTOCOL - food timer run by NULLWALL, the rogue AI in the skin.
# Radial dial in the player controls. RunScript(special://skin/scripts/ghost_food.py[,set|pause|add|cancel])
import math, random, re, sys, time
import xbmc, xbmcgui, xbmcvfs

H = xbmcgui.Window(10000)
P = 'ghost.food.'
SKIN = xbmcvfs.translatePath('special://skin/')
FOODS = [('POPCORN', 3), ('HOT POCKET', 2), ('RAMEN', 4), ('MAC + CHEESE', 9), ('EGGS', 7), ('NUGGETS', 10),
         ('PIZZA ROLLS', 12), ('FRIES', 15), ('FROZEN PIZZA', 15), ('WINGS', 22), ('LEFTOVERS', 2)]
NAG = ['> NULLWALL does not forgive burnt food', '> the smoke detector is not your ally', '> retrieve the payload, operator',
       '> your stomach filed a complaint with the kernel', '> thermal runaway is not a feature']


def gp(k): return H.getProperty(P + k)
def sp(k, v): H.setProperty(P + k, str(v))
def cp(k): H.clearProperty(P + k)
def toast(msg, ms=5000):
    pass   # no pop-up reminders: the timer stays quiet until the food is done
def fnum(k, d=0.0):
    try:
        return float(gp(k))
    except Exception:
        return d


def remaining():
    return fnum('remain') if gp('paused') else fnum('end') - time.time()


def show(left, total):
    s = max(0, int(left + 0.999))
    sp('left', '%d:%02d' % (s // 60, s % 60))
    sp('ring', 'r%03d' % (2 * max(0, min(50, int(math.ceil(50 * left / 5400.0))))))
    sp('seg', int(round(10 * left / total)) if total > 0 else 0)
    f = 2 * max(0, min(50, int(round(50 * (1 - left / total))) if total > 0 else 0))   # ring fills as time passes
    sp('fill', 'r%03d' % f); sp('fillg', 'g%03d' % f)
    r = 2 * max(0, min(50, int(round(50 * left / 5400.0))))   # ring sits at the set time on the 0-90 dial and drains to 0
    sp('ringg', 'g%03d' % r)


def tier_for(m):
    return 1 if m < 5 else 2 if m < 10 else 3 if m < 16 else 4 if m < 26 else 5 if m < 41 else 6


def ask_new():
    d = xbmcgui.Dialog()
    items = ['%-14s %2d MIN' % f for f in FOODS] + ['CUSTOM PAYLOAD...']
    i = d.select('THERMAL PROTOCOL // assign payload', items)
    if i < 0:
        return None
    if i < len(FOODS):
        name, mins = FOODS[i]
    else:
        name = d.input('PAYLOAD NAME', type=xbmcgui.INPUT_ALPHANUM).strip().upper()[:14] or 'FOOD'
        mins = 5
    m = d.numeric(0, '%s :: minutes' % name, str(mins))
    mins = int(m) if m and m.isdigit() else 0
    return (name, mins) if mins > 0 else None


def start(name, secs):
    tok = '%08x' % random.getrandbits(32)
    sp('name', name); sp('end', time.time() + secs); sp('total', secs); sp('tok', tok); sp('active', 1)
    sp('tier', tier_for(secs / 60.0))
    for k in ('warn', 'alarm', 'paused', 'remain'):
        cp(k)
    show(secs, secs)
    toast('NULLWALL is watching your %s :: %d:%02d' % (name, secs // 60, secs % 60))
    leave_timer_screen('9803')               # straight back to the show; the orange chip holds pause / +1 / abort
    return tok


def leave_timer_screen(focus):
    # close the timer screen and park the remote's focus on the timer chip in the player controls
    xbmc.executebuiltin('Dialog.Close(1190)')
    for _ in range(10):
        if not xbmc.getCondVisibility('Window.IsVisible(1190)'):
            break
        xbmc.sleep(40)
    if xbmc.getCondVisibility('Window.IsVisible(videoosd)'):
        xbmc.sleep(80)
        xbmc.executebuiltin('SetFocus(%s)' % focus)


def stop():
    for k in ('name', 'end', 'total', 'tok', 'active', 'left', 'seg', 'ring', 'ringg', 'fill', 'fillg', 'warn', 'alarm', 'paused', 'remain'):
        cp(k)


class Breach(xbmcgui.WindowXMLDialog):
    def onInit(self):
        self.choice = None
        self.setProperty('payload', gp('name'))
        self.setProperty('nag', random.choice(NAG))
        self.clearProperty('blip')
        try:
            self.setFocusId(11)
        except Exception:
            pass

    def blip(self):
        if getattr(self, 'leaving', False):
            return
        self.leaving = True
        self.setProperty('blip', '1')          # netrunner dissolves into pixels
        xbmc.sleep(520)
        self.choice = 11
        self.close()

    def snooze(self):
        if getattr(self, 'leaving', False):
            return
        self.leaving = True
        self.choice = 12
        self.close()

    def onClick(self, cid):
        if cid == 12:
            self.snooze()
        else:
            self.blip()

    def onAction(self, a):
        aid = a.getId()
        # OK / Enter (remote or keyboard), Back, Esc: timer off, show resumes. Only OK while the snooze chip is selected snoozes.
        if aid in (7, 100, 10, 92, 12, 68, 79, 229):
            if aid in (7, 100) and self.getFocusId() == 12:
                self.snooze()
            else:
                self.blip()


def alarm():
    p = xbmc.Player()
    paused_by_us = False
    if p.isPlayingVideo() and not xbmc.getCondVisibility('Player.Paused'):
        p.pause(); paused_by_us = True
    sp('alarm', 1)
    w = Breach('GhostFood.xml', SKIN, 'Default', '1080i')
    w.doModal()
    choice = w.choice
    del w
    cp('alarm')
    snooze = choice == 12
    if snooze:
        sp('end', time.time() + 120); sp('total', 120); cp('warn')
        toast('snooze granted :: 2:00. NULLWALL is counting.', 4000)
    else:
        stop()
    if paused_by_us and p.isPlayingVideo() and xbmc.getCondVisibility('Player.Paused'):
        p.pause()
    return snooze


def tick(tok):
    mon = xbmc.Monitor()
    player = xbmc.Player()
    gone = None                                  # when the video stopped (grace period covers episode switches)
    while not mon.abortRequested():
        if gp('tok') != tok:
            return
        if player.isPlayingVideo():
            gone = None
        else:
            gone = gone or time.time()
            if time.time() - gone > 4:           # left the show / movie: the timer ends with it
                xbmc.log('GHOSTLINE: food timer ended - playback stopped', xbmc.LOGINFO)
                stop()
                return
        total = fnum('total', 1)
        if gp('paused'):
            show(fnum('remain'), total)
        else:
            left = fnum('end') - time.time()
            if left <= 0:
                show(0, total)
                if not alarm():
                    return
                continue
            show(left, total)
        if int(time.time()) % 15 == 0 and gp('logged') != str(int(time.time())):
            sp('logged', int(time.time())); xbmc.log('GHOSTLINE: food timer %s left, ring %s' % (gp('left'), gp('ring')), xbmc.LOGINFO)
        if mon.waitForAbort(0.25):
            return


act = (sys.argv[1] if len(sys.argv) > 1 else 'set').lower()
running = bool(gp('active') and gp('tok'))
if act == 'pause' and running:
    if gp('paused'):
        sp('end', time.time() + fnum('remain')); cp('paused'); cp('remain')
    else:
        sp('remain', max(0.0, remaining())); sp('paused', 1)
elif act == 'add' and running:
    if gp('paused'):
        sp('remain', fnum('remain') + 60)
    else:
        sp('end', fnum('end') + 60)
    sp('total', max(fnum('total'), remaining())); cp('warn')
elif act == 'cancel':
    if running:
        stop(); toast('thermal lock released', 2500)
    leave_timer_screen('602')                # abort closes the timer screen; remote focus back on play/pause
elif act == 'start':                         # from the timer screen's picker: start,<minutes>,<seconds>
    try:
        secs = int(sys.argv[2] or 0) * 60 + int(sys.argv[3] or 0)
    except Exception:
        secs = 0
    if secs > 0:
        tick(start('TIMER', secs))
elif act == 'preset':                        # preset,<NAME>,<minutes>
    try:
        tick(start(sys.argv[2].replace('_', ' ').upper()[:14], int(sys.argv[3]) * 60))
    except Exception:
        pass
elif act == 'cwatch' and not running:        # keeps the minutes label + food stack in sync with the custom slider
    # NOTE: never touch skin-window controls from python (getControl on a skin window crashes Kodi).
    # Read the slider through its label instead; move it with normal navigation actions.
    def apply(cur):
        cur = max(1, min(90, int(cur)))
        sp('custom', cur); sp('cbar', '%02d' % int(round((cur - 1) / 89.0 * 60))); sp('tier', tier_for(cur))
        pf = 2 * int(round(cur / 90.0 * 50)); sp('pfill', 'r%03d' % pf); sp('pfillg', 'g%03d' % pf)
        return cur
    apply(1)
    mon = xbmc.Monitor(); last = None
    for _ in range(40):
        if xbmc.getCondVisibility('Window.IsVisible(1190)'):
            break
        xbmc.sleep(50)
    while not mon.abortRequested() and xbmc.getCondVisibility('Window.IsVisible(1190)'):
        lab = xbmc.getInfoLabel('Control.GetLabel(9863)')
        m = re.search(r'[\d.]+', lab or '')
        if m and lab != last:
            last = lab
            try:
                apply(1 + round(float(m.group(0)) / 100.0 * 89))
            except Exception:
                pass
        xbmc.sleep(80)
elif act in ('cinc', 'cdec'):
    xbmc.executebuiltin('SetFocus(9863)')
    xbmc.executebuiltin('Action(%s)' % ('Right' if act == 'cinc' else 'Left'))
elif act == 'cstart':
    try:
        cur = int(gp('custom') or 10)
    except Exception:
        cur = 10
    tick(start('SNACKS', cur * 60))
elif act == 'custom':                       # any time: type the minutes
    m = xbmcgui.Dialog().numeric(0, 'NETRUN // minutes', '5')
    if m and m.isdigit() and int(m) > 0:
        tick(start('TIMER', int(m) * 60))
elif act == 'set':
    new = ask_new()
    if new:
        tick(start(new[0], new[1] * 60))
