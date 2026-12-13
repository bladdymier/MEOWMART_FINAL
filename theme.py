"""Colors and the Qt stylesheet. Same teal and peach palette as the web version."""
from string import Template

PALETTE = dict(bg="#0b1d19", card="#14302a", card2="#1a3b34", line="#2a5045", ink="#eaf7f2",
               mute="#92b8ac", acc="#2dd4a3", peach="#ffb38a", warn="#f5b942", bad="#f0645a")

STYLESHEET = Template("""
QWidget{background-color:$bg;color:$ink;font-family:"Trebuchet MS","Segoe UI","Noto Sans",sans-serif;font-size:14px}
QLabel{background:transparent}
QLabel#h1{font-size:26px;font-weight:800}
QLabel#brand{color:$acc;font-size:20px;font-weight:800;padding:0 16px}
QLabel#who{color:$peach;font-weight:600;padding-right:8px}
QLabel#mute{color:$mute}
QLabel#price{color:$peach;font-size:18px;font-weight:800}
QLabel#statValue{color:$acc;font-size:26px;font-weight:800}
QLabel#note{color:$peach}
QLabel#error{color:$bad}
QFrame#card,QFrame#stat{background-color:$card;border:1px solid $line;border-radius:14px}
QFrame#card QLabel,QFrame#stat QLabel{background:transparent}
QFrame#stat{border-top:3px solid $acc}
QFrame#danger{background-color:$card;border:1px solid $bad;border-radius:14px}
QFrame#card:hover[clickable="true"]{border-color:$acc}
QPushButton{background-color:$acc;color:#04251c;border:0;border-radius:16px;padding:8px 18px;font-weight:700}
QPushButton:hover{background-color:#4be3b6}
QPushButton:pressed{background-color:#1a9b78;padding-top:10px;padding-bottom:6px}
QPushButton:disabled{background-color:$line;color:#6f948a}
QPushButton#ghost,QPushButton#chip{background:transparent;border:1px solid $line;color:$ink}
QPushButton#ghost:hover,QPushButton#chip:hover{border-color:$acc;color:$acc}
QPushButton#chip:checked{background-color:$acc;color:#04251c;border-color:$acc}
QPushButton#danger{background-color:$bad;color:#ffffff}
QPushButton#danger:hover{background-color:#f47e75}
QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox,QTextEdit,QPlainTextEdit{background-color:$bg;border:1px solid $line;border-radius:10px;padding:7px 10px;selection-background-color:$acc;selection-color:#04251c}
QLineEdit:focus,QComboBox:focus,QSpinBox:focus,QDoubleSpinBox:focus,QTextEdit:focus{border-color:$acc}
QComboBox QAbstractItemView{background-color:$card;selection-background-color:$acc;selection-color:#04251c;border:1px solid $line}
QComboBox::drop-down{border:0;width:22px}
QTableWidget{background-color:$card;alternate-background-color:$card2;border:1px solid $line;border-radius:12px;gridline-color:$line;outline:0}
QTableWidget::item{padding:6px 10px}
QTableWidget::item:hover{background-color:rgba(45,212,163,.12)}
QTableWidget::item:selected{background-color:#1f6a58;color:$ink}
QHeaderView::section{background-color:#10342c;color:$peach;font-weight:700;padding:9px 10px;border:0;border-bottom:1px solid $line}
QTabWidget::pane{border:0}
QTabBar{background:transparent}
QTabBar::tab{background:transparent;color:$mute;padding:8px 16px;margin:6px 2px;border-radius:15px}
QTabBar::tab:hover{color:$ink;background-color:rgba(45,212,163,.12)}
QTabBar::tab:selected{background-color:$acc;color:#04251c;font-weight:700}
QScrollArea{border:0;background:transparent}
QScrollBar:vertical{background:$bg;width:12px;margin:0}
QScrollBar::handle:vertical{background:$line;border-radius:6px;min-height:30px}
QScrollBar::add-line,QScrollBar::sub-line{height:0;width:0}
QStatusBar{background-color:#10342c;color:$peach;border-top:1px solid $line}
QListWidget{background-color:$bg;border:1px solid $line;border-radius:10px}
QListWidget::item:selected{background-color:#1f6a58}
QMessageBox,QDialog{background-color:$bg}
QToolTip{background-color:$card;color:$ink;border:1px solid $line}
""").substitute(PALETTE)
