import sys
import os
import json
import pandas as pd
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QSpinBox, QGroupBox,
    QFrame, QTabWidget, QTextEdit, QFileDialog, QMessageBox, QTableView,
    QDialog, QProgressBar
)
from PyQt5.QtGui import QFont, QColor, QPainter, QPen, QBrush, QPixmap
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QPointF, QObject, QAbstractTableModel, QVariant, QTimer
from collections import Counter
import re
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle  # adicionado
import logging
import nltk
from wordcloud import WordCloud
from nltk.corpus import stopwords


try:
    nltk.download('stopwords', quiet=True)
except:
    pass

try:
    from main import RedditDataProcessor
except ImportError:
    raise ImportError("Não foi possível importar RedditDataProcessor do main.py")

logger = logging.getLogger("NEXPOL_GUI")
logger.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')

COLOR_BACKGROUND = "#0a0a0a"        # Preto quase puro - fundo principal
COLOR_PANEL = "#1a1a1a"             # Preto escuro - painéis
COLOR_PRIMARY = "#ffffff"           # Branco - texto principal e elementos
COLOR_SECONDARY = "#666666"         # Cinza médio - texto secundário
COLOR_ACCENT = "#404040"            # Cinza escuro - bordas e separadores
COLOR_CARD_BG = "#1a1a1a"           # Preto escuro - fundo dos cards
COLOR_CARD_BORDER = "#333333"       # Cinza escuro - borda dos cards
COLOR_POSITIVE = "#00E676"          # Verde vívido
COLOR_NEGATIVE = "#FF5252"          # Vermelho vívido
COLOR_NEUTRAL = "#FFC107"           # Amarelo/âmbar vívido
COLOR_BUTTON_BG = "#2a2a2a"         # Cinza escuro - botões
COLOR_BUTTON_HOVER = "#3a3a3a"      # Cinza médio - hover botões
COLOR_PROGRESS = "#ffffff"          # Branco - barra de progresso

# PALETA DE CORES - TEMA CLARO (versões vivas)
COLOR_BACKGROUND_LIGHT = "#ffffff"      # Branco - fundo principal
COLOR_PANEL_LIGHT = "#f5f5f5"           # Cinza muito claro - painéis
COLOR_PRIMARY_LIGHT = "#333333"         # Preto - texto principal e elementos
COLOR_SECONDARY_LIGHT = "#666666"       # Cinza médio - texto secundário
COLOR_ACCENT_LIGHT = "#dddddd"          # Cinza claro - bordas e separadores
COLOR_CARD_BG_LIGHT = "#f5f5f5"         # Cinza muito claro - fundo dos cards
COLOR_CARD_BORDER_LIGHT = "#cccccc"     # Cinza claro - borda dos cards
COLOR_POSITIVE_LIGHT = "#00C853"
COLOR_NEGATIVE_LIGHT = "#FF1744"
COLOR_NEUTRAL_LIGHT = "#FFB300"

# Novas constantes ausentes (tema claro) — adicionadas para evitar NameError
COLOR_BUTTON_BG_LIGHT = "#e8e8e8"
COLOR_BUTTON_HOVER_LIGHT = "#dddddd"
COLOR_PROGRESS_LIGHT = "#333333"

FONT_FAMILY = "Segoe UI"


# --- LGPD: SQLite user storage (secure) ---
import sqlite3, hashlib
DB_PATH = os.path.join(os.path.dirname(__file__), 'usuarios.db')

def inicializar_banco():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def hash_senha(senha: str) -> str:
    return hashlib.sha256(senha.encode('utf-8')).hexdigest()

def cadastrar_usuario(username: str, senha: str) -> bool:
    inicializar_banco()
    senha_hash = hash_senha(senha)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute('INSERT INTO usuarios (username, password_hash) VALUES (?, ?)', (username, senha_hash))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def autenticar_usuario(username: str, senha: str) -> bool:
    inicializar_banco()
    senha_hash = hash_senha(senha)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT password_hash FROM usuarios WHERE username = ?', (username,))
    row = cursor.fetchone()
    conn.close()
    if row and row[0] == senha_hash:
        return True
    return False
# --- end LGPD ---
class AuthWindow(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Acesso NEXPOL')
        self.setFixedSize(380, 480)
        self.layout = QVBoxLayout(self)
        self.accepted_auth = False
        self.dark_mode = True
        self.show_login()
        self.apply_theme()

    def apply_theme(self):
        if self.dark_mode:
        # Cores do tema escuro
            bg_color = COLOR_BACKGROUND
            panel_color = COLOR_PANEL
            primary_color = COLOR_PRIMARY
            secondary_color = COLOR_SECONDARY
            accent_color = COLOR_ACCENT
            button_bg = COLOR_BUTTON_BG
            button_hover = COLOR_BUTTON_HOVER
            card_bg = COLOR_CARD_BG
            card_border = COLOR_CARD_BORDER
            progress_color = COLOR_PROGRESS
        else:
            # Cores do tema claro
            bg_color = COLOR_BACKGROUND_LIGHT
            panel_color = COLOR_PANEL_LIGHT
            primary_color = COLOR_PRIMARY_LIGHT
            secondary_color = COLOR_SECONDARY_LIGHT
            accent_color = COLOR_ACCENT_LIGHT
            button_bg = COLOR_BUTTON_BG_LIGHT
            button_hover = COLOR_BUTTON_HOVER_LIGHT
            card_bg = COLOR_CARD_BG_LIGHT
            card_border = COLOR_CARD_BORDER_LIGHT
            progress_color = COLOR_PROGRESS_LIGHT

        self.setStyleSheet(f"""
            QDialog {{
                background-color: {bg_color};
                border: none;
                border-radius: 15px;
            }}
            QLabel {{
                color: {primary_color};
                font-family: '{FONT_FAMILY}';
            }}
            QLineEdit {{
                border: 1px solid {accent_color};
                border-radius: 8px;
                padding: 10px;
                background-color: {panel_color};
                color: {primary_color};
                font-size: 14px;
                selection-background-color: {accent_color};
                font-family: '{FONT_FAMILY}';
            }}
            QLineEdit:focus {{
                border: 2px solid {primary_color};
                background-color: {panel_color};
            }}
            QPushButton {{
                background-color: {button_bg};
                color: {primary_color};
                border-radius: 10px;
                padding: 12px;
                font-weight: bold;
                font-size: 15px;
                font-family: '{FONT_FAMILY}';
                border: 1px solid {accent_color};
            }}
            QPushButton:hover {{
                background-color: {button_hover};
                border: 1px solid {primary_color};
            }}
            QPushButton:pressed {{
                background-color: {accent_color};
            }}
        """)

    def load_users(self):
        # Backward-compatibility: migrate users.json to SQLite on first run
        users_file = os.path.join(os.path.dirname(__file__), 'users.json')
        if os.path.exists(users_file):
            try:
                with open(users_file, 'r', encoding='utf-8') as f:
                    old = json.load(f)
                for username, data in old.items():
                    pwd = data.get('password') if isinstance(data, dict) else None
                    if pwd:
                        cadastrar_usuario(username, pwd)
                # keep the file for audit; do not delete automatically
            except Exception:
                pass
        return {}

    def clear(self):
        for i in reversed(range(self.layout.count())):
            widget = self.layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

    def show_logo(self):
        logo_label = QLabel()
        logo_path = os.path.join(os.path.dirname(__file__), 'logo.png')
        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path)
            pixmap = pixmap.scaledToWidth(180, Qt.SmoothTransformation)
            logo_label.setPixmap(pixmap)
            logo_label.setAlignment(Qt.AlignCenter)
        else:
            logo_label.setText('NEXPOL')
            logo_label.setFont(QFont(FONT_FAMILY, 24, QFont.Bold))
            color = COLOR_PRIMARY if self.dark_mode else COLOR_PRIMARY_LIGHT
            logo_label.setStyleSheet(f"color: {color};")
            logo_label.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(logo_label)

    def show_login(self):
        self.clear()
        self.show_logo()

        label = QLabel('Login')
        label.setFont(QFont(FONT_FAMILY, 24, QFont.Bold))
        label.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(label)

        self.user = QLineEdit()
        self.user.setPlaceholderText('nome.sobrenome')
        self.layout.addWidget(self.user)

        self.pwd = QLineEdit()
        self.pwd.setEchoMode(QLineEdit.Password)
        self.pwd.setPlaceholderText('senha (mínimo 6 caracteres)')
        self.layout.addWidget(self.pwd)

        btn_login = QPushButton('Entrar')
        btn_login.clicked.connect(self.login)
        self.layout.addWidget(btn_login)

        btn_reg = QPushButton('Cadastrar')
        btn_reg.clicked.connect(self.show_register)
        self.layout.addWidget(btn_reg)

    def show_register(self):
        self.clear()
        self.show_logo()
        label = QLabel('Cadastro')
        label.setFont(QFont(FONT_FAMILY, 24, QFont.Bold))
        label.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(label)

        self.user = QLineEdit()
        self.user.setPlaceholderText('nome.sobrenome')
        self.layout.addWidget(self.user)

        self.pwd = QLineEdit()
        self.pwd.setEchoMode(QLineEdit.Password)
        self.pwd.setPlaceholderText('senha (mínimo 6 caracteres)')
        self.layout.addWidget(self.pwd)

        btn_reg = QPushButton('Registrar')
        btn_reg.clicked.connect(self.register)
        self.layout.addWidget(btn_reg)

        btn_back = QPushButton('Voltar')
        btn_back.clicked.connect(self.show_login)
        self.layout.addWidget(btn_back)

    def login(self):
        user = self.user.text().strip()
        pwd = self.pwd.text().strip()

        if not user or not pwd:
            QMessageBox.warning(self, 'Erro', 'Por favor, preencha todos os campos.')
            return
            
        if len(pwd) < 6:
            QMessageBox.warning(self, 'Erro', 'A senha deve ter no mínimo 6 caracteres.')
            return

        try:
            if autenticar_usuario(user, pwd):
                self.accepted_auth = True
                self.accept()
            else:
                QMessageBox.critical(self, 'Erro', 'Usuário ou senha inválidos')
        except Exception as e:
            QMessageBox.critical(self, 'Erro', f'Erro ao autenticar: {e}')

    def register(self):
        user = self.user.text().strip()
        pwd = self.pwd.text().strip()

        if not user or not pwd:
            QMessageBox.critical(self, 'Erro', 'Por favor, preencha todos os campos.')
            return

        if len(pwd) < 6:
            QMessageBox.critical(self, 'Erro', 'A senha deve ter no mínimo 6 caracteres.')
            return

        if '.' not in user:
            QMessageBox.critical(self, 'Erro', 'Formato: nome.sobrenome')
            return

        try:
            success = cadastrar_usuario(user, pwd)
            if success:
                QMessageBox.information(self, 'Sucesso', 'Cadastro realizado!')
                self.show_login()
            else:
                QMessageBox.critical(self, 'Erro', 'Usuário já existe')
        except Exception as e:
            QMessageBox.critical(self, 'Erro', f'Falha ao cadastrar: {e}')

def save_users(self, users):
        users_file = os.path.join(os.path.dirname(__file__), 'users.json')
        with open(users_file, 'w', encoding='utf-8') as f:
            json.dump(users, f, ensure_ascii=False, indent=2)

class LogHandler(QObject, logging.Handler):
    log_signal = pyqtSignal(str)

    def __init__(self, widget):
        QObject.__init__(self)
        logging.Handler.__init__(self)
        self.widget = widget
        self.log_signal.connect(self.append_log)

    def emit(self, record):
        msg = self.format(record)
        self.log_signal.emit(msg)

    def append_log(self, msg):
        self.widget.append(msg)
        self.widget.verticalScrollBar().setValue(self.widget.verticalScrollBar().maximum())

