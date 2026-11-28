import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "pet.py")

with io.open(PATH, "r", encoding="utf-8") as fh:
    text = fh.read()


def sub(old, new, label):
    global text
    if old not in text:
        raise SystemExit("MISS: " + label)
    text = text.replace(old, new, 1)


# 1) 状态字段
sub(
    """        self.focus_until = 0.0
        self.focus_mode = False""",
    """        self.focus_until = 0.0
        self.focus_mode = False
        self.focus_total = 0.0
        self.focus_started = 0.0
        self.break_until = 0.0
        self.focus_distracted = 0
        self.hud_layer = None
        self._hud_key = None""",
    "focus fields",
)

# 2) render 支持 HUD
sub(
    """        if self.bubble_layer is not None:
            self.win[:offset] = self.bubble_layer
            self._top_cleared = False
        elif not self._top_cleared:""",
    """        if self.bubble_layer is not None:
            self.win[:offset] = self.bubble_layer
            self._top_cleared = False
        elif self.hud_layer is not None:
            self.win[:offset] = self.hud_layer
            self._top_cleared = False
        elif not self._top_cleared:""",
    "render hud",
)

# 3) idle loop 不再管专注结束
sub(
    """            if self.focus_mode and now >= self.focus_until:
                self.focus_mode = False
                self._set_state("idle")
                self.say(random.choice(self.skin.lines.get("break") or ["时间到啦博士，起来活动活动！"]), 8.0)
                if self.cfg.get("sound", True):
                    try:
                        winsound.MessageBeep(winsound.MB_ICONASTERISK)
                    except Exception:
                        pass
""",
    "",
    "idle focus block",
)

# 4) _on_tick 里推进专注 / 休息 / HUD
sub(
    """        if self.bubble_text and time.time() > self.bubble_until:
            self.bubble_text = ""
            self.bubble_detail = ""
            self.bubble_layer = None
        self._render()""",
    """        now = time.time()
        if self.bubble_text and now > self.bubble_until:
            self.bubble_text = ""
            self.bubble_detail = ""
            self.bubble_layer = None
        self._tick_focus(now)
        self._render()""",
    "on_tick focus",
)

# 5) 点击：专注中戳她会被告状
sub(
    """    def _on_click(self):
        self._wake()
        self.cfg["clicks"] = int(self.cfg.get("clicks", 0)) + 1
        save_config(self.cfg)""",
    """    def _on_click(self):
        self._wake()
        if self.focus_mode:
            self.focus_distracted += 1
            left = max(1, int((self.focus_until - time.time()) // 60))
            clips = self.skin.click_clips()
            if clips:
                self.state = "click"
                self.clip = random.choice(clips)
                self.index = 0
                self.one_shot = True
                self._prefetch(self.clip)
            line = random.choice(self.skin.lines.get("focus") or ["别分心，博士。"])
            self.say("还剩 %d 分钟，忍一忍。" % left, 4.0, line)
            return
        self.cfg["clicks"] = int(self.cfg.get("clicks", 0)) + 1
        save_config(self.cfg)""",
    "click focus",
)

# 6) 专注开始 / 停止
sub(
    """    def _toggle_focus(self):
        if self.focus_mode:
            self.focus_mode = False
            self._set_state("idle")
            self.say("行，计时停了。别老坐着，腰会抗议的。", 5.0)
            return
        minutes = int(self.cfg.get("focus_minutes", 25))
        self.focus_mode = True
        self.focus_until = time.time() + minutes * 60
        self._set_state("focus")""",
    """    def _toggle_focus(self):
        if self.focus_mode:
            spent = int((time.time() - self.focus_started) // 60)
            self.focus_mode = False
            self.focus_total = 0.0
            self.hud_layer = None
            self._hud_key = None
            self._set_state("idle")
            self.say("行，这轮就记 %d 分钟，下次补上。" % spent, 5.0)
            return
        minutes = int(self.cfg.get("focus_minutes", 25))
        self.focus_mode = True
        self.focus_total = float(minutes * 60)
        self.focus_started = time.time()
        self.focus_distracted = 0
        self.break_until = 0.0
        self.focus_until = self.focus_started + self.focus_total
        self._set_state("focus")""",
    "toggle focus",
)

