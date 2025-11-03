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
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QPointF, QObject, QAbstractTableModel, QVariant
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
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
COLOR_POSITIVE = "#4CAF50"          # Verde - sentimento positivo
COLOR_NEGATIVE = "#f44336"          # Vermelho - sentimento negativo
COLOR_NEUTRAL = "#9E9E9E"           # Cinza - sentimento neutro
COLOR_BUTTON_BG = "#2a2a2a"         # Cinza escuro - botões
COLOR_BUTTON_HOVER = "#3a3a3a"      # Cinza médio - hover botões
COLOR_PROGRESS = "#ffffff"          # Branco - barra de progresso

# PALETA DE CORES - TEMA CLARO
COLOR_BACKGROUND_LIGHT = "#ffffff"      # Branco - fundo principal
COLOR_PANEL_LIGHT = "#f5f5f5"           # Cinza muito claro - painéis
COLOR_PRIMARY_LIGHT = "#333333"         # Preto - texto principal e elementos
COLOR_SECONDARY_LIGHT = "#666666"       # Cinza médio - texto secundário
COLOR_ACCENT_LIGHT = "#dddddd"          # Cinza claro - bordas e separadores
COLOR_CARD_BG_LIGHT = "#f5f5f5"         # Cinza muito claro - fundo dos cards
COLOR_CARD_BORDER_LIGHT = "#cccccc"     # Cinza claro - borda dos cards
COLOR_POSITIVE_LIGHT = "#4CAF50"        # Verde - sentimento positivo
COLOR_NEGATIVE_LIGHT = "#f44336"        # Vermelho - sentimento negativo
COLOR_NEUTRAL_LIGHT = "#9E9E9E"         # Cinza - sentimento neutro
COLOR_BUTTON_BG_LIGHT = "#e0e0e0"       # Cinza claro - botões
COLOR_BUTTON_HOVER_LIGHT = "#d0d0d0"    # Cinza médio - hover botões
COLOR_PROGRESS_LIGHT = "#333333"        # Preto - barra de progresso

FONT_FAMILY = "Segoe UI"