class PandasModel(QAbstractTableModel):
    def __init__(self, df=pd.DataFrame(), parent=None):
        super().__init__(parent)
        self._df = df

    def rowCount(self, parent=None):
        return len(self._df.index)

    def columnCount(self, parent=None):
        return len(self._df.columns) + 1  # +1 para a coluna de ações

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return QVariant()
        
        # Coluna de ações (última coluna)
        if index.column() == self.columnCount() - 1:
            if role == Qt.DisplayRole:
                # Tentar obter a tradução
                main_window = QApplication.instance().activeWindow()
                if hasattr(main_window, 'translations'):
                    current_lang = main_window.lang_combo.currentText()
                    t = main_window.translations.get(current_lang, main_window.translations['Português'])
                    return t.get('copy_url', 'Copiar URL')
                return "Copiar URL"
            return QVariant()
        
        # Colunas normais
        if role == Qt.DisplayRole:
            value = self._df.iloc[index.row(), index.column()]
            return str(value)
        return QVariant()

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            if section == self.columnCount() - 1:
                # Tentar obter a tradução do contexto principal
                main_window = QApplication.instance().activeWindow()
                if hasattr(main_window, 'translations'):
                    current_lang = main_window.lang_combo.currentText()
                    t = main_window.translations.get(current_lang, main_window.translations['Português'])
                    return t.get('actions', 'Ações')
                return "Ações"
            
            # Mapear colunas para chaves de tradução
            column_translations = {
                0: 'id',
                1: 'title', 
                2: 'author',
                3: 'score',
                4: 'date',
                5: 'comments',
                6: 'sentiment'
            }
            
            # Tentar obter a tradução do contexto principal
            main_window = QApplication.instance().activeWindow()
            if hasattr(main_window, 'translations') and section in column_translations:
                current_lang = main_window.lang_combo.currentText()
                t = main_window.translations.get(current_lang, main_window.translations['Português'])
                return t.get(column_translations[section], self._df.columns[section])
            
            return self._df.columns[section]
        
        # Mostrar números das linhas no cabeçalho vertical
        if orientation == Qt.Vertical and role == Qt.DisplayRole:
            return str(section + 1)
            
        return QVariant()

class PieChartCanvas(FigureCanvas):
    def __init__(self, parent=None):
        fig = Figure(figsize=(5, 4), dpi=100)
        self.axes = fig.add_subplot(111)
        super().__init__(fig)
        self.setParent(parent)

        # Interatividade / estado
        self._wedges = []
        self._labels = []
        self._counts = []
        self._colors = []
        self._bg_color = None
        self._text_color = None

        # texto artists armazenados (para não perder ao animar)
        self._label_texts = []    # texts (legend labels returned by pie)
        self._autotexts = []      # autopct texts (percentages)

        self._press = None
        self._last_hover = None
        self._axes_bbox_init = None

        # legend / inset / animation state
        self._legend_artists = []
        self._inset_ax = None
        self._anim_timer = QTimer()
        self._anim_timer.setInterval(16)  # ~60fps
        self._anim_index = None
        self._anim_step = 0
        self._orig_radii = {}

        # Eventos
        self.mpl_connect("scroll_event", self.on_scroll)
        self.mpl_connect("button_press_event", self.on_press)
        self.mpl_connect("button_release_event", self.on_release)
        self.mpl_connect("motion_notify_event", self.on_motion)
        self.mpl_connect("figure_leave_event", self.on_leave)
        self.mpl_connect("resize_event", self.on_resize)

        # conectar passo de animação
        self._anim_timer.timeout.connect(self._animation_step)

    def plot_pie(self, data, labels, colors, bg_color, text_color):
        # salvar inputs
        self._counts = list(data)
        self._labels = list(labels)
        self._bg_color = bg_color
        self._text_color = text_color

        # cores dinâmicas por categoria (se houver)
        try:
            main_win = QApplication.instance().activeWindow()
            category = getattr(main_win, 'current_stats', {}) and main_win.current_stats.get('subreddit_category')
        except Exception:
            category = None

        # palette mais limpa por defeito (mantém ordem neutro/positivo/negativo)
        if category == 'politics':
            palette = ['#ef5350', '#ffb74d', '#66bb6a']  # vermelho / âmbar / verde
        elif category == 'technology':
            palette = ['#5c6bc0', '#29b6f6', '#66bb6a']
        else:
            # usar versões levemente mais suaves das constantes
            palette = ['#FFD54F', '#66BB6A', '#EF5350']  # neutro / positivo / negativo

        self._colors = palette

        # limpar legenda anterior
        for a in getattr(self, '_legend_artists', []):
            try:
                a.remove()
            except Exception:
                pass
        self._legend_artists = []

        # limpar textos anteriores
        for t in getattr(self, '_label_texts', []):
            try:
                t.remove()
            except Exception:
                pass
        self._label_texts = []
        for at in getattr(self, '_autotexts', []):
            try:
                at.remove()
            except Exception:
                pass
        self._autotexts = []

        self.axes.clear()
        self.axes.set_aspect('equal', adjustable='box')
        self.figure.set_facecolor(self._bg_color or "#ffffff")
        self.axes.set_facecolor(self._bg_color or "#ffffff")

        total = sum(data)
        if total == 0:
            counts = [1]
            plot_labels = [labels[0] if labels else "Sem dados"]
            autopct = None
        else:
            counts = self._counts
            plot_labels = self._labels
            autopct = '%1.1f%%'

        # afastar rótulos e porcentagens do centro para evitar sobreposição quando a fatia "cresce"
        # labeldistance >1.0 posiciona os rótulos fora do raio; pctdistance controla a distância da %
        wedges, texts, autotexts = self.axes.pie(
            counts,
            labels=plot_labels,
            autopct=autopct,
            startangle=90,
            colors=self._colors,
            labeldistance=1.25,
            pctdistance=0.85,
            textprops={'color': text_color, 'fontsize': 11, 'fontweight': 'bold', 'fontfamily': FONT_FAMILY},
            wedgeprops={'linewidth': 1.2, 'edgecolor': 'white', 'alpha': 0.98}
        )

        # salvar referências e radii originais
        self._wedges = wedges
        self._orig_radii = {}
        for w in wedges:
            try:
                r = getattr(w, 'r', None)
                if r is None:
                    r = 1.0
                self._orig_radii[w] = r
            except Exception:
                self._orig_radii[w] = 1.0

        # salvar textos para manipulação posterior
        self._label_texts = texts
        self._autotexts = autotexts

        # garantir estilos limpos para labels e autotexts
        for tx in self._label_texts:
            try:
                tx.set_fontfamily(FONT_FAMILY)
                tx.set_fontsize(10)
                tx.set_fontweight('bold')
                tx.set_color(text_color)
                tx.set_zorder(7)
            except Exception:
                pass
        for atx in self._autotexts:
            try:
                atx.set_fontfamily(FONT_FAMILY)
                atx.set_fontsize(10)
                atx.set_fontweight('bold')
                atx.set_color(text_color)
                atx.set_zorder(9)
                # garantir visibilidade sobre as fatias
                atx.set_bbox(dict(facecolor='none', edgecolor='none', alpha=0.0))
            except Exception:
                pass

        # título
        try:
            main_win = QApplication.instance().activeWindow()
            t = main_win.translations.get(main_win.lang_combo.currentText(), main_win.translations['Português'])
            title = t.get('sentiment_distribution', 'Distribuição de Sentimentos')
            self.axes.set_title(title, color=text_color, fontsize=14, pad=16, fontfamily=FONT_FAMILY)
        except Exception:
            self.axes.set_title("Distribuição de Sentimentos", color=text_color, fontsize=14, pad=16, fontfamily=FONT_FAMILY)

        # desenhar legenda interna
        self._draw_internal_legend(plot_labels, self._colors, text_color)

        # NOTA: inset removido intencionalmente
        self.draw_idle()

    def _draw_internal_legend(self, labels, colors, text_color):
        # limpar
        for a in getattr(self, '_legend_artists', []):
            try: a.remove()
            except Exception: pass
        self._legend_artists = []

        square_w = 0.04; square_h = 0.04; gap = 0.01; padding_right = 0.02; padding_bottom = 0.02
        start_x = 1.0 - padding_right - square_w
        start_y = padding_bottom

        for i, (label, color) in enumerate(zip(labels, colors)):
            if i > 8: break
            y = start_y + i * (square_h + gap)
            rect = Rectangle((start_x, y), square_w, square_h,
                             transform=self.axes.transAxes, facecolor=color, edgecolor='white', linewidth=0.8, zorder=5)
            self.axes.add_patch(rect); self._legend_artists.append(rect)
            txt = self.axes.text(start_x - 0.01, y + square_h/2.0, str(label),
                                 transform=self.axes.transAxes, ha='right', va='center',
                                 fontsize=9, color=text_color, fontweight='bold', zorder=6)
            self._legend_artists.append(txt)

    def _draw_inset_trend(self):
        # Função removida/convertida em stub para evitar criação de axes adicionais
        # (antes gerava mini-gráfico e causava problemas ao trocar cores/temas).
        # Mantemos o método para compatibilidade, sem efeito colateral.
        return

    def _compute_top_words(self, polarity='positive', n=5):
        """Retorna top n palavras para posts positivos/negativos baseado em sentiment_compound."""
        try:
            main_win = QApplication.instance().activeWindow()
            df = getattr(main_win, 'current_data', None)
            if df is None or df.empty:
                return []
            if 'sentiment_compound' not in df.columns:
                return []

            if polarity=='positive':
                df_f = df[df['sentiment_compound'] > 0.05]
            elif polarity=='negative':
                df_f = df[df['sentiment_compound'] < -0.05]
            else:
                df_f = df

            texts = " ".join(df_f['title'].astype(str).tolist()).lower()
            # tokenize simple
            tokens = re.findall(r"\b[a-záàâãéèêíïóôõöúçñ]+\b", texts, flags=re.IGNORECASE)
            stop = set()
            try:
                stop |= set(stopwords.words('portuguese'))
            except Exception:
                pass
            try:
                stop |= set(stopwords.words('english'))
            except Exception:
                pass
            tokens = [t for t in tokens if t not in stop and len(t)>2]
            cnt = Counter(tokens)
            return [w for w,_ in cnt.most_common(n)]
        except Exception:
            return []

    def _start_hover_animation(self, index):
        # iniciar animação para aumentar raio progressivamente
        self._anim_index = index
        self._anim_step = 0
        if not self._anim_timer.isActive():
            self._anim_timer.start()

    def _stop_hover_animation(self):
        # parar animação e restaurar
        self._anim_index = None
        self._anim_step = 0
        if self._anim_timer.isActive():
            self._anim_timer.stop()
        # restaurar todas as radii e também textos
        for w, r in self._orig_radii.items():
            try:
                w.set_radius(r)
            except Exception:
                pass
        # restaurar autotexts para garantir que porcentagens reapareçam
        for atx in getattr(self, '_autotexts', []):
            try:
                atx.set_visible(True)
                atx.set_color(self._text_color or atx.get_color())
                atx.set_zorder(8)
            except Exception:
                pass

    def _animation_step(self):
        # executar passo da animação (interpola radius)
        try:
            if self._anim_index is None or not self._wedges:
                self._anim_timer.stop()
                return
            target = 1.12  # scale target
            duration_steps = 8
            self._anim_step = min(self._anim_step+1, duration_steps)
            t = self._anim_step / duration_steps
            for i, w in enumerate(self._wedges):
                orig = self._orig_radii.get(w, 1.0)
                if i == self._anim_index:
                    # eased interpolation (smooth)
                    scale = 1.0 + (target-1.0) * (1 - (1-t)**3)
                else:
                    scale = 1.0
                try:
                    w.set_radius(orig * scale)
                    # ajustar zorder para que fatia destaque não cubra o autotext
                    w.set_zorder(5 if i != self._anim_index else 6)
                except Exception:
                    # fallback: change linewidth/alpha
                    try:
                        w.set_linewidth(1.5 + 2.0 * t if i==self._anim_index else 1.5)
                        w.set_alpha(1.0 if i==self._anim_index else 0.6)
                    except Exception:
                        pass
            # garantir autotexts por cima
            for atx in getattr(self, '_autotexts', []):
                try:
                    atx.set_zorder(9)
                except Exception:
                    pass
            self.draw_idle()
            if self._anim_step >= duration_steps:
                # continue running to keep final state until hover ends
                self._anim_step = duration_steps
        except Exception:
            pass

    def on_scroll(self, event):
        if event.inaxes != self.axes:
            return
        fx, fy = self._figure_normalized_cursor(event)
        if fx is None:
            return
        base_scale = 1.18
        step = getattr(event, 'step', None)
        button = getattr(event, 'button', None)
        if step is not None:
            zoom_in = step > 0
        else:
            zoom_in = button in ('up', 'wheel_up')
        scale = 1.0 / base_scale if zoom_in else base_scale
        pos = self.axes.get_position()
        new_w = pos.width * scale
        new_h = pos.height * scale
        relx = (fx - pos.x0) / pos.width if pos.width != 0 else 0.5
        rely = (fy - pos.y0) / pos.height if pos.height != 0 else 0.5
        new_x0 = fx - relx * new_w
        new_y0 = fy - rely * new_h
        min_size = 0.08; max_size = 0.98
        new_w = max(min_size, min(new_w, max_size)); new_h = max(min_size, min(new_h, max_size))
        new_x0 = max(0.0, min(new_x0, 1.0 - new_w)); new_y0 = max(0.0, min(new_y0, 1.0 - new_h))
        self.axes.set_position([new_x0, new_y0, new_w, new_h])
        self.draw_idle()

    def on_press(self, event):
        if event.inaxes != self.axes:
            return
        if getattr(event, "dblclick", False):
            if self._axes_bbox_init:
                x0, y0, w, h = self._axes_bbox_init
                self.axes.set_position([x0, y0, w, h]); self.draw_idle(); return
            else:
                self.axes.set_position([0.1, 0.1, 0.8, 0.8]); self.draw_idle(); return
        if event.button == 1:
            fx, fy = self._figure_normalized_cursor(event)
            if fx is None: return
            bbox = self.axes.get_position()
            self._press = {'fx': fx, 'fy': fy, 'bbox': (bbox.x0, bbox.y0, bbox.width, bbox.height)}

    def on_release(self, event):
        self._press = None

    def on_motion(self, event):
        # pan while dragging
        if self._press is not None:
            fx, fy = self._figure_normalized_cursor(event)
            if fx is None: return
            dx = fx - self._press['fx']; dy = fy - self._press['fy']
            x0, y0, w, h = self._press['bbox']
            new_x0 = max(0.0, min(x0 + dx, 1.0 - w)); new_y0 = max(0.0, min(y0 + dy, 1.0 - h))
            self.axes.set_position([new_x0, new_y0, w, h]); self.draw_idle(); return

        # hover detection & smooth highlight + tooltip with extra info
        if not self._wedges: return
        px = getattr(event, 'x', None); py = getattr(event, 'y', None)
        hovered_index = None
        if px is not None and py is not None:
            for i, wedge in enumerate(self._wedges):
                try:
                    if wedge.contains_point((px, py)):
                        hovered_index = i; break
                except Exception:
                    continue

        if hovered_index == self._last_hover:
            return
        self._last_hover = hovered_index

        # reset baseline
        for j, w in enumerate(self._wedges):
            try:
                w.set_linewidth(1.5); w.set_alpha(1.0); w.set_zorder(4); w.set_edgecolor('white')
            except Exception:
                pass
        # restaurar autotexts cores/visibilidade
        for atx in getattr(self, '_autotexts', []):
            try:
                atx.set_color(self._text_color or atx.get_color())
                atx.set_visible(True)
                atx.set_zorder(8)
            except Exception:
                pass

        if hovered_index is not None:
            # iniciar animação suave para a fatia
            self._start_hover_animation(hovered_index)
            # preparar tooltip com extras: top words e percent
            try:
                main_win = QApplication.instance().activeWindow()
                labels = self._labels
                label = labels[hovered_index] if hovered_index < len(labels) else ""
                count = self._counts[hovered_index] if hovered_index < len(self._counts) else 0
                total = sum(self._counts) if sum(self._counts) != 0 else 1
                pct = 100.0 * count / total
                top_pos = self._compute_top_words('positive', 4)
                top_neg = self._compute_top_words('negative', 4)
                extra = f"\nPos palavras: {', '.join(top_pos)}\nNeg palavras: {', '.join(top_neg)}"
                from PyQt5.QtWidgets import QToolTip
                from PyQt5.QtGui import QCursor
                QToolTip.showText(QCursor.pos(), f"{label}: {pct:.1f}%{extra}")
                QApplication.setOverrideCursor(Qt.PointingHandCursor)
            except Exception:
                pass
        else:
            # parar animação e esconder tooltip
            self._stop_hover_animation()
            try:
                from PyQt5.QtWidgets import QToolTip
                QToolTip.hideText()
                QApplication.restoreOverrideCursor()
            except Exception:
                pass

        self.draw_idle()

    def on_leave(self, event):
        if not self._wedges: return
        self._stop_hover_animation()
        for w in self._wedges:
            try:
                w.set_alpha(1.0); w.set_linewidth(1.5); w.set_edgecolor('white'); w.set_zorder(4)
            except Exception:
                pass
        self._last_hover = None
        try:
            from PyQt5.QtWidgets import QToolTip
            QToolTip.hideText(); QApplication.restoreOverrideCursor()
        except Exception:
            pass
        self.draw_idle()

    def on_resize(self, event):
        try:
            pos = self.axes.get_position()
            self._axes_bbox_init = (pos.x0, pos.y0, pos.width, pos.height)
        except Exception:
            self._axes_bbox_init = None

    def _figure_normalized_cursor(self, event):
        """Retorna (fx, fy) coordenadas normalizadas da figura (0..1).
        Usa event.x, event.y (pixels) e self.figure.bbox para normalizar.
        Retorna (None, None) em falha.
        """
        try:
            bbox = self.figure.bbox
            if bbox is None:
                return None, None
            w = float(bbox.width)
            h = float(bbox.height)
            if w == 0 or h == 0:
                return None, None
            fx = float(getattr(event, 'x', None))
            fy = float(getattr(event, 'y', None))
            if fx is None or fy is None:
                return None, None
            # Normalizar: (0..1)
            return fx / w, fy / h
        except Exception:
            return None, None

