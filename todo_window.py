import os
import json
from PyQt6.QtCore import Qt, QTimer, QFileSystemWatcher, pyqtSignal
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QApplication, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QHBoxLayout, QScrollArea, QFrame, QComboBox,
    QSizePolicy, QMessageBox
)
from PyQt6.QtGui import QPainter, QColor, QFont, QLinearGradient

DATA_FILE = os.path.join(os.path.dirname(__file__), "data/todo_data.json")
LANG_FILE = os.path.join(os.path.dirname(__file__), "lang.json")

I18N = {
    "zh": {
        "title": "待办清单",
        "input_placeholder": "输入专注事项...",
        "empty_text": "还没有任务哦\n来添加今天的专注事项吧！",
        "today_tasks": "今日任务",
        "done": "完成",
        "remaining": "剩余",
        "工作": "工作",
        "学习": "学习",
        "生活": "生活",
        "ddl_ask": "今日是否还有DDL？",
        "ddl_yes": "是",
        "ddl_no": "否",
        "ddl_rest": "辛苦了！好好休息吧！"
    },
    "en": {
        "title": "Todo List",
        "input_placeholder": "Enter focus task...",
        "empty_text": "No tasks yet\nAdd your focus task!",
        "today_tasks": "Today's Tasks",
        "done": "Done",
        "remaining": "Left",
        "工作": "Work",
        "学习": "Study",
        "生活": "Life",
        "ddl_ask": "Any more DDL today?",
        "ddl_yes": "Yes",
        "ddl_no": "No",
        "ddl_rest": "Great job! Take a good rest!"
    },
    "ja": {
        "title": "やることリスト",
        "input_placeholder": "タスクを入力...",
        "empty_text": "タスクがありません\nタスクを追加しましょう！",
        "today_tasks": "今日のタスク",
        "done": "完了",
        "remaining": "残り",
        "工作": "仕事",
        "学习": "勉強",
        "生活": "生活",
        "ddl_ask": "今日の締め切りはまだありますか？",
        "ddl_yes": "はい",
        "ddl_no": "いいえ",
        "ddl_rest": "お疲れ様！ゆっくり休んでね！"
    },
    "ko": {
        "title": "할 일 목록",
        "input_placeholder": "집중 태스크 입력...",
        "empty_text": "할 일이 없어요\n추가해 주세요!",
        "today_tasks": "오늘 할 일",
        "done": "완료",
        "remaining": "남음",
        "工作": "업무",
        "学习": "공부",
        "生活": "생활",
        "ddl_ask": "오늘 마감할 일이 아직 있나요?",
        "ddl_yes": "예",
        "ddl_no": "아니요",
        "ddl_rest": "수고하셨어요! 푹 쉬세요!"
    }
}

class TodoLang:
    def __init__(self):
        self.current_lang = "zh"
        self.watcher = QFileSystemWatcher()
        if os.path.exists(LANG_FILE):
            self.watcher.addPath(LANG_FILE)
        self.watcher.fileChanged.connect(self._reload)
        self._reload()

    def _reload(self):
        try:
            if os.path.exists(LANG_FILE):
                with open(LANG_FILE, "r", encoding="utf-8") as f:
                    self.current_lang = json.load(f).get("lang", "zh")
        except:
            self.current_lang = "zh"

    def t(self, key):
        return I18N.get(self.current_lang, I18N["zh"]).get(key, key)

todo_lang = TodoLang()

C = {
    "bg": "#fffaf5", "bg_hdr": "#fff0e0", "bg_prog": "#ffe8cc",
    "bg_time": "#fff0e0", "bg_done": "#fff8f0",
    "border": "#ffd4a8", "border_i": "#ffe8cc",
    "accent": "#f07020", "accent2": "#d85e10", "icon": "#f5923a",
    "t_title": "#c45a10", "t_body": "#7a3a10", "t_done": "#ffb87a",
    "t_muted": "#ffb060", "t_time": "#d86010",
    "tag_工作": ("#fff0e0", "#c45a10"),
    "tag_学习": ("#fef9e0", "#a07a10"),
    "tag_生活": ("#e8f5e9", "#4a8c5c"),
}

def load():
    try:
        os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
        return json.load(open(DATA_FILE, encoding="utf-8")) if os.path.exists(DATA_FILE) else []
    except Exception:
        return []