# 7) 新增 HUD / 完成 / 统计方法，插到 _set_state 之前
anchor = "    def _set_state(self, state):"
new_methods = '''    # ---------- 专注：进度条、休息、统计 ----------
    def _focus_stats(self):
        today = time.strftime("%Y-%m-%d")
        stats = self.cfg.get("focus") or {}
        if stats.get("date") != today:
            stats = {"date": today, "rounds": 0, "minutes": 0}
        return stats

    def _tick_focus(self, now):
        if self.focus_mode:
            if now >= self.focus_until:
                self._complete_focus()
            else:
                self._update_hud(now)
        elif self.break_until:
            if now >= self.break_until:
                self.break_until = 0.0
                self.hud_layer = None
                self._hud_key = None
                if self.cfg.get("sound", True):
                    try:
                        winsound.MessageBeep(winsound.MB_ICONASTERISK)
                    except Exception:
                        pass
                self.say("休息结束，回来干活啦！", 6.0)
            else:
                self._update_hud(now)
        elif self.hud_layer is not None:
            self.hud_layer = None
            self._hud_key = None

    def _update_hud(self, now):
        if self.focus_mode:
            remaining = max(0, int(self.focus_until - now))
            total = max(1, int(self.focus_total))
            key = ("focus", remaining)
        else:
            remaining = max(0, int(self.break_until - now))
            total = max(1, int(self.cfg.get("break_minutes", 5)) * 60)
            key = ("break", remaining)
        if key == self._hud_key:
            return
        self._hud_key = key
        self.hud_layer = self._premultiply(self._draw_hud(key[0], remaining, total))

    def _draw_hud(self, mode, remaining, total):
        canvas = Image.new("RGBA", (self.width, self.bubble_h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)
        pill_w = min(int(230 * self.scale), self.width - 40)
        pill_h = int(46 * self.scale)
        left = (self.width - pill_w) // 2
        top = 6
        draw.rounded_rectangle(
            [left, top, left + pill_w, top + pill_h], radius=12, fill=(24, 27, 36, 236)
        )
        draw.rounded_rectangle(
            [left, top, left + pill_w, top + pill_h],
            radius=12,
            outline=(255, 255, 255, 36),
            width=1,
        )
        minutes, seconds = divmod(remaining, 60)
        clock = "%02d:%02d" % (minutes, seconds)
        label = "专注 %s" % clock if mode == "focus" else "休息 %s" % clock
        text_w = draw.textlength(label, font=self.font_small)
        draw.text(
            (left + (pill_w - text_w) / 2, top + int(9 * self.scale)),
            label,
            font=self.font_small,
            fill=(232, 240, 250, 240),
        )
        bar_l = left + 14
        bar_r = left + pill_w - 14
        bar_y = top + pill_h - 12
        draw.rounded_rectangle(
            [bar_l, bar_y, bar_r, bar_y + 5], radius=3, fill=(255, 255, 255, 46)
        )
        if total > 0:
            ratio = max(0.0, min(1.0, 1.0 - remaining / float(total)))
            fill_r = bar_l + max(6, (bar_r - bar_l) * ratio)
            color = (126, 222, 206, 238) if mode == "focus" else (255, 199, 120, 238)
            draw.rounded_rectangle([bar_l, bar_y, fill_r, bar_y + 5], radius=3, fill=color)
        return canvas

    def _complete_focus(self):
        minutes = int(round(self.focus_total / 60))
        stats = self._focus_stats()
        stats["rounds"] = int(stats.get("rounds", 0)) + 1
        stats["minutes"] = int(stats.get("minutes", 0)) + minutes
        self.cfg["focus"] = stats
        save_config(self.cfg)

        self.focus_mode = False
        self.focus_total = 0.0
        self.hud_layer = None
        self._hud_key = None

        clips = self.skin.click_clips()
        if clips:
            self.state = "click"
            self.clip = random.choice(clips)
            self.index = 0
            self.one_shot = True
            self._prefetch(self.clip)

        break_minutes = int(self.cfg.get("break_minutes", 5))
        self.break_until = time.time() + break_minutes * 60
        detail = ""
        if self.focus_distracted:
            detail = "中间戳了我 %d 次，都记着呢。" % self.focus_distracted
        self.say(
            "完成一轮！今天第 %d 轮，休息 %d 分钟。" % (stats["rounds"], break_minutes),
            9.0,
            detail,
        )
        if self.cfg.get("sound", True):
            try:
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
            except Exception:
                pass

'''
sub(anchor, new_methods + anchor, "insert hun methods")

# 8) 启动时可选自动进入专注，方便截图/演示
sub(
    """        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:""",
    """        if os.environ.get("PET_DEMO_FOCUS") == "1":
            self._toggle_focus()
        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:""",
    "demo focus",
)

tmp = PATH + ".tmp"
with io.open(tmp, "w", encoding="utf-8") as fh:
    fh.write(text)
os.replace(tmp, PATH)
print("focus upgrade applied")