class WordCloudCanvas(FigureCanvas):
    def __init__(self, parent=None):
        fig = Figure(figsize=(6, 4), dpi=100)
        self.axes = fig.add_subplot(111)
        super().__init__(fig)
        self.setParent(parent)

    def plot_wordcloud(self, text, bg_color='white', max_words=200):
        self.axes.clear()
        if not text or not text.strip():
            self.axes.text(0.5, 0.5, "Sem dados para gerar nuvem", ha='center', va='center', transform=self.axes.transAxes)
            self.draw()
            return

        # Usar um colormap colorido
        colormap = 'viridis'  # Pode ser também: 'plasma', 'inferno', 'magma', 'rainbow'

        stop = set()
        try:
            stop |= set(stopwords.words('portuguese'))
        except Exception:
            pass
        try:
            stop |= set(stopwords.words('english'))
        except Exception:
            pass

        wc = WordCloud(width=800, height=400, 
                    background_color=bg_color,
                    stopwords=stop,
                    max_words=max_words, 
                    colormap=colormap,
                    collocations=False)
        wc_image = wc.generate(text)
        self.axes.imshow(wc_image, interpolation='bilinear')
        self.axes.axis('off')
        self.figure.set_facecolor(bg_color)
        self.draw()

class MetricCard(QGroupBox):
    def __init__(self, title, main_value, parent=None):
        super().__init__(parent)
        self.setTitle("")
        self.setFixedHeight(130)  # Aumentei a altura para caber o novo texto
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 10, 15, 10)
        layout.setSpacing(5)

        # Título - alinhado no topo
        self.title_label = QLabel(title)
        self.title_label.setFont(QFont(FONT_FAMILY, 11))
        self.title_label.setAlignment(Qt.AlignLeft)
        layout.addWidget(self.title_label)

        # Container para valor principal e trend (lado a lado)
        value_trend_layout = QHBoxLayout()
        value_trend_layout.setContentsMargins(0, 0, 0, 0)
        value_trend_layout.setSpacing(10)

        # Valor principal - destaque
        self.value_label = QLabel(main_value)
        self.value_label.setFont(QFont(FONT_FAMILY, 24, QFont.Bold))
        self.value_label.setAlignment(Qt.AlignLeft)
        value_trend_layout.addWidget(self.value_label)

        # Container para trend (ícone + texto) - alinhado à direita
        trend_container = QVBoxLayout()
        trend_container.setContentsMargins(0, 0, 0, 0)
        trend_container.setSpacing(2)
        trend_container.setAlignment(Qt.AlignRight)
        
        value_trend_layout.addLayout(trend_container)
        value_trend_layout.addStretch()
        
        layout.addLayout(value_trend_layout)

        # NOVO: Label para nível de polarização
        self.polarization_level_label = QLabel("")
        self.polarization_level_label.setFont(QFont(FONT_FAMILY, 10, QFont.Bold))
        self.polarization_level_label.setAlignment(Qt.AlignLeft)
        layout.addSpacing(2)
        layout.addWidget(self.polarization_level_label)

        # Texto secundário (para posts analisados, upvotes, etc.)
        self.secondary_label = QLabel("")
        self.secondary_label.setFont(QFont(FONT_FAMILY, 9))
        self.secondary_label.setAlignment(Qt.AlignLeft)
        layout.addSpacing(1)
        layout.addWidget(self.secondary_label)

        layout.addStretch()
        self.setLayout(layout)

    def set_style(self, bg_color, border_color, title_color, value_color, trend_color=None):
        self.setStyleSheet(f"""
            QGroupBox {{
                background-color: {bg_color};
                border: 1px solid {border_color};
                border-radius: 8px;
                margin-top: 0px;
            }}
        """)
        self.title_label.setStyleSheet(f"color: {title_color}; font-weight: bold; background-color: transparent;")
        self.value_label.setStyleSheet(f"color: {value_color}; font-weight: bold; background-color: transparent;")
        if hasattr(self, 'trend_label') and trend_color:
            self.trend_label.setStyleSheet(f"color: {trend_color}; font-weight: bold; background-color: transparent;")
        if hasattr(self, 'secondary_label'):
            self.secondary_label.setStyleSheet(f"color: {title_color}; background-color: transparent;")
        # NOVO: Estilo para o label de nível de polarização
        if hasattr(self, 'polarization_level_label'):
            self.polarization_level_label.setStyleSheet(f"color: {title_color}; font-weight: bold; background-color: transparent;")

    def set_value(self, text):
        self.value_label.setText(text)

    def set_secondary_text(self, text):
        # Define o texto secundário abaixo do valor principal
        self.secondary_label.setText(text)

    def set_polarization_level(self, level):
        # Define o texto do nível de polarização com cor apropriada
        if hasattr(self, 'polarization_level_label'):
            self.polarization_level_label.setText(level)

            parent = self.parent()
            dark_mode = True  # Padrão
            
            # Tentar detectar o modo atual verificando cores de fundo
            if parent:
                bg_color = parent.palette().window().color()
                # Se o fundo é claro (valor alto), estamos em modo claro
                dark_mode = bg_color.lightness() < 128
                
            if level == "Muito Baixa" or level == "Very Low" or level == "Muy Baja":
                color = "#4CAF50"  
            elif level == "Baixa" or level == "Low" or level == "Baja":
                color = "#4CAF50"  
            elif level == "Moderada" or level == "Moderate" or level == "Moderada":
                color = "#FF9800"  
            elif level == "Alta" or level == "High" or level == "Alta":
                color = "#f44336"  
            elif level == "Muito Alta" or level == "Very High" or level == "Muy Alta":
                color = "#f44336"  
            else:
                color = COLOR_PRIMARY if dark_mode else COLOR_PRIMARY_LIGHT
        
        self.polarization_level_label.setStyleSheet(f"color: {color}; font-weight: bold; background-color: transparent;")