class CommentsTableModel(QAbstractTableModel):
    def __init__(self, df=pd.DataFrame(), parent=None):
        super().__init__(parent)
        self._df = df

    def rowCount(self, parent=None):
        return len(self._df.index)

    def columnCount(self, parent=None):
        return len(self._df.columns)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return QVariant()
        
        if role == Qt.DisplayRole:
            value = self._df.iloc[index.row(), index.column()]
            return str(value)
        return QVariant()

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self._df.columns[section]
        
        if orientation == Qt.Vertical and role == Qt.DisplayRole:
            return str(section + 1)
            
        return QVariant()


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

    def plot_pie(self, data, labels, colors, bg_color, text_color):
        self.axes.clear()
        
        # Verifica se há dados válidos
        total = sum(data)
        if total == 0:
            data = [1]
            # Tentar obter tradução para "Sem dados"
            main_window = QApplication.instance().activeWindow()
            if hasattr(main_window, 'translations'):
                current_lang = main_window.lang_combo.currentText()
                t = main_window.translations.get(current_lang, main_window.translations['Português'])
                labels = [t.get('no_data', 'Sem dados')]
            else:
                labels = ["Sem dados"]
            colors = [COLOR_NEUTRAL]
            autopct = None
        else:
            autopct = '%1.1f%%'
        
        # Configurar cores do gráfico
        self.figure.set_facecolor(bg_color)
        self.axes.set_facecolor(bg_color)
        
        # Aumentar o tamanho da fonte para melhor legibilidade
        textprops = {'color': text_color, 'fontsize': 10}
        
        self.axes.pie(
            data, labels=labels, autopct=autopct, startangle=90, colors=colors,
            textprops=textprops
        )
        
        # Obter título traduzido
        main_window = QApplication.instance().activeWindow()
        if hasattr(main_window, 'translations'):
            current_lang = main_window.lang_combo.currentText()
            t = main_window.translations.get(current_lang, main_window.translations['Português'])
            if total == 0:
                title = f"{t.get('sentiment_distribution', 'Distribuição de Sentimentos')}\n({t.get('no_data', 'Sem dados disponíveis')})"
            else:
                title = t.get('sentiment_distribution', 'Distribuição de Sentimentos')
        else:
            if total == 0:
                title = "Distribuição de Sentimentos\n(Sem dados disponíveis)"
            else:
                title = "Distribuição de Sentimentos"
                
        self.axes.set_title(title, color=text_color, fontsize=14, pad=20)
        self.draw()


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
            if hasattr(self, 'btn_start') and self.btn_start.isEnabled():
                self.start_analysis()
        super().keyPressEvent(event)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("NEXPOL - Analisador de Polarização do Reddit")
        self.resize(1200, 800)
        
        self.processor = RedditDataProcessor()
        self.current_stats = None
        self.current_data = pd.DataFrame()
        self.current_comments_data = pd.DataFrame()  # NOVO: dados dos comentários
        self.dark_mode = True
        
        # Sistema de tradução
        self.translations = self.get_translations()

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0,0,0,0)
        main_layout.setSpacing(0)

        # Cabeçalho (permanece igual)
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

        # Botão de idioma
        self.language_button = LanguageButton(self)
        self.language_button.language_changed.connect(self.on_language_changed)
        header_layout.addWidget(self.language_button)

        # Botão de contraste
        self.contrast_button = ContrastButton(self)
        self.contrast_button.theme_toggled.connect(self.toggle_theme)
        header_layout.addWidget(self.contrast_button)

        # Botão de logoff
        self.logout_button = LogoutButton(self)
        self.logout_button.clicked.connect(self.handle_logout)
        header_layout.addWidget(self.logout_button)

        main_layout.addWidget(self.header)

        # Corpo principal
        body = QHBoxLayout()
        body.setContentsMargins(20,20,20,20)
        body.setSpacing(20)

        # Sidebar (permanece igual)
        sidebar_widget = QWidget()
        sidebar_widget.setMaximumWidth(350)
        sidebar = QVBoxLayout(sidebar_widget)
        sidebar.setSpacing(20)

        self.config_group = QGroupBox("Configuração")
        config_layout = QVBoxLayout()
        config_layout.setSpacing(15)

        # ... (configuração da sidebar permanece igual) ...

        # --- ÁREA PRINCIPAL (MODIFICADA) ---
        self.main_area_widget = QWidget()  
        self.main_area_layout = QVBoxLayout(self.main_area_widget) 
        self.main_area_layout.setSpacing(20)

        # Cards métricos (ATUALIZADO com comentários)
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(20)

        self.card_polarization = MetricCard("Polarização", "0.0000")
        self.card_posts = MetricCard("Posts", "0")
        self.card_comments_analyzed = MetricCard("Comentários Analisados", "0")  # NOVO CARD
        self.card_score = MetricCard("Score Médio", "0.0")
        self.card_comments = MetricCard("Comentários Médios", "0.0")

        cards_layout.addWidget(self.card_polarization)
        cards_layout.addWidget(self.card_posts)
        cards_layout.addWidget(self.card_comments_analyzed)  # NOVO
        cards_layout.addWidget(self.card_score)
        cards_layout.addWidget(self.card_comments)

        self.main_area_layout.addLayout(cards_layout)
        
        # Tabs (MODIFICADO - nova aba para comentários)
        self.tabs = QTabWidget()
        
        # Aba Nuvem de Palavras dos POSTS
        tab_cloud_posts = QWidget()
        tab_cloud_posts_layout = QVBoxLayout(tab_cloud_posts)
        tab_cloud_posts_layout.setContentsMargins(20,20,20,20)
        tab_cloud_posts_layout.setSpacing(10)

        self.title_cloud_posts = QLabel("Nuvem de Palavras - Posts")
        self.title_cloud_posts.setFont(QFont(FONT_FAMILY, 16, QFont.Bold))
        tab_cloud_posts_layout.addWidget(self.title_cloud_posts)

        self.btn_update_cloud_posts = QPushButton("Atualizar Nuvem dos Posts")
        self.btn_update_cloud_posts.clicked.connect(lambda: self.update_wordcloud('posts'))
        tab_cloud_posts_layout.addWidget(self.btn_update_cloud_posts)

        self.cloud_canvas_posts = WordCloudCanvas()
        tab_cloud_posts_layout.addWidget(self.cloud_canvas_posts)

        self.tabs.addTab(tab_cloud_posts, "Nuvem Posts")

        # Aba Nuvem de Palavras dos COMENTÁRIOS
        tab_cloud_comments = QWidget()
        tab_cloud_comments_layout = QVBoxLayout(tab_cloud_comments)
        tab_cloud_comments_layout.setContentsMargins(20,20,20,20)
        tab_cloud_comments_layout.setSpacing(10)

        self.title_cloud_comments = QLabel("Nuvem de Palavras - Comentários")
        self.title_cloud_comments.setFont(QFont(FONT_FAMILY, 16, QFont.Bold))
        tab_cloud_comments_layout.addWidget(self.title_cloud_comments)

        self.btn_update_cloud_comments = QPushButton("Atualizar Nuvem dos Comentários")
        self.btn_update_cloud_comments.clicked.connect(lambda: self.update_wordcloud('comments'))
        tab_cloud_comments_layout.addWidget(self.btn_update_cloud_comments)

        self.cloud_canvas_comments = WordCloudCanvas()
        tab_cloud_comments_layout.addWidget(self.cloud_canvas_comments)

        self.tabs.addTab(tab_cloud_comments, "Nuvem Comentários")

        # Aba Visualização
        tab_vis = QWidget()
        tab_vis_layout = QVBoxLayout(tab_vis)
        tab_vis_layout.setContentsMargins(20,20,20,20)
        tab_vis_layout.setSpacing(10)

        self.title_vis = QLabel("Visualização dos Sentimentos")
        self.title_vis.setFont(QFont(FONT_FAMILY, 16, QFont.Bold))
        tab_vis_layout.addWidget(self.title_vis)

        self.subtitle_vis = QLabel("Distribuição dos sentimentos nos posts e comentários analisados")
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

        # Aba Tabela de Posts
        tab_table_posts = QWidget()
        tab_table_posts_layout = QVBoxLayout(tab_table_posts)
        tab_table_posts_layout.setContentsMargins(20,20,20,20)
        tab_table_posts_layout.setSpacing(10)

        self.title_table_posts = QLabel("Tabela de Posts")
        self.title_table_posts.setFont(QFont(FONT_FAMILY, 16, QFont.Bold))
        tab_table_posts_layout.addWidget(self.title_table_posts)

        table_posts_container = QWidget()
        table_posts_container_layout = QVBoxLayout(table_posts_container)
        table_posts_container_layout.setContentsMargins(0, 0, 0, 0)
        
        self.table_view_posts = QTableView()
        self.table_view_posts.clicked.connect(self.on_table_posts_clicked)
        table_posts_container_layout.addWidget(self.table_view_posts)
        
        tab_table_posts_layout.addWidget(table_posts_container)

        self.tabs.addTab(tab_table_posts, "Tabela Posts")

        # NOVA ABA: Tabela de Comentários
        tab_table_comments = QWidget()
        tab_table_comments_layout = QVBoxLayout(tab_table_comments)
        tab_table_comments_layout.setContentsMargins(20,20,20,20)
        tab_table_comments_layout.setSpacing(10)

        self.title_table_comments = QLabel("Tabela de Comentários")
        self.title_table_comments.setFont(QFont(FONT_FAMILY, 16, QFont.Bold))
        tab_table_comments_layout.addWidget(self.title_table_comments)

        table_comments_container = QWidget()
        table_comments_container_layout = QVBoxLayout(table_comments_container)
        table_comments_container_layout.setContentsMargins(0, 0, 0, 0)
        
        self.table_view_comments = QTableView()
        table_comments_container_layout.addWidget(self.table_view_comments)
        
        tab_table_comments_layout.addWidget(table_comments_container)

        self.tabs.addTab(tab_table_comments, "Tabela Comentários")

        self.main_area_layout.addWidget(self.tabs)

        body.addWidget(sidebar_widget)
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
        self.update_metrics_and_chart(0,0,0,0,0,0,0,0, "")  # ATUALIZADO
        self.update_interface_language()

        self.show_welcome_message()

    def get_translations(self):
        translations = {
            'Português': {
                # ... (traduções existentes) ...
                
                # NOVAS TRADUÇÕES
                'comments_analyzed': 'Comentários Analisados',
                'wordcloud_posts': 'Nuvem de Palavras - Posts',
                'wordcloud_comments': 'Nuvem de Palavras - Comentários',
                'update_posts_cloud': 'Atualizar Nuvem dos Posts',
                'update_comments_cloud': 'Atualizar Nuvem dos Comentários',
                'comments_table': 'Tabela de Comentários',
                'comment_author': 'Autor',
                'comment_text': 'Texto',
                'comment_score': 'Score',
                'comment_sentiment': 'Sentimento',
                'comment_date': 'Data',
                'total_comments': 'total comentários'
            },
            'Inglês': {
                # ... (traduções existentes) ...
                
                # NEW TRANSLATIONS
                'comments_analyzed': 'Comments Analyzed',
                'wordcloud_posts': 'Word Cloud - Posts',
                'wordcloud_comments': 'Word Cloud - Comments',
                'update_posts_cloud': 'Update Posts Cloud',
                'update_comments_cloud': 'Update Comments Cloud',
                'comments_table': 'Comments Table',
                'comment_author': 'Author',
                'comment_text': 'Text',
                'comment_score': 'Score',
                'comment_sentiment': 'Sentiment',
                'comment_date': 'Date',
                'total_comments': 'total comments'
            },
            'Espanhol': {
                # ... (traduções existentes) ...
                
                # NUEVAS TRADUCCIONES
                'comments_analyzed': 'Comentarios Analizados',
                'wordcloud_posts': 'Nube de Palabras - Publicaciones',
                'wordcloud_comments': 'Nube de Palabras - Comentarios',
                'update_posts_cloud': 'Actualizar Nube de Publicaciones',
                'update_comments_cloud': 'Actualizar Nube de Comentarios',
                'comments_table': 'Tabla de Comentarios',
                'comment_author': 'Autor',
                'comment_text': 'Texto',
                'comment_score': 'Puntuación',
                'comment_sentiment': 'Sentimiento',
                'comment_date': 'Fecha',
                'total_comments': 'total comentarios'
            }
        }
        return translations

    def update_interface_language(self):
        current_lang = self.lang_combo.currentText()
        t = self.translations.get(current_lang, self.translations['Português'])
        
        # ... (atualizações existentes) ...
        
        # NOVAS ATUALIZAÇÕES
        self.card_comments_analyzed.title_label.setText(t['comments_analyzed'])
        
        # Abas
        self.tabs.setTabText(0, t['wordcloud_posts'])
        self.tabs.setTabText(1, t['wordcloud_comments'])
        self.tabs.setTabText(2, t['visualization'])
        self.tabs.setTabText(3, t['table'])
        self.tabs.setTabText(4, t['comments_table'])
        
        self.title_cloud_posts.setText(t['wordcloud_posts'])
        self.title_cloud_comments.setText(t['wordcloud_comments'])
        self.title_table_comments.setText(t['comments_table'])
        
        self.btn_update_cloud_posts.setText(t['update_posts_cloud'])
        self.btn_update_cloud_comments.setText(t['update_comments_cloud'])
        
        # Atualizar textos secundários
        self.card_comments_analyzed.set_secondary_text(t['total_comments'])

    def on_language_changed(self, language):
        """Handler para o sinal do LanguageButton: atualiza o combo de idioma e tooltips."""
        try:
            index = self.lang_combo.findText(language)
            if index >= 0:
                self.lang_combo.setCurrentIndex(index)
                # update_interface_language será chamado automaticamente pelo signal do combo
                if hasattr(self, 'logout_button'):
                    self.logout_button.update_language(language)
        except Exception as e:
            logger.error(f"Erro ao mudar idioma: {e}")

    def update_wordcloud(self, source='posts'):
        """Atualiza a nuvem de palavras para posts ou comentários"""
        try:
            if source == 'posts':
                data = self.current_data
                text_column = 'title'
                canvas = self.cloud_canvas_posts
            else:  # comments
                data = self.current_comments_data
                text_column = 'comment_body'
                canvas = self.cloud_canvas_comments
            
            if data is None or data.empty:
                logger.warning(f"Nenhum dado disponível para gerar nuvem de {source}")
                canvas.axes.clear()
                current_lang = self.lang_combo.currentText()
                t = self.translations.get(current_lang, self.translations['Português'])
                bg_color = 'black' if self.dark_mode else 'white'
                text_color = 'white' if self.dark_mode else 'black'
                canvas.figure.set_facecolor(bg_color)
                canvas.axes.set_facecolor(bg_color)
                canvas.axes.text(0.5, 0.5, t['no_data'], ha='center', va='center', 
                              transform=canvas.axes.transAxes, fontsize=14, color=text_color)
                canvas.axes.axis('off')
                canvas.draw()
                return
            
            # Coletar todo o texto
            all_text = " ".join(data[text_column].astype(str).tolist())
            
            if not all_text or len(all_text.strip()) < 10:
                logger.warning(f"Texto insuficiente para gerar nuvem de {source}")
                return
            
            # Determinar cor de fundo baseada no tema
            bg_color = 'black' if self.dark_mode else 'white'
            
            # Atualizar a nuvem de palavras
            canvas.plot_wordcloud(all_text, bg_color=bg_color, max_words=100)
            
            logger.info(f"Nuvem de palavras de {source} atualizada com sucesso")
            
        except Exception as e:
            logger.error(f"Erro ao atualizar nuvem de {source}: {str(e)}")

    def update_metrics_and_chart(self, polarization, posts, comments_analyzed, score_avg, comments_avg, neutro, positivo, negativo, polarization_level=""):
        # Atualiza cards
        current_lang = self.lang_combo.currentText()
        t = self.translations.get(current_lang, self.translations['Português'])
        
        # Polarização
        self.card_polarization.set_value(f"{polarization:.4f}")
        self.card_polarization.set_secondary_text("")  
        self.card_polarization.set_polarization_level(polarization_level)
        
        # Posts
        self.card_posts.set_value(f"{posts}")
        self.card_posts.set_secondary_text(t['analyzed'])
        
        # NOVO: Comentários analisados
        self.card_comments_analyzed.set_value(f"{comments_analyzed}")
        self.card_comments_analyzed.set_secondary_text(t['total_comments'])
        
        # Score médio
        self.card_score.set_value(f"{score_avg:.1f}")
        self.card_score.set_secondary_text(t['upvotes'])
        
        # Comentários médios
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

    def on_analysis_finished(self, success, stats, data):
        # Restaurar interface após análise
        self.btn_start.setEnabled(True)
        current_lang = self.lang_combo.currentText()
        t = self.translations.get(current_lang, self.translations['Português'])
        self.btn_start.setText(t['analyze'])
        self.btn_clear.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        if success:
            self.hide_welcome_message()
            self.show_analysis_components()
            
            self.status_label.setText(t['analysis_complete'])
            logger.info(f"Estatísticas recebidas do backend: {stats}")
            
            # ATUALIZADO: Incluir dados de comentários
            self.current_stats = {
                'polarization': stats.get('polarization_score', 0),
                'posts': stats.get('total_posts', 0),
                'comments_analyzed': stats.get('total_comments_analyzed', 0),  # NOVO
                'score_avg': stats.get('avg_score', 0),
                'comments_avg': stats.get('avg_comments', 0),
                'neutral_count': stats.get('neutral_posts', 0),
                'positive_count': stats.get('positive_posts', 0),
                'negative_count': stats.get('negative_posts', 0),
                'avg_comment_sentiment': stats.get('avg_comment_sentiment', 0),  # NOVO
                'subreddit_category': stats.get('subreddit_category', 'default'),
                'polarization_components': stats.get('polarization_components', {})
            }
            
            logger.info(f"Estatísticas mapeadas para interface: {self.current_stats}")
            
            self.current_data = data
            
            # EXTRAIR DADOS DOS COMENTÁRIOS
            self.current_comments_data = self.extract_comments_data(data)
            
            # Extrair valores para atualizar a interface
            pol = self.current_stats['polarization']
            posts = self.current_stats['posts']
            comments_analyzed = self.current_stats['comments_analyzed']  # NOVO
            score_avg = self.current_stats['score_avg']
            comments_avg = self.current_stats['comments_avg']
            neutro = self.current_stats['neutral_count']
            positivo = self.current_stats['positive_count']
            negativo = self.current_stats['negative_count']
            polarization_level = stats.get('polarization_level', '')
            
            self.update_metrics_and_chart(pol, posts, comments_analyzed, score_avg, comments_avg, neutro, positivo, negativo, polarization_level)
            
            # GERAR NUVENS DE PALAVRAS AUTOMATICAMENTE
            self.update_wordcloud('posts')
            self.update_wordcloud('comments')
            
            # PREPARAR DADOS PARA AS TABELAS
            self.update_posts_table()
            self.update_comments_table()
            
            logger.info("Análise finalizada com sucesso.")
            self.btn_export.setEnabled(True)
        else:
            self.status_label.setText(t['analysis_failed'])
            logger.error("Análise finalizada com falha.")

    def extract_comments_data(self, posts_data):
        """Extrai e formata dados dos comentários para análise"""
        try:
            comments_list = []
            
            for _, post in posts_data.iterrows():
                if 'comments' in post and post['comments']:
                    for comment in post['comments']:
                        comments_list.append({
                            'post_id': post['id'],
                            'post_title': post['title'],
                            'comment_id': comment.get('comment_id', ''),
                            'comment_author': comment.get('comment_author', ''),
                            'comment_body': comment.get('comment_body', ''),
                            'comment_score': comment.get('comment_score', 0),
                            'comment_created_utc': comment.get('comment_created_utc', ''),
                            'sentiment': self.classify_comment_sentiment(comment.get('comment_body', ''))
                        })
            
            return pd.DataFrame(comments_list)
            
        except Exception as e:
            logger.error(f"Erro ao extrair dados dos comentários: {e}")
            return pd.DataFrame()

    def classify_comment_sentiment(self, text):
        """Classifica o sentimento de um comentário"""
        try:
            sentiment = self.processor.analyze_sentiment(str(text))
            compound = sentiment['compound']
            
            if compound > 0.05:
                return 'Positivo'
            elif compound < -0.05:
                return 'Negativo'
            else:
                return 'Neutro'
        except:
            return 'Neutro'

    def update_posts_table(self):
        """Atualiza a tabela de posts"""
        if not self.current_data.empty:
            table_data = pd.DataFrame()
            table_data['ID'] = self.current_data['id']
            table_data['Título'] = self.current_data['title']
            table_data['Autor'] = self.current_data['author']
            table_data['Score'] = self.current_data['score']
            table_data['Data'] = self.current_data['created_utc'].dt.strftime('%Y/%m/%d')
            table_data['Comentários'] = self.current_data['num_comments']
            
            # Classificar sentimento baseado no compound score
            def classify_sentiment(compound):
                if compound > 0.05:
                    return 'Positivo'
                elif compound < -0.05:
                    return 'Negativo'
                else:
                    return 'Neutro'
            
            table_data['Sentimento'] = self.current_data['sentiment_compound'].apply(classify_sentiment)
            
            # MANTER AS URLs ORIGINAIS para uso na coluna de ações
            self.current_data['url'] = self.current_data['url']
            
            # Atualiza tabela
            model = PandasModel(table_data)
            self.table_view_posts.setModel(model)
            self.set_table_column_widths(self.table_view_posts)
            
        else:
            empty_df = pd.DataFrame(columns=['ID', 'Título', 'Autor', 'Score', 'Data', 'Comentários', 'Sentimento'])
            model = PandasModel(empty_df)
            self.table_view_posts.setModel(model)
            self.set_table_column_widths(self.table_view_posts)

    def update_comments_table(self):
        """Atualiza a tabela de comentários"""
        if not self.current_comments_data.empty:
            table_data = pd.DataFrame()
            table_data['Post ID'] = self.current_comments_data['post_id']
            table_data['Post Título'] = self.current_comments_data['post_title']
            table_data['Autor'] = self.current_comments_data['comment_author']
            table_data['Comentário'] = self.current_comments_data['comment_body'].str[:100] + '...'
            table_data['Score'] = self.current_comments_data['comment_score']
            table_data['Data'] = pd.to_datetime(self.current_comments_data['comment_created_utc']).dt.strftime('%Y/%m/%d')
            table_data['Sentimento'] = self.current_comments_data['sentiment']
            
            # Atualiza tabela
            model = CommentsTableModel(table_data)
            self.table_view_comments.setModel(model)
            self.set_comments_table_column_widths()
            
        else:
            empty_df = pd.DataFrame(columns=['Post ID', 'Post Título', 'Autor', 'Comentário', 'Score', 'Data', 'Sentimento'])
            model = CommentsTableModel(empty_df)
            self.table_view_comments.setModel(model)
            self.set_comments_table_column_widths()

    def set_table_column_widths(self, table_view):
        """Define larguras fixas para a tabela de posts"""
        column_widths = {
            0: 80,   # ID
            1: 300,  # Título
            2: 120,  # Autor
            3: 70,   # Score
            4: 100,  # Data
            5: 110,  # Comentários
            6: 100,  # Sentimento
        }
        
        for column, width in column_widths.items():
            table_view.setColumnWidth(column, width)
        
        table_view.verticalHeader().setVisible(True)
        table_view.horizontalHeader().setSectionResizeMode(1)  # Interactive

    def set_comments_table_column_widths(self):
        """Define larguras fixas para a tabela de comentários"""
        column_widths = {
            0: 80,   # Post ID
            1: 200,  # Post Título
            2: 100,  # Autor
            3: 300,  # Comentário
            4: 70,   # Score
            5: 100,  # Data
            6: 100,  # Sentimento
        }
        
        for column, width in column_widths.items():
            self.table_view_comments.setColumnWidth(column, width)
        
        self.table_view_comments.verticalHeader().setVisible(True)
        self.table_view_comments.horizontalHeader().setSectionResizeMode(3)  # Interactive para comentário

    def on_table_posts_clicked(self, index):
        """Manipula clique na tabela de posts"""
        if index.column() == self.table_view_posts.model().columnCount() - 1:
            row = index.row()
            
            if not self.current_data.empty and row < len(self.current_data):
                url = self.current_data.iloc[row]['url']
                
                clipboard = QApplication.clipboard()
                clipboard.setText(url)
                
                current_lang = self.lang_combo.currentText()
                t = self.translations.get(current_lang, self.translations['Português'])
                
                QMessageBox.information(self, t.get('copy_url', 'URL Copiada'), 
                                      f"{t.get('url_copied', 'URL copiada para a área de transferência')}:\n{url}")
                
                logger.info(f"URL copiada: {url}")

    def export_data(self):
        """Exporta dados de posts e comentários"""
        if self.current_data is None or self.current_data.empty:
            QMessageBox.warning(self, "Exportar Dados", "Nenhum dado para exportar.")
            return
        
        # Preparar dados para exportação
        if not self.current_data.empty:
            # Exportar posts
            export_posts_df = pd.DataFrame()
            export_posts_df['ID'] = self.current_data['id']
            export_posts_df['Título'] = self.current_data['title']
            export_posts_df['Autor'] = self.current_data['author']
            export_posts_df['Score'] = self.current_data['score']
            export_posts_df['Data'] = self.current_data['created_utc'].dt.strftime('%Y/%m/%d')
            export_posts_df['Comentários'] = self.current_data['num_comments']
            export_posts_df['URL'] = self.current_data['url']
            
            def classify_sentiment(compound):
                if compound > 0.05:
                    return 'Positivo'
                elif compound < -0.05:
                    return 'Negativo'
                else:
                    return 'Neutro'
            
            export_posts_df['Sentimento'] = self.current_data['sentiment_compound'].apply(classify_sentiment)
            
            # Exportar comentários se disponíveis
            export_comments_df = pd.DataFrame()
            if not self.current_comments_data.empty:
                export_comments_df['Post ID'] = self.current_comments_data['post_id']
                export_comments_df['Post Título'] = self.current_comments_data['post_title']
                export_comments_df['Autor'] = self.current_comments_data['comment_author']
                export_comments_df['Comentário'] = self.current_comments_data['comment_body']
                export_comments_df['Score'] = self.current_comments_data['comment_score']
                export_comments_df['Data'] = pd.to_datetime(self.current_comments_data['comment_created_utc']).dt.strftime('%Y/%m/%d')
                export_comments_df['Sentimento'] = self.current_comments_data['sentiment']
        
        path, _ = QFileDialog.getSaveFileName(self, "Salvar CSV", "", "CSV Files (*.csv)")
        if path:
            try:
                # Salvar posts
                export_posts_df.to_csv(path, index=False, encoding='utf-8')
                
                # Salvar comentários em arquivo separado
                if not export_comments_df.empty:
                    comments_path = path.replace('.csv', '_comentarios.csv')
                    export_comments_df.to_csv(comments_path, index=False, encoding='utf-8')
                    QMessageBox.information(self, "Exportar Dados", 
                                          f"Dados exportados com sucesso:\n{path}\n{comments_path}")
                else:
                    QMessageBox.information(self, "Exportar Dados", f"Dados exportados com sucesso para:\n{path}")
                
                logger.info(f"Dados exportados para {path}")
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"Falha ao exportar dados:\n{str(e)}")
                logger.error(f"Erro ao exportar dados: {str(e)}")

    def clear_all(self):
        """Limpa completamente a interface"""
        try:
            # Limpa campos de entrada
            self.subreddit_input.clear()
            self.sample_spin.setValue(50)
            self.lang_combo.setCurrentIndex(0)
            
            # Reseta dados atuais
            self.current_stats = None
            self.current_data = pd.DataFrame()
            self.current_comments_data = pd.DataFrame()
            
            # Reseta métricas para valores iniciais
            self.update_metrics_and_chart(0, 0, 0, 0, 0, 0, 0, 0, "")
            
            # Limpa as nuvens de palavras
            for canvas in [self.cloud_canvas_posts, self.cloud_canvas_comments]:
                canvas.axes.clear()
                bg_color = 'black' if self.dark_mode else 'white'
                text_color = 'white' if self.dark_mode else 'black'
                canvas.figure.set_facecolor(bg_color)
                canvas.axes.set_facecolor(bg_color)
                canvas.axes.axis('off')
                canvas.draw()
            
            # Limpa tabelas
            empty_posts_df = pd.DataFrame(columns=['ID', 'Título', 'Autor', 'Score', 'Data', 'Comentários', 'Sentimento'])
            empty_comments_df = pd.DataFrame(columns=['Post ID', 'Post Título', 'Autor', 'Comentário', 'Score', 'Data', 'Sentimento'])
            
            model_posts = PandasModel(empty_posts_df)
            model_comments = CommentsTableModel(empty_comments_df)
            
            self.table_view_posts.setModel(model_posts)
            self.table_view_comments.setModel(model_comments)
            
            self.set_table_column_widths(self.table_view_posts)
            self.set_comments_table_column_widths()
            
            # Limpa logs
            self.log_text.clear()
        except Exception as e:
            logger.error(f"Erro ao limpar interface: {e}")
            QMessageBox.warning(self, "Erro", f"Ocorreu um erro ao limpar a interface: {str(e)}")