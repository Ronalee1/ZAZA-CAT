import os
import sys
import json
import math
import random
from PyQt6.QtCore import Qt, QTimer, QPoint, QRect, QFileSystemWatcher
from PyQt6.QtGui import QPixmap, QPainter, QColor, QFont
from PyQt6.QtWidgets import QApplication, QWidget, QLabel, QInputDialog
from todo_window import TodoWindow

DATA_FILE = os.path.join(os.path.dirname(__file__), "data/todo_data.json")
LANG_FILE = os.path.join(os.path.dirname(__file__), "lang.json")

PET_LANG = {
    "zh": {
        "greeting_hello": "你好呀",
        "greeting_touch": "别戳我啦",
        "greeting_ask": "和我玩吗?",
        "focus_start": "加油!专注 {mins} 分钟～",
        "focus_complete": "完美完成!给你点个赞～",
        "encourage": "好厉害，任务完成啦！",
        "focus_title": "专注计时",
        "focus_select": "为「{task}」选择时长(分钟):",
        "unlock_walk": "太棒了！解锁了散步动作！",
        "warning_tired": "人，专注很久啦，休息一下吧？",
        "warning_sleepy": "好困啊～"
    },
    "en": {
        "greeting_hello": "Hello~",
        "greeting_touch": "Stop touching~",
        "greeting_play": "Hehe~",
        "greeting_ask": "Play with me?",
        "focus_start": "Focus {mins} mins~",
        "focus_complete": "Well done! ",
        "encourage": "Great job!",
        "focus_title": "Focus Timer",
        "focus_select": "Set duration for「{task}」:",
        "unlock_walk": "Awesome! Unlocked 'Walk' action! ",
        "warning_tired": "Master, you've worked for a long time. Take a break? ☕",
        "warning_sleepy": "Yawn... I'm sleepy. Shall we take a nap? "
    }
}

BUBBLES_KEYS = ["greeting_hello", "greeting_touch", "greeting_play", "greeting_ask"]
DURATIONS = [5, 15, 25]

STATES = {
    "idle": (60, None),
    "hover": (50, None),
    "click": (30, 2500),
    "dblclick": (25, 2000),
    "drag": (40, None),
    "focus": (50, None),
    "walk": (40, 5000),
    "tired": (80, 8000)
}

PET1, PET2 = "cat1.PNG", "cat2.PNG"
PET_SIZE, PAD = 150, 70
WIN = PET_SIZE + PAD * 2