class ResourceItem(QWidget):
    def __init__(self, icon_text, text, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout()
        layout.setContentsMargins(5,5,5,5)
        layout.setSpacing(10)
        self.icon_label = QLabel(icon_text)
        self.icon_label.setFixedSize(24,24)
        self.icon_label.setStyleSheet(f"font-size: 18px; background-color: transparent;")
        layout.addWidget(self.icon_label)
        self.text_label = QLabel(text)
        self.text_label.setFont(QFont(FONT_FAMILY))
        self.text_label.setStyleSheet(f"font-size: 13px; background-color: transparent;")
        layout.addWidget(self.text_label)
        layout.addStretch()
        self.setLayout(layout)

    def set_style(self, icon_color, text_color):
        self.icon_label.setStyleSheet(f"color: {icon_color}; font-size: 18px; background-color: transparent;")
        self.text_label.setStyleSheet(f"color: {text_color}; font-size: 13px; background-color: transparent;")

class AnalysisThread(QThread):
    progress_signal = pyqtSignal(str, int)
    finished_signal = pyqtSignal(bool, dict, pd.DataFrame)
    error_signal = pyqtSignal(str)

    def __init__(self, processor, subreddit, sample_size):
        super().__init__()
        self.processor = processor
        self.subreddit = subreddit
        self.sample_size = sample_size

    def run(self):
        try:
            self.progress_signal.emit("Buscando dados do Reddit", 20)
            
            # Buscar dados
            df = self.processor.fetch_reddit_data(self.subreddit, self.sample_size)
            if df is None or df.empty:
                self.error_signal.emit("Falha ao buscar dados do Reddit")
                return
            
            self.progress_signal.emit("Processando dados", 40)
            
            # Análise de sentimento
            self.progress_signal.emit("Analisando sentimentos", 60)
            df['sentiment_scores'] = df['title'].apply(
                lambda x: self.processor.analyze_sentiment(str(x))
            )
            
            self.progress_signal.emit("Calculando métricas", 80)
            
            # Extrair métricas de sentimento
            df['sentiment_compound'] = df['sentiment_scores'].apply(lambda x: x['compound'])
            df['sentiment_positive'] = df['sentiment_scores'].apply(lambda x: x['pos'])
            df['sentiment_negative'] = df['sentiment_scores'].apply(lambda x: x['neg'])
            df['sentiment_neutral'] = df['sentiment_scores'].apply(lambda x: x['neu'])
            
            # Calcular polarização geral
            polarization_score = self.processor.calculate_polarization_score(df['sentiment_scores'].tolist())
            
            # Classificar polarização
            if polarization_score > 0.1:
                polarization_level = "Alta"
            elif polarization_score > 0.05:
                polarization_level = "Média"
            else:
                polarization_level = "Baixa"
            
            # Estatísticas básicas
            stats = {
                'subreddit': self.subreddit,
                'total_posts': len(df),
                'avg_score': df['score'].mean(),
                'avg_comments': df['num_comments'].mean(),
                'polarization_score': polarization_score,
                'polarization_level': polarization_level,
                'avg_sentiment': df['sentiment_compound'].mean(),
                'positive_posts': len(df[df['sentiment_compound'] > 0.05]),
                'negative_posts': len(df[df['sentiment_compound'] < -0.05]),
                'neutral_posts': len(df[(df['sentiment_compound'] >= -0.05) & (df['sentiment_compound'] <= 0.05)])
            }
            
            self.processor.processed_data = df
            self.processor.stats = stats
            
            self.progress_signal.emit("Finalizando análise", 95)
            self.finished_signal.emit(True, stats, df)
            
        except Exception as e:
            self.error_signal.emit(f"Erro inesperado: {str(e)}")

class ContrastButton(QPushButton):
    theme_toggled = pyqtSignal()  # Sinal para notificar mudança de tema
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setText("🌗")  # Ícone de lua/sol
        self.setFixedSize(40, 40)
        self.setCursor(Qt.PointingHandCursor)
        self.dark_mode = True
        # CORREÇÃO: Conectar clicked ao toggle_contrast
        self.clicked.connect(self.toggle_contrast)
        self.update_style()

    def update_style(self):
        if self.dark_mode:
            bg_color = COLOR_BUTTON_BG
            border_color = COLOR_ACCENT
            hover_color = COLOR_BUTTON_HOVER
        else:
            bg_color = COLOR_BUTTON_BG_LIGHT
            border_color = COLOR_ACCENT_LIGHT
            hover_color = COLOR_BUTTON_HOVER_LIGHT

        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {bg_color};
                color: {COLOR_PRIMARY if self.dark_mode else COLOR_PRIMARY_LIGHT};
                border: 1px solid {border_color};
                border-radius: 20px;
                font-size: 16px;
            }}
            QPushButton:hover {{
                background-color: {hover_color};
                border: 1px solid {COLOR_PRIMARY if self.dark_mode else COLOR_PRIMARY_LIGHT};
            }}
        """)

    def toggle_contrast(self):
        self.dark_mode = not self.dark_mode
        self.setText("🌗" if self.dark_mode else "🌞")
        self.update_style()
        self.theme_toggled.emit()

class LogoutButton(QPushButton):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setText("🚪")  # Ícone de porta
        self.setFixedSize(40, 40)
        self.setCursor(Qt.PointingHandCursor)
        self.dark_mode = True
        self.update_style()
        self._current_language = "Português"  # Idioma padrão
        
    def update_style(self):
        if self.dark_mode:
            bg_color = COLOR_BUTTON_BG
            border_color = COLOR_ACCENT
            hover_color = COLOR_BUTTON_HOVER
        else:
            bg_color = COLOR_BUTTON_BG_LIGHT
            border_color = COLOR_ACCENT_LIGHT
            hover_color = COLOR_BUTTON_HOVER_LIGHT

        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {bg_color};
                color: {COLOR_PRIMARY if self.dark_mode else COLOR_PRIMARY_LIGHT};
                border: 1px solid {border_color};
                border-radius: 20px;
                font-size: 16px;
            }}
            QPushButton:hover {{
                background-color: {hover_color};
                border: 1px solid {COLOR_PRIMARY if self.dark_mode else COLOR_PRIMARY_LIGHT};
            }}
        """)
    
    def set_dark_mode(self, dark_mode):
        self.dark_mode = dark_mode
        self.update_style()
        
    def update_language(self, language):
        self._current_language = language
        # Atualizar tooltip baseado no idioma
        tooltips = {
            "Português": "Sair",
            "Inglês": "Logout",
            "Espanhol": "Salir"
        }
        self.setToolTip(tooltips.get(language, "Sair"))