def save(data):
    json.dump(data, open(DATA_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

class ProgressBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(4)
        self.ratio = 0.0

    def set_ratio(self, v):
        self.ratio = max(0.0, min(1.0, v))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(C["bg_prog"]))
        p.drawRoundedRect(0, 0, self.width(), 4, 2, 2)
        if self.ratio > 0:
            g = QLinearGradient(0, 0, self.width() * self.ratio, 0)
            g.setColorAt(0, QColor("#ffb870"))
            g.setColorAt(1, QColor(C["accent"]))
            p.setBrush(g)
            p.drawRoundedRect(0, 0, int(self.width() * self.ratio), 4, 2, 2)

class TodoItem(QWidget):
    toggled = pyqtSignal(str)
    deleted = pyqtSignal(str)

    def __init__(self, data):
        super().__init__()
        self.item_id = data["id"]
        self.done = data.get("done", False)
        self.setFixedHeight(42)

        row = QHBoxLayout(self)
        row.setContentsMargins(11, 0, 11, 0)
        row.setSpacing(8)

        self.chk = QPushButton()
        self.chk.setFixedSize(18, 18)
        self.chk.setCursor(Qt.CursorShape.PointingHandCursor)
        self.chk.clicked.connect(lambda: self.toggled.emit(self.item_id))
        row.addWidget(self.chk)

        self.lbl = QLabel(data["text"])
        self.lbl.setFont(QFont("Nunito", 11))
        self.lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        row.addWidget(self.lbl)

        raw_tag = data.get("tag", "工作")
        tag_text = todo_lang.t(raw_tag)
        bg, fg = C.get("tag_" + raw_tag, C["tag_工作"])

        tag = QLabel(tag_text)
        tag.setFont(QFont("Nunito", 9, QFont.Weight.Bold))
        tag.setFixedHeight(18)
        tag.setStyleSheet(f"background:{bg}; color:{fg}; border-radius:9px; padding:0 7px;")
        row.addWidget(tag)

        self.del_btn = QPushButton("✕")
        self.del_btn.setFixedSize(18, 18)
        self.del_btn.setFont(QFont("Nunito", 8))
        self.del_btn.setVisible(False)
        self.del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.del_btn.setStyleSheet("QPushButton { background:transparent; border:none; border-radius:4px;" f"color:{C['t_done']}; }}" f"QPushButton:hover {{ background:{C['bg_prog']}; }}")
        self.del_btn.clicked.connect(lambda: self.deleted.emit(self.item_id))
        row.addWidget(self.del_btn)
        self._restyle()

    def _restyle(self):
        if self.done:
            self.setStyleSheet(f"TodoItem {{ background:{C['bg_done']}; border:1px solid {C['border_i']};" "border-radius:11px; }")
            self.chk.setStyleSheet(f"QPushButton {{ background:{C['accent']}; border:2px solid {C['accent']};" "border-radius:6px; color:white; font-size:10px; font-weight:700; }")
            self.chk.setText("✓")
            self.lbl.setStyleSheet(f"color:{C['t_done']}; text-decoration:line-through; background:transparent;")
        else:
            self.setStyleSheet(f"TodoItem {{ background:white; border:1px solid {C['border_i']};" "border-radius:11px; }")
            self.chk.setStyleSheet("QPushButton { background:white; border:2px solid #ffb070; border-radius:6px; }" f"QPushButton:hover {{ border-color:{C['accent']}; }}")
            self.chk.setText("")
            self.lbl.setStyleSheet(f"color:{C['t_body']}; text-decoration:none; background:transparent;")

    def enterEvent(self, e): self.del_btn.setVisible(True)
    def leaveEvent(self, e): self.del_btn.setVisible(False)

class TodoWindow(QWidget):
    pet_encourage = pyqtSignal()
    request_focus = pyqtSignal(str, str)
    fatigue_warning = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.todos = load()
        self._drag = None
        self.session_focus_mins = 0
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedWidth(290)
        self._build()
        self._refresh()
        self.ddl_shown = False

        t = QTimer(self)
        t.timeout.connect(self._tick)
        t.start(10000)

        self.lang_timer = QTimer(self)
        self.lang_timer.timeout.connect(self.update_all_text)
        self.lang_timer.start(500)

        self.check_timer = QTimer(self)
        self.check_timer.timeout.connect(self.check_all_done)
        self.check_timer.start(1000)

        self._tick()

    def update_all_text(self):
        self.title_label.setText(todo_lang.t("title"))
        self.inp.setPlaceholderText(todo_lang.t("input_placeholder"))
        self.empty.setText(todo_lang.t("empty_text"))
        self.refresh_tag_combobox()
        self._refresh()

    def refresh_tag_combobox(self):
        self.combo.clear()
        tags = ["工作", "学习", "生活"]
        for t in tags:
            self.combo.addItem(todo_lang.t(t), t)

    def check_all_done(self):
        if not self.todos:
            self.ddl_shown = False
            return
        total = len(self.todos)
        done = sum(1 for t in self.todos if t.get("done"))
        if total == done and not self.ddl_shown:
            self.ddl_shown = True
            self.show_ddl_dialog()

    def show_ddl_dialog(self):
        msg = QMessageBox(self)
        msg.setWindowTitle(todo_lang.t("title"))
        msg.setText(todo_lang.t("ddl_ask"))
        btn_yes = msg.addButton(todo_lang.t("ddl_yes"), QMessageBox.ButtonRole.YesRole)
        btn_no = msg.addButton(todo_lang.t("ddl_no"), QMessageBox.ButtonRole.NoRole)
        msg.exec()

        if msg.clickedButton() == btn_no:
            QMessageBox.information(self, todo_lang.t("title"), todo_lang.t("ddl_rest"))

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        box = QFrame()
        box.setObjectName("box")
        box.setStyleSheet(f"QFrame#box {{ background:{C['bg']}; border:1.5px solid {C['border']};" "border-radius:20px; }}")
        outer.addWidget(box)
        ml = QVBoxLayout(box)
        ml.setContentsMargins(0, 0, 0, 0)
        ml.setSpacing(0)
        ml.addWidget(self._mk_header())
        ml.addLayout(self._mk_body())
        ml.addWidget(self._mk_progress())
        ml.addWidget(self._mk_footer())

    def _mk_header(self):
        hdr = QFrame()
        hdr.setObjectName("hdr")
        hdr.setFixedHeight(48)
        hdr.setStyleSheet(f"QFrame#hdr {{ background:{C['bg_hdr']}; border-top-left-radius:19px;" f"border-top-right-radius:19px; border-bottom:1px solid {C['border']}; }}")
        hl = QHBoxLayout(hdr)
        hl.setContentsMargins(14, 0, 14, 0)
        hl.setSpacing(8)
        ico = QLabel("📋")
        ico.setFixedSize(28, 28)
        ico.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ico.setStyleSheet(f"background:{C['icon']}; border-radius:8px; font-size:13px;")
        hl.addWidget(ico)
        self.title_label = QLabel(todo_lang.t("title"))
        self.title_label.setFont(QFont("Nunito", 12, QFont.Weight.Bold))
        self.title_label.setStyleSheet(f"color:{C['t_title']}; background:transparent;")
        hl.addWidget(self.title_label)
        hl.addStretch()
        mb = QPushButton("—")
        mb.setFixedSize(20, 20)
        mb.setCursor(Qt.CursorShape.PointingHandCursor)
        mb.setStyleSheet(f"QPushButton {{ background:{C['bg_prog']}; color:{C['t_muted']};" "border:none; border-radius:10px; }}" f"QPushButton:hover {{ background:{C['border']}; }}")
        mb.clicked.connect(self.showMinimized)
        hl.addWidget(mb)
        return hdr

    def _mk_body(self):
        bl = QVBoxLayout()
        bl.setContentsMargins(14, 14, 14, 10)
        bl.setSpacing(10)
        ir = QHBoxLayout()
        ir.setSpacing(8)
        self.inp = QLineEdit()
        self.inp.setPlaceholderText(todo_lang.t("input_placeholder"))
        self.inp.setFixedHeight(34)
        self.inp.setFont(QFont("Nunito", 11))
        self.inp.setStyleSheet(f"QLineEdit {{ background:white; border:1.5px solid {C['border']};" f"border-radius:10px; padding:0 12px; color:{C['t_body']}; }}" f"QLineEdit:focus {{ border-color:{C['accent']}; }}")
        self.inp.returnPressed.connect(self._add)
        ir.addWidget(self.inp)
        self.combo = QComboBox()
        self.combo.setFixedSize(60, 34)
        self.combo.setFont(QFont("Nunito", 10))
        self.combo.setStyleSheet(f"QComboBox {{ background:{C['bg_prog']}; border:1.5px solid {C['border']};" f"border-radius:10px; padding:0 6px; color:{C['t_title']}; font-weight:700; }}" "QComboBox::drop-down { border:none; width:0px; }")
        ir.addWidget(self.combo)
        self.refresh_tag_combobox()
        ab = QPushButton("+")
        ab.setFixedSize(34, 34)
        ab.setFont(QFont("Nunito", 16, QFont.Weight.Bold))
        ab.setCursor(Qt.CursorShape.PointingHandCursor)
        ab.setStyleSheet(f"QPushButton {{ background:{C['accent']}; color:white; border:none;" "border-radius:10px; font-size:18px; }}" f"QPushButton:hover {{ background:{C['accent2']}; }}")
        ab.clicked.connect(self._add)
        ir.addWidget(ab)
        bl.addLayout(ir)
        self.sec = QLabel()
        self.sec.setFont(QFont("Nunito", 9, QFont.Weight.Bold))
        self.sec.setStyleSheet(f"color:{C['t_muted']}; background:transparent;")
        bl.addWidget(self.sec)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet("QScrollArea { background:transparent; }")
        self.lc = QWidget()
        self.lc.setStyleSheet("background:transparent;")
        self.ll = QVBoxLayout(self.lc)
        self.ll.setContentsMargins(0, 0, 0, 0)
        self.ll.setSpacing(6)
        self.ll.addStretch()
        self.scroll.setWidget(self.lc)
        self.scroll.setMinimumHeight(80)
        self.scroll.setMaximumHeight(300)
        bl.addWidget(self.scroll)
        self.empty = QLabel(todo_lang.t("empty_text"))
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setFont(QFont("Nunito", 10))
        self.empty.setStyleSheet(f"color:{C['t_done']}; background:transparent;")
        self.empty.setVisible(False)
        bl.addWidget(self.empty)
        return bl

    def _mk_progress(self):
        pw = QWidget()
        pw.setFixedHeight(12)
        pw.setStyleSheet("background:transparent;")
        pl = QVBoxLayout(pw)
        pl.setContentsMargins(14, 4, 14, 4)
        self.prog = ProgressBar()
        pl.addWidget(self.prog)
        return pw

    def _mk_footer(self):
        ft = QFrame()
        ft.setObjectName("ft")
        ft.setFixedHeight(38)
        ft.setStyleSheet(f"QFrame#ft {{ background:transparent; border-top:1px solid {C['border_i']};" "border-bottom-left-radius:19px; border-bottom-right-radius:19px; }}")
        fl = QHBoxLayout(ft)
        fl.setContentsMargins(14, 0, 14, 0)
        self.cnt = QLabel()
        self.cnt.setFont(QFont("Nunito", 10))
        self.cnt.setStyleSheet(f"color:{C['t_muted']}; background:transparent;")
        fl.addWidget(self.cnt)
        fl.addStretch()
        self.clk = QLabel()
        self.clk.setFont(QFont("Nunito", 10, QFont.Weight.Bold))
        self.clk.setStyleSheet(f"color:{C['t_time']}; background:{C['bg_time']};" "border-radius:10px; padding:2px 10px;")
        fl.addWidget(self.clk)
        return ft

    def _refresh(self):
        while self.ll.count() > 1:
            w = self.ll.takeAt(0).widget()
            if w: w.deleteLater()
        total = len(self.todos)
        done = sum(1 for t in self.todos if t.get("done"))
        self.empty.setVisible(total == 0)
        self.scroll.setVisible(total > 0)
        for t in self.todos:
            w = TodoItem(t)
            w.toggled.connect(self._toggle)
            w.deleted.connect(self._delete)
            self.ll.insertWidget(self.ll.count() - 1, w)
        today = todo_lang.t("today_tasks")
        done_txt = todo_lang.t("done")
        rem_txt = todo_lang.t("remaining")
        self.sec.setText(f"{today} · {done}/{total}")
        self.cnt.setText(f"{done_txt} {done} · {rem_txt} {total - done}")
        self.prog.set_ratio(done / total if total else 0)
        self.adjustSize()

    def _add(self):
        text = self.inp.text().strip()
        if not text: return
        raw_tag = self.combo.currentData()
        self.todos.insert(0, {"id": str(datetime.now().timestamp()), "text": text, "tag": raw_tag, "done": False, "created": datetime.now().isoformat()})
        save(self.todos)
        self.inp.clear()
        self.ddl_shown = False
        self._refresh()
        self.pet_encourage.emit()

    def _toggle(self, id_):
        for t in self.todos:
            if t["id"] == id_:
                self.request_focus.emit(id_, t["text"])
                break

    def complete_task(self, id_):
        for t in self.todos:
            if t["id"] == id_:
                t["done"] = True
                break
        save(self.todos)
        self._refresh()
        self.pet_encourage.emit()

    def _delete(self, id_):
        self.todos = [t for t in self.todos if t["id"] != id_]
        save(self.todos)
        self.ddl_shown = False
        self._refresh()

    def add_focus_mins(self, mins):
        self.session_focus_mins += mins
        total = self.session_focus_mins
        if total < 60:
            self.pet_encourage.emit()
        elif total < 90:
            self.fatigue_warning.emit()
        else:
            self.fatigue_warning.emit()

    def _tick(self):
        self.clk.setText(datetime.now().strftime("%H:%M"))

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._drag and e.buttons() == Qt.MouseButton.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, e):
        self._drag = None

if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    app.setFont(QFont("Nunito", 10))
    w = TodoWindow()
    w.move(200, 200)
    w.show()
    sys.exit(app.exec())