class LangManager:
    def __init__(self):
        self.current_lang = "zh"
        self.watcher = QFileSystemWatcher()
        if os.path.exists(LANG_FILE):
            self.watcher.addPath(LANG_FILE)
        self.watcher.fileChanged.connect(self._on_lang_file_changed)
        self.load_lang()

    def load_lang(self):
        try:
            if os.path.exists(LANG_FILE):
                with open(LANG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.current_lang = data.get("lang", "zh")
        except:
            self.current_lang = "zh"

    def _on_lang_file_changed(self, path):
        self.load_lang()

    def t(self, key, **kwargs):
        text = PET_LANG.get(self.current_lang, PET_LANG["zh"]).get(key, key)
        try:
            return text.format(**kwargs)
        except:
            return text


lang_mgr = LangManager()

class Bubble(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.label = QLabel(self)
        self.label.setStyleSheet(
            "QLabel { background: rgba(255,255,230,240); border: 2px solid #9b4500; border-radius: 12px; padding: 8px 14px; color: #9b4500; font-size: 14px; font-weight: bold; }")
        self._t = QTimer(self, singleShot=True, timeout=self.hide)

    def popup(self, text, pos, ms=2000):
        self.label.setText(text)
        self.label.adjustSize()
        self.resize(self.label.size())
        self.move(pos)
        self.show()
        self._t.start(ms)

class DesktopPet(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMouseTracking(True)

        self.rewards = 0
        self.level = 1
        self.available_states = ["idle"]

        self.state = "idle"
        self.is_tired = False
        self.dragging = self.hover = self.focusing = False
        self.drag_off = self.press = QPoint()
        self.oy = self.rot = self.ox = 0
        self.scale = 1.0
        self.tick = 0

        self.update_size()
        self.pix1 = QPixmap(PET1).scaled(PET_SIZE, PET_SIZE, Qt.AspectRatioMode.KeepAspectRatio,
                                         Qt.TransformationMode.SmoothTransformation)
        self.pix2 = QPixmap(PET2).scaled(PET_SIZE, PET_SIZE, Qt.AspectRatioMode.KeepAspectRatio,
                                         Qt.TransformationMode.SmoothTransformation)
        self.hit = self.pix1.toImage()

        self.timer = QTimer(self, timeout=self._tick)
        self.end_t = QTimer(self, singleShot=True, timeout=self._auto_switch)
        self.focus_t = QTimer(self, singleShot=True, timeout=self.finish_focus)
        self.progress_t = QTimer(self, timeout=self._update_progress)

        self.data_watcher = QFileSystemWatcher([DATA_FILE])
        self.data_watcher.fileChanged.connect(self._sync_data)
        self._sync_data()

        self.bubble = Bubble()
        self.todo = TodoWindow()
        self.todo.pet_encourage.connect(self._on_encourage)
        self.todo.request_focus.connect(self._on_focus_request)

        if hasattr(self.todo, 'fatigue_warning'):
            self.todo.fatigue_warning.connect(self._trigger_fatigue)

        scr = QApplication.primaryScreen().availableGeometry()
        self.move(scr.width() - WIN - 40, scr.height() - WIN - 40)
        self.todo.move(self.x() - 250, self.y() + 20)
        self.todo.show()
        self._set("idle")

    def _sync_data(self):
        try:
            if os.path.exists(DATA_FILE):
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    todos = json.load(f)
                    done_count = sum(1 for t in todos if t.get("done"))
                    new_level = (done_count // 5) + 1

                    if new_level >= 5 and "walk" not in self.available_states:
                        self.available_states.append("walk")
                        self.bubble.popup(lang_mgr.t("unlock_walk"), self._bub_pos(), 4000)

                    self.level = new_level
        except Exception as e:
            print(f"Sync Error: {e}")

    def _trigger_fatigue(self):
        self.is_tired = True
        if "tired" not in self.available_states:
            self.available_states.append("tired")
        self._set("tired")
        total = self.todo.session_focus_mins
        if total >= 90:
            msg = lang_mgr.t("warning_tired_strong")
        else:
            msg = lang_mgr.t("warning_tired")
        self.bubble.popup(msg, self._bub_pos(), 6000)

    def _auto_switch(self):
        if not self.focusing and not self.dragging:
            if self.is_tired and random.random() < 0.7:
                next_s = "tired"
            else:
                next_s = random.choice(self.available_states)
            self._set(next_s)

    def _tick(self):
        self.tick += 1
        t = self.tick
        s = self.state

        if s == "idle":
            self.oy = int(3 * math.sin(t * 0.1))
        elif s == "walk":
            self.ox = int(40 * math.sin(t * 0.05))
            self.oy = int(5 * abs(math.sin(t * 0.2)))
            self.rot = 5 * math.sin(t * 0.2)
        elif s == "tired":
            self.oy = int(2 * math.sin(t * 0.05))
            self.rot = 2 * math.cos(t * 0.05)
            self.scale = 0.98 + 0.02 * math.sin(t * 0.05)
        elif s == "hover":
            self.oy, self.rot = -2, 3 * math.sin(t * 0.25)
        elif s == "focus":
            self.oy = int(2 * math.sin(t * 0.15))
        elif s == "click":
            self.oy = int(-20 * math.sin((t % 30) / 30 * math.pi))
        elif s == "dblclick":
            self.rot = (t * 8) % 360
        elif s == "drag":
            self.oy = int(2 * math.sin(t * 0.5))

        self.update()

    def _set(self, s):
        self.state = s
        self.tick = self.ox = self.oy = self.rot = 0
        self.scale = 1.0
        cfg = STATES.get(s, STATES["idle"])
        self.timer.start(cfg[0])
        if cfg[1]:
            self.end_t.start(cfg[1])
        else:
            if s == "idle":
                self.end_t.start(random.randint(5000, 10000))
            elif s == "tired":
                self.end_t.start(random.randint(6000, 12000))
        self.update()

    def paintEvent(self, e):
        qp = QPainter(self)
        qp.setRenderHint(QPainter.RenderHint.Antialiasing)

        r = self._pet_rect()
        use_pix = self.pix2 if (self.state in ["hover", "focus", "tired"]) else self.pix1

        qp.save()
        qp.translate(r.center().x() + self.ox, r.center().y() + self.oy)
        qp.rotate(self.rot)
        qp.scale(self.scale, self.scale)
        qp.translate(-PET_SIZE / 2, -PET_SIZE / 2)
        qp.drawPixmap(0, 0, use_pix)
        qp.restore()

        qp.setPen(QColor("#9b4500"))
        qp.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        qp.drawText(r.left(), r.top() - 10, f"Lv.{self.level}")

        if self.focusing and self.focus_total > 0:
            ratio = 1 - self.focus_left / self.focus_total
            bar_x = r.left()
            bar_y = r.bottom() + 8
            bar_w = PET_SIZE
            bar_h = 6

            qp.setPen(Qt.PenStyle.NoPen)
            qp.setBrush(QColor("#f0c090"))
            qp.drawRoundedRect(bar_x, bar_y, bar_w, bar_h, 3, 3)

            if ratio > 0:
                qp.setBrush(QColor("#9b4500"))
                qp.drawRoundedRect(bar_x, bar_y, int(bar_w * ratio), bar_h, 3, 3)

            mins_left = self.focus_left // 60
            secs_left = self.focus_left % 60
            qp.setPen(QColor("#9b4500"))
            qp.setFont(QFont("Arial", 9, QFont.Weight.Bold))
            qp.drawText(bar_x, bar_y + bar_h + 4, bar_w, 16,
                        Qt.AlignmentFlag.AlignCenter, f"{mins_left:02d}:{secs_left:02d}")

    def update_size(self):
        self.resize(WIN + self.rewards * 70, WIN)

    def _pet_rect(self):
        return QRect(PAD + self.rewards * 70, PAD, PET_SIZE, PET_SIZE)

    def _on_pet(self, pos):
        r = self._pet_rect()
        x, y = pos.x() - r.x() - self.ox, pos.y() - r.y() - self.oy
        if not (0 <= x < PET_SIZE and 0 <= y < PET_SIZE): return False
        return self.hit.pixelColor(int(x), int(y)).alpha() > 30

    def start_focus(self, task, mins):
        self.focusing = True
        self.is_tired = False
        self._set("focus")
        self.focus_total = self.focus_left = mins * 60
        self.progress_t.start(1000)
        self.focus_t.start(mins * 60 * 1000)

    def finish_focus(self):
        self.focusing = False
        self.progress_t.stop()
        self.rewards += 1
        self.update_size()
        self._sync_data()
        self._set("idle")
        elapsed_mins = self.focus_total // 60
        self.todo.add_focus_mins(elapsed_mins)

    def _update_progress(self):
        self.focus_left -= 1
        if self.focus_left <= 0: self.progress_t.stop()
        self.update()

    def _on_encourage(self):
        self.bubble.popup(lang_mgr.t("encourage"), self._bub_pos())

    def _on_focus_request(self, tid, ttxt):
        mins, ok = QInputDialog.getItem(self, lang_mgr.t("focus_title"), lang_mgr.t("focus_select", task=ttxt),
                                        [str(m) for m in DURATIONS], 0, False)
        if ok: self._pending_task_id = tid; self.start_focus(ttxt, int(mins))

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self._on_pet(e.position().toPoint()):
            self.press = e.globalPosition().toPoint()
            self.drag_off = self.press - self.frameGeometry().topLeft()
            e.accept()

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.MouseButton.LeftButton:
            self.dragging = True
            self.move(e.globalPosition().toPoint() - self.drag_off)
            self.todo.move(self.x() - 250, self.y() + 20)
        else:
            on = self._on_pet(e.position().toPoint())
            if on and self.state == "idle":
                self._set("hover")
            elif not on and self.state == "hover":
                self._set("idle")

    def mouseReleaseEvent(self, e):
        if self.dragging:
            self.dragging = False;
            self._set("idle")
        elif self._on_pet(e.position().toPoint()):
            if self.state == "tired":
                self.is_tired = False
            self._set("click")

    def mouseDoubleClickEvent(self, e):
        if self._on_pet(e.position().toPoint()):
            self._set("dblclick")
            self.bubble.popup(lang_mgr.t(random.choice(BUBBLES_KEYS)), self._bub_pos())

    def _bub_pos(self):
        g, r = self.frameGeometry(), self._pet_rect()
        return QPoint(g.x() + r.x() + self.ox + (PET_SIZE - self.bubble.width()) // 2,
                      g.y() + r.y() + self.oy - self.bubble.height() - 5)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape: QApplication.quit()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    pet = DesktopPet()
    pet.show()
    sys.exit(app.exec())