class LanguageButton(QPushButton):
    language_changed = pyqtSignal(str)  # Sinal para notificar mudança de idioma
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.languages = ["🇧🇷", "🇺🇸", "🇪🇸"]  # Bandeiras para PT, EN, ES
        self.language_codes = ["Português", "Inglês", "Espanhol"]
        self.current_index = 0
        
        self.setText(self.languages[self.current_index])
        self.setFixedSize(40, 40)
        self.setCursor(Qt.PointingHandCursor)
        self.dark_mode = True
        
        self.clicked.connect(self.toggle_language)
        self.update_style()

    def update_style(self):
        if self.dark_mode:
            bg_color = COLOR_BUTTON_BG
            border_color = COLOR_ACCENT
            hover_color = COLOR_BUTTON_HOVER
        else:
            bg_color = COLOR_BUTTON_BG_LIGHT
            border_color = COLOR_ACCENT_LIGHT
            hover_color = COLOR_BUTTON_HOVER_LIGHT

        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {bg_color};
                color: {COLOR_PRIMARY if self.dark_mode else COLOR_PRIMARY_LIGHT};
                border: 1px solid {border_color};
                border-radius: 20px;
                font-size: 16px;
            }}
            QPushButton:hover {{
                background-color: {hover_color};
                border: 1px solid {COLOR_PRIMARY if self.dark_mode else COLOR_PRIMARY_LIGHT};
            }}
        """)

    def toggle_language(self):
        self.current_index = (self.current_index + 1) % len(self.languages)
        self.setText(self.languages[self.current_index])
        
        # Emitir o idioma selecionado
        selected_language = self.language_codes[self.current_index]
        self.language_changed.emit(selected_language)
        
        self.update_style()

    def set_dark_mode(self, dark_mode):
        self.dark_mode = dark_mode
        self.update_style()

class NexPolMainWindow(QMainWindow):
    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            # Verifica se o botão Iniciar Análise está habilitado antes de iniciar
            if hasattr(self, 'btn_start') and self.btn_start.isEnabled():
                self.start_analysis()
        # Chama o comportamento padrão para outras teclas
        super().keyPressEvent(event)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("NEXPOL - Analisador de Polarização do Reddit")
        self.resize(1200, 800)
        
        self.processor = RedditDataProcessor()
        self.current_stats = None
        self.current_data = pd.DataFrame()
        self.dark_mode = True
        
        # Sistema de tradução
        self.translations = self.get_translations()

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0,0,0,0)
        main_layout.setSpacing(0)

        # Cabeçalho
        self.header = QFrame()
        self.header.setFixedHeight(70)
        header_layout = QHBoxLayout(self.header)
        header_layout.setContentsMargins(20,0,20,0)
        header_layout.setSpacing(10)

        self.logo_label = QLabel("NEXPOL")
        self.logo_label.setFont(QFont(FONT_FAMILY, 28, QFont.Bold))
        header_layout.addWidget(self.logo_label)

        self.title_label = QLabel("Análise avançada de sentimentos e detecção de polarização para comunidades do Reddit")
        self.title_label.setFont(QFont(FONT_FAMILY, 14))
        header_layout.addWidget(self.title_label)
        header_layout.addStretch()

        # Botão de idioma no canto superior direito
        self.language_button = LanguageButton(self)
        self.language_button.language_changed.connect(self.on_language_changed)
        header_layout.addWidget(self.language_button)

        # Botão de contraste no canto superior direito
        self.contrast_button = ContrastButton(self)
        self.contrast_button.theme_toggled.connect(self.toggle_theme)
        header_layout.addWidget(self.contrast_button)

        # Botão de logoff no canto superior direito
        self.logout_button = LogoutButton(self)
        self.logout_button.clicked.connect(self.handle_logout)
        header_layout.addWidget(self.logout_button)

        main_layout.addWidget(self.header)

        # Corpo principal
        body = QHBoxLayout()
        body.setContentsMargins(20,20,20,20)
        body.setSpacing(20)

        def keyPressEvent(self, event):
            """Trata eventos de tecla na janela principal"""
            if event.key() in (Qt.Key_Return, Qt.Key_Enter):
                # Verifica se o botão Iniciar Análise está habilitado
                if self.btn_start.isEnabled():
                    self.start_analysis()
            else:
                # Chama o comportamento padrão para outras teclas
                super().keyPressEvent(event)

# --- INÍCIO: SIDEBAR ---
        sidebar_widget = QWidget()
        sidebar_widget.setMaximumWidth(350)  # Largura máxima para sidebar
        sidebar = QVBoxLayout(sidebar_widget)
        sidebar.setSpacing(20)

        self.config_group = QGroupBox("Configuração")
        config_layout = QVBoxLayout()
        config_layout.setSpacing(15)

        # Título da seção - sem fundo preto
        self.config_title = QLabel("Configure os parâmetros da análise")
        self.config_title.setFont(QFont(FONT_FAMILY, 11))
        self.config_title.setAlignment(Qt.AlignLeft)
        config_layout.addWidget(self.config_title)

        # Subreddit - mais próximo do campo
        self.subreddit_label = QLabel("Subreddit")
        self.subreddit_label.setFont(QFont(FONT_FAMILY, 11))
        config_layout.addWidget(self.subreddit_label)

        self.subreddit_input = QLineEdit()
        self.subreddit_input.setPlaceholderText("Ex: politics, technology")
        config_layout.addWidget(self.subreddit_input)

        # Espaçamento entre campos
        config_layout.addSpacing(5)

        # Tamanho da amostra - mais próximo do campo
        self.sample_size_label = QLabel("Tamanho da Amostra")
        self.sample_size_label.setFont(QFont(FONT_FAMILY, 11))
        config_layout.addWidget(self.sample_size_label)

        self.sample_spin = QSpinBox()
        self.sample_spin.setRange(1, 500)
        self.sample_spin.setValue(50)
        config_layout.addWidget(self.sample_spin)

        # Espaçamento entre campos
        config_layout.addSpacing(5)

        # Idioma - manter invisível para funcionamento interno
        self.lang_combo = QComboBox()
        self.lang_combo.addItems(["Português", "Inglês", "Espanhol"])
        self.lang_combo.setCurrentIndex(0)
        self.lang_combo.currentIndexChanged.connect(self.update_interface_language)
        self.lang_combo.setVisible(False)  # Torna invisível mas funcional
        config_layout.addWidget(self.lang_combo)

        # Botões - Iniciar Análise maior e acima dos outros
        self.btn_start = QPushButton("Iniciar Análise")
        self.btn_start.setCursor(Qt.PointingHandCursor)
        self.btn_start.setMinimumHeight(40)  # Botão maior
        config_layout.addWidget(self.btn_start)

        # Botões Limpar e Exportar em linha
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        self.btn_clear = QPushButton("Limpar")
        self.btn_clear.setCursor(Qt.PointingHandCursor)
        btn_layout.addWidget(self.btn_clear)

        self.btn_export = QPushButton("Exportar Dados")
        self.btn_export.setCursor(Qt.PointingHandCursor)
        self.btn_export.setEnabled(False)
        btn_layout.addWidget(self.btn_export)

        config_layout.addLayout(btn_layout)

        # Barra de progresso
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)

        # Label de status da análise
        self.status_label = QLabel("Pronto para análise")
        self.status_label.setFont(QFont(FONT_FAMILY, 10))

        config_layout.addWidget(self.progress_bar)
        config_layout.addWidget(self.status_label)
        config_layout.addStretch()

        self.config_group.setLayout(config_layout)
        sidebar.addWidget(self.config_group)

        self.resources_group = QGroupBox("Recursos")
        resources_layout = QVBoxLayout()
        resources_layout.setSpacing(10)

        resources = [
            ("🌐", "Análise multilíngue"),
            ("📊", "Visualizações avançadas"),
            ("📈", "Detecção de polarização"),
            ("😊", "Análise de sentimentos"),
        ]
        self.resource_items = []
        for icon_text, text in resources:
            item = ResourceItem(icon_text, text)
            self.resource_items.append(item)
            resources_layout.addWidget(item)

        self.resources_group.setLayout(resources_layout)
        sidebar.addWidget(self.resources_group)
        sidebar.addStretch()

        body.addWidget(sidebar_widget)

        # --- ÁREA PRINCIPAL (cards + tabs) ---
        self.main_area_widget = QWidget()  
        self.main_area_layout = QVBoxLayout(self.main_area_widget) 
        self.main_area_layout.setSpacing(20)

        # Cards métricos
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(20)

        # Remova o trend_icon dos outros cards para manter apenas na polarização
        self.card_polarization = MetricCard("Polarização", "0.0000")
        self.card_posts = MetricCard("Posts", "0")
        self.card_score = MetricCard("Score Médio", "0.0")
        self.card_comments = MetricCard("Comentários Médios", "0.0")

        cards_layout.addWidget(self.card_polarization)
        cards_layout.addWidget(self.card_posts)
        cards_layout.addWidget(self.card_score)
        cards_layout.addWidget(self.card_comments)

        self.main_area_layout.addLayout(cards_layout)
        
        # Tabs 
        self.tabs = QTabWidget()
        
        # --- Aba Nuvem de Palavras (corrigida) ---
        tab_cloud = QWidget()
        tab_cloud_layout = QVBoxLayout(tab_cloud)
        tab_cloud_layout.setContentsMargins(20,20,20,20)
        tab_cloud_layout.setSpacing(10)

        self.title_cloud = QLabel("Nuvem de Palavras")
        self.title_cloud.setFont(QFont(FONT_FAMILY, 16, QFont.Bold))
        tab_cloud_layout.addWidget(self.title_cloud)

        # CORREÇÃO: Definir como atributo da classe usando self.
        self.btn_update_cloud = QPushButton("Atualizar Nuvem")
        self.btn_update_cloud.clicked.connect(self.update_wordcloud)
        tab_cloud_layout.addWidget(self.btn_update_cloud)

        self.cloud_canvas = WordCloudCanvas()
        tab_cloud_layout.addWidget(self.cloud_canvas)

        self.tabs.addTab(tab_cloud, "Nuvem de Palavras")

        # Aba Visualização - Apenas gráfico de pizza
        tab_vis = QWidget()
        tab_vis_layout = QVBoxLayout(tab_vis)
        tab_vis_layout.setContentsMargins(20,20,20,20)
        tab_vis_layout.setSpacing(10)

        self.title_vis = QLabel("Visualização dos Sentimentos")
        self.title_vis.setFont(QFont(FONT_FAMILY, 16, QFont.Bold))
        tab_vis_layout.addWidget(self.title_vis)

        self.subtitle_vis = QLabel("Distribuição dos sentimentos nos posts analisados")
        self.subtitle_vis.setFont(QFont(FONT_FAMILY, 11))
        tab_vis_layout.addWidget(self.subtitle_vis)

        # Container para o gráfico
        chart_container = QWidget()
        chart_layout = QVBoxLayout(chart_container)
        chart_layout.setContentsMargins(0, 0, 0, 0)
        
        self.chart_canvas = PieChartCanvas()
        chart_layout.addWidget(self.chart_canvas)
        
        tab_vis_layout.addWidget(chart_container)

        self.tabs.addTab(tab_vis, "Visualização")

        # --- Aba Tabela de Posts (RESTAURADA) ---
        tab_table = QWidget()
        tab_table_layout = QVBoxLayout(tab_table)
        tab_table_layout.setContentsMargins(20,20,20,20)
        tab_table_layout.setSpacing(10)

        self.title_table = QLabel("Tabela de Posts")
        self.title_table.setFont(QFont(FONT_FAMILY, 16, QFont.Bold))
        tab_table_layout.addWidget(self.title_table)

        # Container para a tabela
        table_container = QWidget()
        table_container_layout = QVBoxLayout(table_container)
        table_container_layout.setContentsMargins(0, 0, 0, 0)
        
        self.table_view = QTableView()
        self.table_view.clicked.connect(self.on_table_clicked)
        table_container_layout.addWidget(self.table_view)
        
        tab_table_layout.addWidget(table_container)

        self.tabs.addTab(tab_table, "Tabela de Posts")

        self.main_area_layout.addWidget(self.tabs)
        body.addWidget(self.main_area_widget)

        main_layout.addLayout(body)

        # Widget de logs
        self.log_text = QTextEdit()
        self.log_text.setFixedHeight(120)
        main_layout.addWidget(self.log_text)

        # LogHandler
        self.log_handler = LogHandler(self.log_text)
        self.log_handler.setFormatter(formatter)
        logger.addHandler(self.log_handler)

        # Conexões
        self.btn_start.clicked.connect(self.start_analysis)
        self.btn_clear.clicked.connect(self.clear_all)
        self.btn_export.clicked.connect(self.export_data)

        # Aplicar tema inicial
        self.apply_theme()
        self.update_metrics_and_chart(0,0,0,0,0,0,0, "")
        self.update_interface_language()

        self.show_welcome_message()

    def get_translations(self):
        return {
            'Português': {
                # Configuração
                'config_section': 'Configuração',
                'config_title': 'Configure os parâmetros da análise',
                'subreddit': 'Subreddit',
                'subreddit_placeholder': 'Ex: politics, technology',
                'sample_size': 'Tamanho da Amostra',
                'analyze': 'Iniciar Análise',
                'clear': 'Limpar',
                'export': 'Exportar Dados',
                'ready': 'Pronto para análise',
                
                # Recursos
                'resources': 'Recursos',
                'multilingual_analysis': 'Análise multilíngue',
                'advanced_visualizations': 'Visualizações avançadas',
                'polarization_detection': 'Detecção de polarização',
                'sentiment_analysis': 'Análise de sentimentos',
                
                # Métricas
                'polarization': 'Polarização',
                'posts': 'Posts',
                'score_avg': 'Score Médio',
                'comments_avg': 'Comentários Médios',
                'analisados': 'analisados',
                'upvotes': 'upvotes',
                'per_post': 'por post',
                
                # Abas
                'wordcloud': 'Nuvem de Palavras',
                'visualization': 'Visualização',
                'table': 'Tabela de Posts',
                'wordcloud_title': 'Nuvem de Palavras',
                'vis_title': 'Visualização dos Sentimentos',
                'vis_subtitle': 'Distribuição dos sentimentos nos posts analisados',
                'table_title': 'Tabela de Posts',
                
                # Nuvem de Palavras
                'update_wordcloud': 'Atualizar Nuvem',
                
                # Gráfico
                'sentiment_distribution': 'Distribuição de Sentimentos',
                'no_data': 'Sem dados disponíveis',
                'neutral': 'Neutro',
                'positive': 'Positivo',
                'negative': 'Negativo',
                
                # Análise
                'analyzing': 'Analisando...',
                'fetching_data': 'Buscando dados do Reddit',
                'processing_data': 'Processando dados',
                'analyzing_sentiments': 'Analisando sentimentos',
                'calculating_metrics': 'Calculando métricas',
                'finalizing': 'Finalizando análise',
                'analysis_complete': 'Análise concluída',
                'analysis_failed': 'Análise falhou',
                
                # Tabela
                'id': 'ID',
                'title': 'Título',
                'author': 'Autor',
                'score': 'Score',
                'date': 'Data',
                'comments': 'Comentários',
                'sentiment': 'Sentimento',
                'actions': 'Ações',
                'copy_url': 'Copiar URL',
                
                # Mensagens
                'welcome_title': 'Pronto para Análise',
                'welcome_text': 'Digite um subreddit e clique em "Iniciar Análise" para começar',
                'url_copied': 'URL copiada para a área de transferência',
                
                # Níveis de polarização
                'very_low': 'Muito Baixa',
                'low': 'Baixa',
                'moderate': 'Moderada',
                'high': 'Alta',
                'very_high': 'Muito Alta'
            },
            'Inglês': {
                # Configuration
                'config_section': 'Configuration',
                'config_title': 'Configure analysis parameters',
                'subreddit': 'Subreddit',
                'subreddit_placeholder': 'Ex: politics, technology',
                'sample_size': 'Sample Size',
                'analyze': 'Start Analysis',
                'clear': 'Clear',
                'export': 'Export Data',
                'ready': 'Ready for analysis',
                
                # Resources
                'resources': 'Resources',
                'multilingual_analysis': 'Multilingual analysis',
                'advanced_visualizations': 'Advanced visualizations',
                'polarization_detection': 'Polarization detection',
                'sentiment_analysis': 'Sentiment analysis',
                
                # Metrics
                'polarization': 'Polarization',
                'posts': 'Posts',
                'score_avg': 'Average Score',
                'comments_avg': 'Average Comments',
                'analyzed': 'analyzed',
                'upvotes': 'upvotes',
                'per_post': 'per post',
                
                # Tabs
                'wordcloud': 'Word Cloud',
                'visualization': 'Visualization',
                'table': 'Posts Table',
                'wordcloud_title': 'Word Cloud',
                'vis_title': 'Sentiment Visualization',
                'vis_subtitle': 'Distribution of sentiments in analyzed posts',
                'table_title': 'Posts Table',
                
                # Word Cloud
                'update_wordcloud': 'Update Cloud',
                
                # Chart
                'sentiment_distribution': 'Sentiment Distribution',
                'no_data': 'No data available',
                'neutral': 'Neutral',
                'positive': 'Positive',
                'negative': 'Negative',
                
                # Analysis
                'analyzing': 'Analyzing...',
                'fetching_data': 'Fetching Reddit data',
                'processing_data': 'Processing data',
                'analyzing_sentiments': 'Analyzing sentiments',
                'calculating_metrics': 'Calculating metrics',
                'finalizing': 'Finalizing analysis',
                'analysis_complete': 'Analysis complete',
                'analysis_failed': 'Analysis failed',
                
                # Table
                'id': 'ID',
                'title': 'Title',
                'author': 'Author',
                'score': 'Score',
                'date': 'Date',
                'comments': 'Comments',
                'sentiment': 'Sentiment',
                'actions': 'Actions',
                'copy_url': 'Copy URL',
                
                # Messages
                'welcome_title': 'Ready for Analysis',
                'welcome_text': 'Enter a subreddit and click "Start Analysis" to begin',
                'url_copied': 'URL copied to clipboard',
                
                # Polarization levels
                'very_low': 'Very Low',
                'low': 'Low',
                'moderate': 'Moderate',
                'high': 'High',
                'very_high': 'Very High'
            },
            'Espanhol': {
                # Configuración
                'config_section': 'Configuración',
                'config_title': 'Configure los parámetros del análisis',
                'subreddit': 'Subreddit',
                'subreddit_placeholder': 'Ej: politics, technology',
                'sample_size': 'Tamaño de Muestra',
                'analyze': 'Iniciar Análisis',
                'clear': 'Limpiar',
                'export': 'Exportar Datos',
                'ready': 'Listo para análisis',
                
                # Recursos
                'resources': 'Recursos',
                'multilingual_analysis': 'Análisis multilingüe',
                'advanced_visualizations': 'Visualizaciones avanzadas',
                'polarization_detection': 'Detección de polarización',
                'sentiment_analysis': 'Análisis de sentimientos',
                
                # Métricas
                'polarization': 'Polarización',
                'posts': 'Publicaciones',
                'score_avg': 'Puntuación Media',
                'comments_avg': 'Comentarios Medios',
                'analisados': 'analizados',
                'upvotes': 'upvotes',
                'per_post': 'por publicación',
                
                # Pestañas
                'wordcloud': 'Nube de Palabras',
                'visualization': 'Visualización',
                'table': 'Tabla de Publicaciones',
                'wordcloud_title': 'Nube de Palabras',
                'vis_title': 'Visualización de Sentimientos',
                'vis_subtitle': 'Distribuição de sentimentos em publicações analizadas',
                'table_title': 'Tabla de Publicaciones',
                
                # Nube de Palavras
                'update_wordcloud': 'Actualizar Nube',
                
                # Gráfico
                'sentiment_distribution': 'Distribución de Sentimentos',
                'no_data': 'Sin datos disponibles',
                'neutral': 'Neutro',
                'positive': 'Positivo',
                'negative': 'Negativo',
                
                # Análisis
                'analyzing': 'Analizando...',
                'fetching_data': 'Obteniendo datos de Reddit',
                'processing_data': 'Procesando datos',
                'analyzing_sentiments': 'Analizando sentimientos',
                'calculating_metrics': 'Calculando métricas',
                'finalizing': 'Finalizando análisis',
                'analysis_complete': 'Análisis completado',
                'analysis_failed': 'Análisis falló',
                
                # Tabla
                'id': 'ID',
                'title': 'Título',
                'author': 'Autor',
                'score': 'Puntuación',
                'date': 'Fecha',
                'comments': 'Comentarios',
                'sentiment': 'Sentimiento',
                'actions': 'Acciones',
                'copy_url': 'Copiar URL',
                
                # Mensajes
                'welcome_title': 'Listo para Análisis',
                'welcome_text': 'Ingrese un subreddit y haga clic en "Iniciar Análisis" para comenzar',
                'url_copied': 'URL copiada al portapapeles',
                
                # Niveles de polarización
                'very_low': 'Muy Baja',
                'low': 'Baja',
                'moderate': 'Moderada',
                'high': 'Alta',
                'very_high': 'Muy Alta'
            }
        }

    def update_interface_language(self):
        current_lang = self.lang_combo.currentText()
        t = self.translations.get(current_lang, self.translations['Português'])
        
        # Atualizar o tooltip do botão de logoff
        if hasattr(self, 'logout_button'):
            self.logout_button.update_language(current_lang)
        
        # Atualizar labels da interface principal
        self.config_group.setTitle(t['config_section'])
        self.config_title.setText(t['config_title'])
        self.subreddit_label.setText(t['subreddit'])
        self.subreddit_input.setPlaceholderText(t['subreddit_placeholder'])
        self.sample_size_label.setText(t['sample_size'])
        self.btn_start.setText(t['analyze'])
        self.btn_clear.setText(t['clear'])
        self.btn_export.setText(t['export'])
        
        # Status
        if not self.progress_bar.isVisible():
            self.status_label.setText(t['ready'])
        
        # Recursos
        self.resources_group.setTitle(t['resources'])
        
        # Atualizar textos dos recursos
        resource_texts = [
            t['multilingual_analysis'],
            t['advanced_visualizations'], 
            t['polarization_detection'],
            t['sentiment_analysis']
        ]
        for i, item in enumerate(self.resource_items):
            item.text_label.setText(resource_texts[i])
        
        # Abas - agora com NUVEM, VISUALIZAÇÃO e TABELA
        self.tabs.setTabText(0, t['wordcloud'])  
        self.tabs.setTabText(1, t['visualization'])  
        self.tabs.setTabText(2, t['table'])  

        self.title_cloud.setText(t['wordcloud_title'])  
        self.title_vis.setText(t['vis_title'])
        self.subtitle_vis.setText(t['vis_subtitle'])
        self.title_table.setText(t['table_title'])
        
        # Botão de atualizar nuvem
        self.btn_update_cloud.setText(t['update_wordcloud'])
        
        # Cards métricos
        self.card_polarization.title_label.setText(t['polarization'])
        self.card_posts.title_label.setText(t['posts'])
        self.card_score.title_label.setText(t['score_avg'])
        self.card_comments.title_label.setText(t['comments_avg'])
        
        # Atualizar textos secundários dos cards
        self.card_posts.set_secondary_text(t['analisados'])
        self.card_score.set_secondary_text(t['upvotes'])
        self.card_comments.set_secondary_text(t['per_post'])
        
        # Atualizar mensagem de boas-vindas
        if hasattr(self, 'welcome_widget'):
            welcome_labels = self.welcome_widget.findChildren(QLabel)
            if len(welcome_labels) >= 2:
                welcome_labels[0].setText(t['welcome_title'])
                welcome_labels[1].setText(t['welcome_text'])
        
        # Atualizar cabeçalhos da tabela se houver dados
        if hasattr(self, 'table_view') and self.table_view.model():
            self.update_table_headers()
        
        # Atualizar gráfico
        self.update_chart()

    def update_table_headers(self):
        """Atualiza os cabeçalhos da tabela conforme o idioma selecionado"""
        current_lang = self.lang_combo.currentText()
        t = self.translations.get(current_lang, self.translations['Português'])
        
        # Se houver um modelo na tabela, forçar atualização dos cabeçalhos
        model = self.table_view.model()
        if model:
            # Isso forçará a atualização dos cabeçalhos chamando headerData novamente
            model.headerDataChanged.emit(Qt.Horizontal, 0, model.columnCount() - 1)

    def on_table_clicked(self, index):
        # Verifica se o clique foi na coluna "Ações" (última coluna)
        if index.column() == self.table_view.model().columnCount() - 1:
            row = index.row()
            
            # Verifica se há dados válidos
            if not self.current_data.empty and row < len(self.current_data):
                # Obtém a URL do post
                url = self.current_data.iloc[row]['url']
                
                # Copia para a área de transferência
                clipboard = QApplication.clipboard()
                clipboard.setText(url)
                
                # Feedback visual com tradução
                current_lang = self.lang_combo.currentText()
                t = self.translations.get(current_lang, self.translations['Português'])
                
                QMessageBox.information(self, t.get('copy_url', 'URL Copiada'), 
                                      f"{t.get('url_copied', 'URL copiada para a área de transferência')}:\n{url}")
                
                logger.info(f"URL copiada: {url}")

    def set_table_column_widths(self):
        """Define larguras fixas para todas as colunas da tabela"""
        # Larguras em pixels para cada coluna
        column_widths = {
            0: 80,   # ID
            1: 300,  # Título
            2: 120,  # Autor
            3: 70,   # Score
            4: 100,  # Data
            5: 110,  # Comentários
            6: 100,  # Sentimento
            7: 100   # Ações (nova coluna)
        }
        
        for column, width in column_widths.items():
            self.table_view.setColumnWidth(column, width)
        
        # GARANTIR QUE O CABEÇALHO VERTICAL (NÚMEROS DAS LINHAS) ESTEJA VISÍVEL
        self.table_view.verticalHeader().setVisible(True)
        
        # Impedir redimensionamento automático
        self.table_view.horizontalHeader().setSectionResizeMode(1)  # 1 = Interactive

    def show_welcome_message(self):
        # Esconder componentes que não são necessários na tela de boas-vindas
        self.hide_analysis_components()
        
        # Criar e mostrar mensagem de boas-vindas
        if not hasattr(self, 'welcome_widget'):
            self.welcome_widget = QWidget()
            welcome_layout = QVBoxLayout(self.welcome_widget)
            welcome_layout.setAlignment(Qt.AlignCenter)
            
            # Título de boas-vindas
            welcome_title = QLabel("Pronto para Análise")
            welcome_title.setFont(QFont(FONT_FAMILY, 24, QFont.Bold))
            welcome_title.setAlignment(Qt.AlignCenter)
            
            # Mensagem de instrução
            welcome_text = QLabel('Digite um subreddit e clique em "Iniciar Análise" para começar')
            welcome_text.setFont(QFont(FONT_FAMILY, 14))
            welcome_text.setAlignment(Qt.AlignCenter)
            welcome_text.setWordWrap(True)
            
            welcome_layout.addWidget(welcome_title)
            welcome_layout.addSpacing(20)
            welcome_layout.addWidget(welcome_text)
            
            # Adicionar ao layout principal
            self.main_area_layout.addWidget(self.welcome_widget)
        
        # Atualizar textos com tradução atual
        current_lang = self.lang_combo.currentText()
        t = self.translations.get(current_lang, self.translations['Português'])
        
        welcome_labels = self.welcome_widget.findChildren(QLabel)
        if len(welcome_labels) >= 2:
            welcome_labels[0].setText(t['welcome_title'])
            welcome_labels[1].setText(t['welcome_text'])
        
        self.welcome_widget.setVisible(True)

    def hide_welcome_message(self):
        if hasattr(self, 'welcome_widget'):
            self.welcome_widget.setVisible(False)

    def hide_analysis_components(self):
        # Esconde componentes de análise
        self.card_polarization.setVisible(False)
        self.card_posts.setVisible(False)
        self.card_score.setVisible(False)
        self.card_comments.setVisible(False)
        self.tabs.setVisible(False)

    def show_analysis_components(self):
        # Mostra componentes de análise
        self.card_polarization.setVisible(True)
        self.card_posts.setVisible(True)
        self.card_score.setVisible(True)
        self.card_comments.setVisible(True)
        self.tabs.setVisible(True)

    def toggle_theme(self):
        self.dark_mode = not self.dark_mode
        self.apply_theme()
        self.update_polarization_level_colors()

        # Atualizar tema dos botões de idioma e logoff
        if hasattr(self, 'language_button'):
            self.language_button.set_dark_mode(self.dark_mode)
        if hasattr(self, 'logout_button'):
            self.logout_button.set_dark_mode(self.dark_mode)
            
        # Atualizar gráfico
        self.update_chart()

        # Atualizar nuvem de palavras com o novo tema
        if hasattr(self, 'current_data') and not self.current_data.empty:
            self.update_wordcloud()
    
    def on_language_changed(self, language):
        try:
            # Encontrar o índice correspondente no combo box
            index = self.lang_combo.findText(language)
            if index >= 0:
                self.lang_combo.setCurrentIndex(index)
                # O método update_interface_language será chamado automaticamente
                # devido à conexão currentIndexChanged do combo box
                
                # Atualizar o tooltip do botão de logoff com o novo idioma
                if hasattr(self, 'logout_button'):
                    self.logout_button.update_language(language)
        except Exception as e:
            logger.error(f"Erro ao mudar idioma: {e}")

    def update_polarization_level_colors(self):
        # Atualiza as cores dos indicadores de polarização quando o tema muda
        if hasattr(self, 'current_stats') and self.current_stats:
            polarization_level = self.current_stats.get('polarization_level', '')
            if polarization_level:
                self.card_polarization.set_polarization_level(polarization_level)

    def apply_theme(self):
        if self.dark_mode:
            # Cores do tema escuro
            bg_color = COLOR_BACKGROUND
            panel_color = COLOR_PANEL
            primary_color = COLOR_PRIMARY
            secondary_color = COLOR_SECONDARY
            accent_color = COLOR_ACCENT
            button_bg = COLOR_BUTTON_BG
            button_hover = COLOR_BUTTON_HOVER
            card_bg = COLOR_CARD_BG
            card_border = COLOR_CARD_BORDER
            progress_color = COLOR_PROGRESS
        else:
            # Cores do tema claro
            bg_color = COLOR_BACKGROUND_LIGHT
            panel_color = COLOR_PANEL_LIGHT
            primary_color = COLOR_PRIMARY_LIGHT
            secondary_color = COLOR_SECONDARY_LIGHT
            accent_color = COLOR_ACCENT_LIGHT
            button_bg = COLOR_BUTTON_BG_LIGHT
            button_hover = COLOR_BUTTON_HOVER_LIGHT
            card_bg = COLOR_CARD_BG_LIGHT
            card_border = COLOR_CARD_BORDER_LIGHT
            progress_color = COLOR_PROGRESS_LIGHT

        # Aplicar estilo à janela principal
        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: {bg_color};
                color: {primary_color};
                font-family: {FONT_FAMILY};
            }}
            QWidget {{
                background-color: {bg_color};
                color: {primary_color};
            }}
        """)

        # Cabeçalho
        self.header.setStyleSheet(f"background-color: {bg_color}; border-bottom: 1px solid {accent_color};")
        self.logo_label.setStyleSheet(f"color: {primary_color}; background-color: transparent;")
        self.title_label.setStyleSheet(f"color: {secondary_color}; background-color: transparent;")

        # Grupo de configuração
        self.config_group.setStyleSheet(f"""
            QGroupBox {{
                background-color: {panel_color};
                border: 1px solid {accent_color};
                border-radius: 8px;
                font-weight: bold;
                font-size: 15px;
                color: {primary_color};
                margin-top: 10px;
                font-family: '{FONT_FAMILY}';
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 10px;
                color: {primary_color};
                background-color: transparent;
            }}
        """)

        # Labels e inputs
        input_style = f"""
            QLineEdit, QSpinBox, QComboBox {{
                border: 1px solid {accent_color};
                border-radius: 6px;
                padding: 8px;
                background-color: {bg_color};
                color: {primary_color};
                font-size: 14px;
                selection-background-color: {accent_color};
                font-family: '{FONT_FAMILY}';
            }}
            QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{
                border: 1px solid {primary_color};
            }}
        """
        self.subreddit_input.setStyleSheet(input_style)
        self.sample_spin.setStyleSheet(input_style)
        
        # Aplicar estilo apenas se o combo box estiver visível (não está, mas por segurança)
        if hasattr(self, 'lang_combo'):
            self.lang_combo.setStyleSheet(input_style)

        self.subreddit_label.setStyleSheet(f"color: {primary_color}; background-color: transparent;")
        self.sample_size_label.setStyleSheet(f"color: {primary_color}; background-color: transparent;")

        # Botões - ESTILO GERAL para Limpar e Exportar
        button_style = f"""
            QPushButton {{
                background-color: {button_bg};
                color: {primary_color};
                font-weight: bold;
                border-radius: 6px;
                padding: 10px;
                border: 1px solid {accent_color};
            }}
            QPushButton:hover {{
                background-color: {button_hover};
                border: 1px solid {primary_color};
            }}
            QPushButton:pressed {{
                background-color: {accent_color};
            }}
            QPushButton:disabled {{
                background-color: {bg_color};
                color: {secondary_color};
                border: 1px solid {accent_color};
            }}
        """
        self.btn_clear.setStyleSheet(button_style)
        self.btn_export.setStyleSheet(button_style)

        # BOTÃO INICIAR ANÁLISE COM ESTILO DIFERENCIADO
        button_start_style = f"""
            QPushButton {{
                background-color: {button_bg};
                color: {primary_color};
                font-weight: bold;
                border-radius: 6px;
                padding: 12px;
                border: 2px solid {accent_color};
                font-size: 14px;
            }}
            QPushButton:hover {{
                background-color: {button_hover};
                border: 2px solid {primary_color};
            }}
            QPushButton:pressed {{
                background-color: {accent_color};
            }}
            QPushButton:disabled {{
                background-color: {bg_color};
               
                color: {secondary_color};
                border: 2px solid {accent_color};
            }}
        """
        self.btn_start.setStyleSheet(button_start_style)

        # Barra de progresso
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid {accent_color};
                border-radius: 4px;
                background-color: {bg_color};
                text-align: center;
                color: {primary_color};
            }}
            QProgressBar::chunk {{
                background-color: {progress_color};
                border-radius: 3px;
            }}
        """)

        # Status label
        self.status_label.setStyleSheet(f"color: {secondary_color}; background-color: transparent;")

        # Cards métricos
        arrow_color = QColor(primary_color)
        self.card_polarization.set_style(card_bg, card_border, secondary_color, primary_color, primary_color)
        self.card_posts.set_style(card_bg, card_border, secondary_color, primary_color)
        self.card_score.set_style(card_bg, card_border, secondary_color, primary_color)
        self.card_comments.set_style(card_bg, card_border, secondary_color, primary_color)

        # Recursos
        self.resources_group.setStyleSheet(f"""
            QGroupBox {{
                background-color: {panel_color};
                border: 1px solid {accent_color};
                border-radius: 8px;
                font-weight: bold;
                font-size: 15px;
                color: {primary_color};
                margin-top: 10px;
                font-family: '{FONT_FAMILY}';
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 10px;
                color: {primary_color};
                background-color: transparent;
            }}
        """)
        for item in self.resource_items:
            item.set_style(primary_color, primary_color)

        # Tabs
        self.tabs.setStyleSheet(f"""
            QTabBar::tab {{
                background: {panel_color};
                color: {primary_color};
                padding: 10px 20px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 2px;
                border: 1px solid {accent_color};
            }}
            QTabBar::tab:selected {{
                background: {bg_color};
                color: {primary_color};
                border-bottom: 1px solid {bg_color};
            }}
            QTabWidget::pane {{
                border: 1px solid {accent_color};
                border-radius: 6px;
                background: {bg_color};
            }}
        """)

        # Títulos das abas
        self.title_vis.setStyleSheet(f"color: {primary_color}; background-color: transparent;")
        self.subtitle_vis.setStyleSheet(f"color: {secondary_color}; background-color: transparent;")
        self.title_table.setStyleSheet(f"color: {primary_color}; background-color: transparent;")
        
        # Tabela (aplica apenas se existir)
        if hasattr(self, 'table_view'):
            self.table_view.setStyleSheet(f"""
                QTableView {{
                    background-color: {panel_color};
                    color: {primary_color};
                    border: 1px solid {accent_color};
                    border-radius: 6px;
                    gridline-color: {accent_color};
                    selection-background-color: {accent_color};
                }}
                QHeaderView::section {{
                    background-color: {button_bg};
                    color: {primary_color};
                    padding: 8px;
                    border: 1px solid {accent_color};
                    font-weight: bold;
                }}
                /* Estilo para o cabeçalho vertical (números das linhas) */
                QHeaderView::section:vertical {{
                    background-color: {button_bg};
                    color: {primary_color};
                    border: 1px solid {accent_color};
                    font-weight: bold;
                }}
            """)

        # Logs
        self.log_text.setStyleSheet(f"background-color: {panel_color}; color: {primary_color}; font-family: {FONT_FAMILY}; border: 1px solid {accent_color};")

        if hasattr(self, 'config_title'):
            self.config_title.setStyleSheet(f"color: {secondary_color}; background-color: transparent;")

        # Mensagem de boas-vindas
        if hasattr(self, 'welcome_widget'):
            self.welcome_widget.setStyleSheet(f"background-color: {bg_color};")
            for child in self.welcome_widget.findChildren(QLabel):
                child.setStyleSheet(f"color: {primary_color}; background-color: transparent;")

        # Atualizar cores dos indicadores de polarização
        if hasattr(self, 'card_polarization') and hasattr(self.card_polarization, 'polarization_level_label'):
            # Forçar a reaplicação da cor atual
            current_level = self.card_polarization.polarization_level_label.text()
            if current_level:
                self.card_polarization.set_polarization_level(current_level)

        # Atualizar botões de idioma e logoff
        if hasattr(self, 'language_button'):
            self.language_button.set_dark_mode(self.dark_mode)
        if hasattr(self, 'logout_button'):
            self.logout_button.set_dark_mode(self.dark_mode)

        # Atualizar gráfico com o tema atual
        self.update_chart()

    def update_chart(self):
        if self.current_stats is None:
            # Gráfico vazio
            self.chart_canvas.axes.clear()
            current_lang = self.lang_combo.currentText()
            t = self.translations.get(current_lang, self.translations['Português'])
            
            bg_color = COLOR_BACKGROUND if self.dark_mode else COLOR_BACKGROUND_LIGHT
            text_color = COLOR_PRIMARY if self.dark_mode else COLOR_PRIMARY_LIGHT
            
            self.chart_canvas.figure.set_facecolor(bg_color)
            self.chart_canvas.axes.set_facecolor(bg_color)
            self.chart_canvas.axes.text(0.5, 0.5, t['no_data'], ha='center', va='center', 
                                    transform=self.chart_canvas.axes.transAxes, fontsize=14, color=text_color)
            
            title = t.get('sentiment_distribution', 'Distribuição de Sentimentos')
            self.chart_canvas.axes.set_title(title, color=text_color, fontsize=16)
            self.chart_canvas.draw()
            return
            
        neutro = self.current_stats.get('neutral_count', 0)
        positivo = self.current_stats.get('positive_count', 0)
        negativo = self.current_stats.get('negative_count', 0)
        
        current_lang = self.lang_combo.currentText()
        t = self.translations.get(current_lang, self.translations['Português'])
        
        labels = [t['neutral'], t['positive'], t['negative']]
        counts = [neutro, positivo, negativo]
        colors = [COLOR_NEUTRAL, COLOR_POSITIVE, COLOR_NEGATIVE]

        # Verifica se há dados válidos para evitar divisão por zero
        total = sum(counts)
        if total == 0:
            counts = [1]
            labels = [t['no_data']]
            colors = [COLOR_NEUTRAL]
        
        bg_color = COLOR_BACKGROUND if self.dark_mode else COLOR_BACKGROUND_LIGHT
        text_color = COLOR_PRIMARY if self.dark_mode else COLOR_PRIMARY_LIGHT
        
        # SEMPRE usar gráfico de pizza
        self.chart_canvas.plot_pie(counts, labels, colors, bg_color, text_color)

    def update_wordcloud(self):
        """Atualiza a nuvem de palavras com os dados atuais"""
        try:
            # Verificar se há dados disponíveis
            if self.current_data is None or self.current_data.empty:
                logger.warning("Nenhum dado disponível para gerar nuvem de palavras")
                # Mostrar mensagem na nuvem
                self.cloud_canvas.axes.clear()
                current_lang = self.lang_combo.currentText()
                t = self.translations.get(current_lang, self.translations['Português'])
                bg_color = 'black' if self.dark_mode else 'white'
                text_color = 'white' if self.dark_mode else 'black'
                self.cloud_canvas.figure.set_facecolor(bg_color)
                self.cloud_canvas.axes.set_facecolor(bg_color)
                self.cloud_canvas.axes.text(0.5, 0.5, t['no_data'], ha='center', va='center', transform=self.cloud_canvas.axes.transAxes, fontsize=14, color=text_color)
                self.cloud_canvas.axes.axis('off')
                self.cloud_canvas.draw()
                return
            
            # Coletar todos os títulos para a nuvem de palavras
            all_titles = " ".join(self.current_data['title'].astype(str).tolist())
            
            # Verificar se há texto suficiente
            if not all_titles or len(all_titles.strip()) < 10:
                logger.warning("Texto insuficiente para gerar nuvem de palavras")
                return
            
            # Determinar cor de fundo baseada no tema
            bg_color = 'black' if self.dark_mode else 'white'
            
            # Atualizar a nuvem de palavras
            self.cloud_canvas.plot_wordcloud(all_titles, bg_color=bg_color, max_words=100)
            
            logger.info("Nuvem de palavras atualizada com sucesso")
            
        except Exception as e:
            logger.error(f"Erro ao atualizar nuvem de palavras: {str(e)}")
            QMessageBox.warning(self, "Erro", f"Falha ao atualizar nuvem de palavras:\n{str(e)}")

    def update_metrics_and_chart(self, polarization, posts, score_avg, comments_avg, neutro, positivo, negativo, polarization_level=""):
        # Atualiza cards
        current_lang = self.lang_combo.currentText()
        t = self.translations.get(current_lang, self.translations['Português'])
        
        # Polarização - com trend E nível
        self.card_polarization.set_value(f"{polarization:.4f}")
        self.card_polarization.set_secondary_text("")  
        self.card_polarization.set_polarization_level(polarization_level)
        
        # Posts - com texto secundário
        self.card_posts.set_value(f"{posts}")
        self.card_posts.set_secondary_text(t['analisados'])
        
        # Score médio - com texto secundário
        self.card_score.set_value(f"{score_avg:.1f}")
        self.card_score.set_secondary_text(t['upvotes'])
        
        # Comentários médios - com texto secundário
        self.card_comments.set_value(f"{comments_avg:.1f}")
        self.card_comments.set_secondary_text(t['per_post'])

        # Atualiza o gráfico
        self.update_chart()
        
    def start_analysis(self):
        subreddit = self.subreddit_input.text().strip()
        sample_size = self.sample_spin.value()
        if not subreddit:
            QMessageBox.warning(self, "Erro", "Por favor, digite um nome de subreddit.")
            return

        # Configurar interface durante análise
        self.btn_start.setEnabled(False)
        current_lang = self.lang_combo.currentText()
        t = self.translations.get(current_lang, self.translations['Português'])
        self.btn_start.setText(t['analyzing'])
        self.btn_clear.setEnabled(False)
        self.btn_export.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.status_label.setText(f"{t['fetching_data']}... 0%")
        
        self.log_text.clear()
        logger.info(f"Iniciando análise para r/{subreddit} com {sample_size} posts...")
        
        self.analysis_thread = AnalysisThread(self.processor, subreddit, sample_size)
        self.analysis_thread.progress_signal.connect(self.on_progress)
        self.analysis_thread.finished_signal.connect(self.on_analysis_finished)
        self.analysis_thread.error_signal.connect(self.on_analysis_error)
        self.analysis_thread.start()

    def on_progress(self, message, percent):
        logger.info(message)
        # Atualizar barra de progresso e status
        self.progress_bar.setValue(percent)
        
        current_lang = self.lang_combo.currentText()
        t = self.translations.get(current_lang, self.translations['Português'])
        
        if "sentimento" in message.lower() or "sentiment" in message.lower():
            self.status_label.setText(f"{t['analyzing_sentiments']}... {percent}%")
        else:
            # Traduzir a mensagem se possível
            translated_message = message
            for key, value in t.items():
                if value.lower() in message.lower():
                    translated_message = value
                    break
            self.status_label.setText(f"{translated_message}... {percent}%")

    def on_analysis_finished(self, success, stats, data):
        # Restaurar interface após análise
        self.btn_start.setEnabled(True)
        current_lang = self.lang_combo.currentText()
        t = self.translations.get(current_lang, self.translations['Português'])
        self.btn_start.setText(t['analyze'])
        self.btn_clear.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        if success:
            # ESCONDER MENSAGEM DE BOAS-VINDAS E MOSTRAR COMPONENTES
            self.hide_welcome_message()
            self.show_analysis_components()
            
            self.status_label.setText(t['analysis_complete'])
            logger.info(f"Estatísticas recebidas do backend: {stats}")
            
            self.current_stats = {
                'polarization': stats.get('polarization_score', 0),
                'posts': stats.get('total_posts', 0),
                'score_avg': stats.get('avg_score', 0),
                'comments_avg': stats.get('avg_comments', 0),
                'neutral_count': stats.get('neutral_posts', 0),
                'positive_count': stats.get('positive_posts', 0),
                'negative_count': stats.get('negative_posts', 0),
                'subreddit_category': stats.get('subreddit_category', 'default'),
                'polarization_components': stats.get('polarization_components', {})
            }
            
            logger.info(f"Estatísticas mapeadas para interface: {self.current_stats}")
            
            self.current_data = data
            
            # Extrair valores para atualizar a interface
            pol = self.current_stats['polarization']
            posts = self.current_stats['posts']
            score_avg = self.current_stats['score_avg']
            comments_avg = self.current_stats['comments_avg']
            neutro = self.current_stats['neutral_count']
            positivo = self.current_stats['positive_count']
            negativo = self.current_stats['negative_count']
            polarization_level = stats.get('polarization_level', '')
            
            self.update_metrics_and_chart(pol, posts, score_avg, comments_avg, neutro, positivo, negativo, polarization_level)
            
            # GERAR NUVEM DE PALAVRAS AUTOMATICAMENTE
            self.update_wordcloud()
            
            # --- RESTAURAR PREENCHIMENTO DA TABELA ---
            try:
                if not self.current_data.empty:
                    table_data = pd.DataFrame()
                    table_data['ID'] = self.current_data['id']
                    table_data['Título'] = self.current_data['title']
                    table_data['Autor'] = self.current_data['author']
                    table_data['Score'] = self.current_data['score']
                    # Garantir created_utc como datetime antes de formatar
                    try:
                        table_data['Data'] = pd.to_datetime(self.current_data['created_utc']).dt.strftime('%Y/%m/%d')
                    except Exception:
                        table_data['Data'] = self.current_data.get('created_utc', '')
                    table_data['Comentários'] = self.current_data['num_comments']
                    
                    def classify_sentiment(compound):
                        if compound > 0.05:
                            return 'Positivo'
                        elif compound < -0.05:
                            return 'Negativo'
                        else:
                            return 'Neutro'
                    
                    table_data['Sentimento'] = self.current_data['sentiment_compound'].apply(classify_sentiment)
                    
                    # Preservar URLs se existirem
                    if 'url' in self.current_data.columns:
                        self.current_data['url'] = self.current_data['url']
                    
                    model = PandasModel(table_data)
                    self.table_view.setModel(model)
                    self.set_table_column_widths()
            except Exception:
                # não bloquear a interface caso algo falhe aqui
                logger.exception("Falha ao popular a tabela")

            logger.info("Análise finalizada com sucesso.")
            self.btn_export.setEnabled(True)
        else:
            self.status_label.setText(t['analysis_failed'])
            logger.error("Análise finalizada com falha.")

    def on_analysis_error(self, message):
        logger.error(message)
        QMessageBox.critical(self, "Erro na Análise", message)
        
        # Restaurar interface em caso de erro
        self.btn_start.setEnabled(True)
        current_lang = self.lang_combo.currentText()
        t = self.translations.get(current_lang, self.translations['Português'])
        self.btn_start.setText(t['analyze'])
        self.btn_clear.setEnabled(True)
        self.btn_export.setEnabled(False)
        self.progress_bar.setVisible(False)
        self.status_label.setText(t['analysis_failed'])

    def handle_logout(self):
        """Trata o clique no botão de logoff"""
        current_lang = self.lang_combo.currentText()
        t = self.translations.get(current_lang, self.translations['Português'])
        
        # Mensagem de confirmação baseada no idioma
        msg_title = {
            'Português': 'Confirmar Saída',
            'Inglês': 'Confirm Logout',
            'Espanhol': 'Confirmar Salida'
        }.get(current_lang, 'Confirmar Saída')
        
        msg_text = {
            'Português': 'Deseja realmente sair?',
            'Inglês': 'Do you really want to logout?',
            'Espanhol': '¿Realmente desea salir?'
        }.get(current_lang, 'Deseja realmente sair?')
        
        # Botões baseados no idioma
        btn_yes = {
            'Português': 'Sim',
            'Inglês': 'Yes',
            'Espanhol': 'Sí'
        }.get(current_lang, 'Sim')
        
        btn_no = {
            'Português': 'Não',
            'Inglês': 'No',
            'Espanhol': 'No'
        }.get(current_lang, 'Não')
        
        # Criar e configurar a MessageBox
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle(msg_title)
        msg_box.setText(msg_text)
        msg_box.setIcon(QMessageBox.Question)
        msg_box.addButton(btn_yes, QMessageBox.YesRole)
        msg_box.addButton(btn_no, QMessageBox.NoRole)
        
        # Aplicar estilo consistente com o tema atual
        if self.dark_mode:
            msg_box.setStyleSheet(f"""
                QMessageBox {{
                    background-color: {COLOR_PANEL};
                    color: {COLOR_PRIMARY};
                }}
                QLabel {{
                    color: {COLOR_PRIMARY};
                }}
                QPushButton {{
                    background-color: {COLOR_BUTTON_BG};
                    color: {COLOR_PRIMARY};
                    border: 1px solid {COLOR_ACCENT};
                    border-radius: 4px;
                    padding: 5px 15px;
                    min-width: 60px;
                }}
                QPushButton:hover {{
                    background-color: {COLOR_BUTTON_HOVER};
                    border: 1px solid {COLOR_PRIMARY};
                }}
            """)
        else:
            msg_box.setStyleSheet(f"""
                QMessageBox {{
                    background-color: {COLOR_PANEL_LIGHT};
                    color: {COLOR_PRIMARY_LIGHT};
                }}
                QLabel {{
                    color: {COLOR_PRIMARY_LIGHT};
                }}
                QPushButton {{
                    background-color: {COLOR_BUTTON_BG_LIGHT};
                    color: {COLOR_PRIMARY_LIGHT};
                    border: 1px solid {COLOR_ACCENT_LIGHT};
                    border-radius: 4px;
                    padding: 5px 15px;
                    min-width: 60px;
                }}
                QPushButton:hover {{
                    background-color: {COLOR_BUTTON_HOVER_LIGHT};
                    border: 1px solid {COLOR_PRIMARY_LIGHT};
                }}
            """)
        
        response = msg_box.exec_()
        
        if response == 0:  # Sim
            self.close()  # Fecha a janela principal
            # Recriar a janela de login
            auth = AuthWindow()
            if auth.exec_() == QDialog.Accepted or auth.accepted_auth:
                # Se o login for bem sucedido, recriar a janela principal
                new_window = NexPolMainWindow()
                new_window.show()
            else:
                # Se o login for cancelado ou falhar, fecha o aplicativo
                QApplication.quit()

    def clear_all(self):
        # Limpa completamente a interface, resetando todos os campos
        try:
            # Limpa campos de entrada
            self.subreddit_input.clear()
            self.sample_spin.setValue(50)
            self.lang_combo.setCurrentIndex(0)
            
            # Reseta dados atuais
            self.current_stats = None
            self.current_data = pd.DataFrame()
            
            # Reseta métricas para valores iniciais
            self.update_metrics_and_chart(0, 0, 0, 0, 0, 0, 0, "")
            
            # Limpa a nuvem de palavras
            self.cloud_canvas.axes.clear()
            bg_color = 'black' if self.dark_mode else 'white'
            text_color = 'white' if self.dark_mode else 'black'
            self.cloud_canvas.figure.set_facecolor(bg_color)
            self.cloud_canvas.axes.set_facecolor(bg_color)
            self.cloud_canvas.axes.text(0.5, 0.5, "Sem dados para gerar nuvem", ha='center', va='center', transform=self.cloud_canvas.axes.transAxes)
            self.cloud_canvas.axes.axis('off')
            self.cloud_canvas.draw()
            
            # Limpa logs
            self.log_text.clear()
            
            # Resetar elementos de progresso
            self.progress_bar.setVisible(False)
            self.progress_bar.setValue(0)
            current_lang = self.lang_combo.currentText()
            t = self.translations.get(current_lang, self.translations['Português'])
            self.status_label.setText(t['ready'])
            
            # Restaurar texto do botão
            self.btn_start.setText(t['analyze'])
            self.btn_start.setEnabled(True)
            self.btn_clear.setEnabled(True)
            self.btn_export.setEnabled(False)

            # Resetar botão de idioma para Português
            if hasattr(self, 'language_button'):
                self.language_button.current_index = 0
                self.language_button.setText(self.language_button.languages[0])
                self.lang_combo.setCurrentIndex(0)
            
            # VOLTAR À TELA DE BOAS-VINDAS 
            self.hide_analysis_components()
            self.show_welcome_message()
            
            logger.info("Interface resetada completamente.")
            
        except Exception as e:
            logger.error(f"Erro ao limpar interface: {e}")
            QMessageBox.warning(self, "Erro", f"Ocorreu um erro ao limpar a interface: {str(e)}")

    def export_data(self):
        if self.current_data is None or self.current_data.empty:
            QMessageBox.warning(self, "Exportar Dados", "Nenhum dado para exportar.")
            return
        
        # Preparar dados para exportação (mesmo formato da tabela)
        if not self.current_data.empty:
            export_df = pd.DataFrame()
            export_df['ID'] = self.current_data['id']
            export_df['Título'] = self.current_data['title']
            export_df['Autor'] = self.current_data['author']
            export_df['Score'] = self.current_data['score']
            # Garantir created_utc como datetime antes de formatar
            try:
                export_df['Data'] = pd.to_datetime(self.current_data['created_utc']).dt.strftime('%Y/%m/%d')
            except Exception:
                export_df['Data'] = self.current_data.get('created_utc', '')
            export_df['Comentários'] = self.current_data['num_comments']
            
            # Classificar sentimento
            def classify_sentiment(compound):
                if compound > 0.05:
                    return 'Positivo'
                elif compound < -0.05:
                    return 'Negativo'
                else:
                    return 'Neutro'
            
            export_df['Sentimento'] = self.current_data['sentiment_compound'].apply(classify_sentiment)
        
        path, _ = QFileDialog.getSaveFileName(self, "Salvar CSV", "", "CSV Files (*.csv)")
        if path:
            try:
                export_df.to_csv(path, index=False, encoding='utf-8')
                QMessageBox.information(self, "Exportar Dados", f"Dados exportados com sucesso para:\n{path}")
                logger.info(f"Dados exportados para {path}")
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"Falha ao exportar dados:\n{str(e)}")
                logger.error(f"Erro ao exportar dados: {str(e)}")

def main():
    app = QApplication(sys.argv)

    # Autenticação
    auth = AuthWindow()
    result = auth.exec_()

    if result == QDialog.Accepted or auth.accepted_auth:
        window = NexPolMainWindow()
        window.show()
        sys.exit(app.exec_())
    else:
        sys.exit(0)

if __name__ == "__main__":
    main()