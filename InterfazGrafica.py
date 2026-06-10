import queue
import sys
import threading
from collections import deque
from serial.tools import list_ports 

import matplotlib
matplotlib.use("QtAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas

import time
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QColor, QPalette
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QFrame, QGridLayout,
    QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QPushButton, QScrollBar, QSizePolicy, QSlider, QTextEdit,
    QVBoxLayout, QWidget,
)

import SerialCatcher
import DataLogger as DL

# ── Paleta global ────────────────────────────────────────────────────────────
DARK_BG      = "#0D0F14"
PANEL_BG     = "#141720"
BORDER       = "#252A38"
ACCENT_CYAN  = "#00E5C8"
ACCENT_RED   = "#FF4C6A"
ACCENT_AMBER = "#FFB830"
ACCENT_BLUE  = "#4C8EFF"
TEXT_PRIMARY = "#E8EAF0"
TEXT_MUTED   = "#6B7280"
TEXT_LABEL   = "#9CA3AF"

STYLE_SHEET = f"""
QMainWindow, QDialog, QWidget {{
    background-color: {DARK_BG};
    color: {TEXT_PRIMARY};
    font-family: "JetBrains Mono", "Consolas", monospace;
    font-size: 12px;
}}

/* ── Inputs ──────────────────────── */
QLineEdit {{
    background-color: {PANEL_BG};
    border: 1px solid {BORDER};
    border-radius: 4px;
    color: {TEXT_PRIMARY};
    padding: 4px 8px;
    selection-background-color: {ACCENT_CYAN};
    selection-color: {DARK_BG};
}}
QLineEdit:focus {{
    border-color: {ACCENT_CYAN};
}}

/* ── Botones ─────────────────────── */
QPushButton {{
    background-color: {PANEL_BG};
    border: 1px solid {BORDER};
    border-radius: 4px;
    color: {TEXT_PRIMARY};
    padding: 5px 14px;
    min-width: 80px;
}}
QPushButton:hover {{
    border-color: {ACCENT_CYAN};
    color: {ACCENT_CYAN};
}}
QPushButton:pressed {{
    background-color: {BORDER};
}}
QPushButton#btnEnviar {{
    border-color: {ACCENT_CYAN};
    color: {ACCENT_CYAN};
    font-weight: bold;
}}
QPushButton#btnConectar {{
    border-color: {ACCENT_CYAN};
    color: {ACCENT_CYAN};
    font-weight: bold;
    min-width: 140px;
    padding: 8px 20px;
}}
QPushButton#btnStart {{
    border-color: #3DDC84;
    color: #3DDC84;
}}
QPushButton#btnStop {{
    border-color: {ACCENT_RED};
    color: {ACCENT_RED};
}}
QPushButton#btnReconectar {{
    border-color: {ACCENT_AMBER};
    color: {ACCENT_AMBER};
}}

/* ── Labels ──────────────────────── */
QLabel {{
    color: {TEXT_LABEL};
}}
QLabel#labelTitle {{
    color: {ACCENT_CYAN};
    font-size: 18px;
    font-weight: bold;
    letter-spacing: 3px;
}}
QLabel#labelSubtitle {{
    color: {TEXT_MUTED};
    font-size: 10px;
    letter-spacing: 2px;
}}
QLabel#labelPromedio {{
    color: {ACCENT_CYAN};
    font-size: 13px;
    font-weight: bold;
}}
QLabel#labelStatus {{
    color: {TEXT_MUTED};
    font-size: 10px;
}}

/* ── CheckBox ────────────────────── */
QCheckBox {{
    color: {TEXT_LABEL};
    spacing: 6px;
}}
QCheckBox::indicator {{
    width: 14px;
    height: 14px;
    border: 1px solid {BORDER};
    border-radius: 3px;
    background-color: {PANEL_BG};
}}
QCheckBox::indicator:checked {{
    background-color: {ACCENT_CYAN};
    border-color: {ACCENT_CYAN};
}}

/* ── Slider ──────────────────────── */
QSlider::groove:horizontal {{
    height: 4px;
    background: {BORDER};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {ACCENT_CYAN};
    border: none;
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}}
QSlider::sub-page:horizontal {{
    background: {ACCENT_CYAN};
    border-radius: 2px;
}}

/* ── GroupBox ────────────────────── */
QGroupBox {{
    border: 1px solid {BORDER};
    border-radius: 6px;
    margin-top: 18px;
    padding-top: 6px;
    color: {TEXT_MUTED};
    font-size: 10px;
    letter-spacing: 1px;
    text-transform: uppercase;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 10px;
    top: 4px;
}}

/* ── Log ─────────────────────────── */
QTextEdit {{
    background-color: {PANEL_BG};
    border: 1px solid {BORDER};
    border-radius: 4px;
    color: #7CFFD4;
    font-family: "JetBrains Mono", "Consolas", monospace;
    font-size: 11px;
    selection-background-color: {ACCENT_CYAN};
    selection-color: {DARK_BG};
}}

/* ── Scrollbar ───────────────────── */
QScrollBar:vertical {{
    background: {PANEL_BG};
    width: 6px;
}}
QScrollBar::handle:vertical {{
    background: {BORDER};
    border-radius: 3px;
    min-height: 20px;
}}

/* ── Separadores ─────────────────── */
QFrame[frameShape="4"], QFrame[frameShape="5"] {{
    color: {BORDER};
}}
"""


def make_separator(vertical=False):
    sep = QFrame()
    sep.setFrameShape(QFrame.Shape.VLine if vertical else QFrame.Shape.HLine)
    return sep


# ═══════════════════════════════════════════════════════════════════════════════
# Ventana de Conexión
# ═══════════════════════════════════════════════════════════════════════════════
class VentanaConexion(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Monitor Serial — Configuración")
        self.setMinimumWidth(480)
        self.setStyleSheet(STYLE_SHEET)

        self.puerto   = None
        self.maxC     = None
        self.minC     = None
        self.umbral   = None
        self.promAmo  = None

        root_layout = QVBoxLayout(self)
        root_layout.setSpacing(0)
        root_layout.setContentsMargins(28, 24, 28, 24)

        # Encabezado
        header = QVBoxLayout()
        header.setSpacing(2)
        lbl_title = QLabel("MONITOR SERIAL")
        lbl_title.setObjectName("labelTitle")
        lbl_sub   = QLabel("CONFIGURACIÓN DE CONEXIÓN")
        lbl_sub.setObjectName("labelSubtitle")
        header.addWidget(lbl_title)
        header.addWidget(lbl_sub)
        root_layout.addLayout(header)
        root_layout.addSpacing(20)
        root_layout.addWidget(make_separator())
        root_layout.addSpacing(20)

        # Formulario
        form = QGridLayout()
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(14)

        def row(label_text, widget, r):
            lbl = QLabel(label_text)
            form.addWidget(lbl, r, 0, Qt.AlignmentFlag.AlignRight)
            form.addWidget(widget, r, 1)

        self.campo_com = QComboBox()
        puertos = list_ports.comports()
        for puerto in puertos: 
            self.campo_com.addItem(puerto.device)

        self.campo_max = QLineEdit("1000")
        self.campo_min = QLineEdit("0")
        row("Puerto COM", self.campo_com, 0)
        row("Valor máximo", self.campo_max, 1)
        row("Valor mínimo", self.campo_min, 2)

        root_layout.addLayout(form)
        root_layout.addSpacing(18)

        # Promedio móvil
        grp_prom = QGroupBox("Promedio Móvil")
        prom_layout = QVBoxLayout(grp_prom)
        prom_layout.setSpacing(10)

        self.checkUmbral = QCheckBox("Usar límite por promedio móvil")
        prom_layout.addWidget(self.checkUmbral)

        slider_row = QHBoxLayout()
        lbl_slider = QLabel("Ventana:")
        lbl_slider.setFixedWidth(70)
        self.promVar = QSlider(Qt.Orientation.Horizontal)
        self.promVar.setRange(1, 500)
        self.promVar.setValue(50)
        self.lbl_prom_val = QLabel("50")
        self.lbl_prom_val.setFixedWidth(36)
        self.lbl_prom_val.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.promVar.valueChanged.connect(
            lambda v: self.lbl_prom_val.setText(str(v))
        )
        slider_row.addWidget(lbl_slider)
        slider_row.addWidget(self.promVar)
        slider_row.addWidget(self.lbl_prom_val)
        prom_layout.addLayout(slider_row)

        root_layout.addWidget(grp_prom)
        root_layout.addSpacing(24)

        # Botón conectar
        btn = QPushButton("CONECTAR")
        btn.setObjectName("btnConectar")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(self.conectar)
        root_layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignHCenter)

    def conectar(self):
        self.puerto  = self.campo_com.currentText()
        self.maxC    = int(self.campo_max.text())
        self.minC    = int(self.campo_min.text())
        self.umbral  = self.checkUmbral.isChecked()
        self.promAmo = self.promVar.value()
        self.accept()

    def iniciar(self):
        if self.exec() == QDialog.DialogCode.Accepted:
            return self.puerto, self.maxC, self.minC, self.umbral, self.promAmo
        return None, None, None, None, None


# ═══════════════════════════════════════════════════════════════════════════════
# Ventana Principal
# ═══════════════════════════════════════════════════════════════════════════════
class MiVentana(QMainWindow):

    reconectar_solicitado = pyqtSignal()  # ← avisa al loop principal

    def __init__(self, puerto, maxC, minC, umbral, promAmo):
        super().__init__()
        self.setWindowTitle("Monitor Serial")
        self.setMinimumSize(1020, 640)
        self.setStyleSheet(STYLE_SHEET)

        # ── Estado ────────────────────────────────────────────────────────────
        self.corriendo     = True
        self._reconectando = False
        self.limit         = 300
        self.averageUmbral = 0.0
        self.datos         = deque(maxlen=500)
        self.queue         = queue.Queue()
        self.promSize      = promAmo

        if umbral:
            self.umbralType = "Promedio"
            self.limit      = 0
        else:
            self.umbralType = "Limite"

        # Logger
        self.logger = DL.DataLogger(modo='continuo', limit=self.limit)

        # Comunicación Serial
        umbralMode = 1 if self.umbralType == "Promedio" else 0
        self.SC = SerialCatcher.serialCatcher(puerto, 9600, self.promSize, umbralMode)
        try:
            self.SC.openConection()
        except Exception as e:
            # Marcar como reconexión para que closeEvent no llame sys.exit()
            self._reconectando = True
            from PyQt6.QtWidgets import QMessageBox
            msg = QMessageBox()
            msg.setStyleSheet(STYLE_SHEET)
            msg.setWindowTitle("Error de conexión")
            msg.setIcon(QMessageBox.Icon.Critical)
            msg.setText(f"No se pudo conectar al puerto <b>{puerto}</b>.")
            msg.setInformativeText(
                f"Verifica que el dispositivo esté conectado y que el puerto sea correcto.\n\n{e}"
            )
            msg.setStandardButtons(QMessageBox.StandardButton.Ok)
            msg.exec()
            self.reconectar_solicitado.emit()
            # Programar el cierre para después de que __init__ termine
            QTimer.singleShot(0, self.close)
            return

        # ── Layout raíz ───────────────────────────────────────────────────────
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(14, 14, 14, 14)
        main_layout.setSpacing(12)

        # Panel izquierdo (controles + log)
        left_panel = QVBoxLayout()
        left_panel.setSpacing(10)

        # Panel derecho (gráfica)
        right_panel = QVBoxLayout()
        right_panel.setSpacing(8)

        main_layout.addLayout(left_panel, stretch=0)
        main_layout.addWidget(make_separator(vertical=True))
        main_layout.addLayout(right_panel, stretch=1)

        # ── PANEL IZQUIERDO ───────────────────────────────────────────────────

        # Encabezado pequeño
        lbl_title = QLabel("MONITOR SERIAL")
        lbl_title.setObjectName("labelTitle")
        lbl_title.setFont(QFont("JetBrains Mono", 13, QFont.Weight.Bold))
        left_panel.addWidget(lbl_title)

        # Indicador de promedio
        self.label_promedio = QLabel("Promedio móvil: 0.00")
        self.label_promedio.setObjectName("labelPromedio")
        left_panel.addWidget(self.label_promedio)

        left_panel.addWidget(make_separator())

        # Botón reconectar
        btn_reconectar = QPushButton("⟳  Reconectar")
        btn_reconectar.setObjectName("btnReconectar")
        btn_reconectar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_reconectar.setToolTip("Cierra la sesión, resetea Arduino y reabre la configuración")
        btn_reconectar.clicked.connect(self.solicitar_reconexion)
        left_panel.addWidget(btn_reconectar)

        # ── Grupo: Señal ──────────────────────────────────────────────────────
        grp_signal = QGroupBox("Señal")
        sig_layout = QGridLayout(grp_signal)
        sig_layout.setSpacing(8)

        sig_layout.addWidget(QLabel("Límite:"), 0, 0)
        self.campo_texto = QLineEdit("300")
        self.campo_texto.setFixedWidth(80)
        sig_layout.addWidget(self.campo_texto, 0, 1)

        btn_enviar = QPushButton("Enviar")
        btn_enviar.setObjectName("btnEnviar")
        btn_enviar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_enviar.clicked.connect(self.enviar_manual)
        sig_layout.addWidget(btn_enviar, 0, 2)

        left_panel.addWidget(grp_signal)

        # ── Grupo: Muestreo ───────────────────────────────────────────────────
        grp_muestreo = QGroupBox("Muestreo")
        mues_layout  = QVBoxLayout(grp_muestreo)
        mues_layout.setSpacing(8)

        btn_row = QHBoxLayout()
        self.buttonStart  = QPushButton("▶ Iniciar")
        self.buttonFinish = QPushButton("■ Detener")
        self.buttonStart.setObjectName("btnStart")
        self.buttonFinish.setObjectName("btnStop")
        self.buttonStart.setCursor(Qt.CursorShape.PointingHandCursor)
        self.buttonFinish.setCursor(Qt.CursorShape.PointingHandCursor)
        self.buttonStart.clicked.connect(self.iniciar_muestreo)
        self.buttonFinish.clicked.connect(self.detener_muestreo)
        btn_row.addWidget(self.buttonStart)
        btn_row.addWidget(self.buttonFinish)
        mues_layout.addLayout(btn_row)

        self.modo_umbral_var = QCheckBox("Muestreo por Umbral")
        self.modo_umbral_var.stateChanged.connect(self.cambiar_modo)
        mues_layout.addWidget(self.modo_umbral_var)

        left_panel.addWidget(grp_muestreo)

        # ── Log ───────────────────────────────────────────────────────────────
        grp_log = QGroupBox("Log en Vivo")
        log_layout = QVBoxLayout(grp_log)
        log_layout.setContentsMargins(6, 6, 6, 6)

        self.area_log = QTextEdit()
        self.area_log.setReadOnly(True)
        self.area_log.setFixedWidth(200)
        self.area_log.setMinimumHeight(200)
        log_layout.addWidget(self.area_log)

        left_panel.addWidget(grp_log, stretch=1)
        left_panel.addStretch()

        # ── PANEL DERECHO: Gráfica ─────────────────────────────────────────────
        plt.style.use("dark_background")
        self.fig, self.ax = plt.subplots(figsize=(8, 5))
        self.fig.patch.set_facecolor(PANEL_BG)
        self.ax.set_facecolor(DARK_BG)
        self.ax.tick_params(colors=TEXT_MUTED, labelsize=9)
        for spine in self.ax.spines.values():
            spine.set_edgecolor(BORDER)
        self.ax.set_title("Señal Arduino", color=TEXT_LABEL,
                          fontsize=11, fontfamily="monospace", pad=10)
        self.ax.set_ylim(minC, maxC)
        self.ax.set_xlim(0, 500)
        self.ax.grid(True, color=BORDER, linewidth=0.5, alpha=0.6)

        self.linea,                = self.ax.plot([], [], color=ACCENT_CYAN, linewidth=1.2, label="Señal")
        self.linea_limite,         = self.ax.plot([], [], color=ACCENT_RED,   linestyle="--", linewidth=1.0, label="Límite")
        self.linea_limite_azul,    = self.ax.plot([], [], color=ACCENT_BLUE,  linestyle="--", linewidth=0.8, label="+σ")
        self.linea_limite_amarilla,= self.ax.plot([], [], color=ACCENT_AMBER, linestyle="--", linewidth=0.8, label="-σ")

        self.ax.legend(
            facecolor=PANEL_BG, edgecolor=BORDER,
            labelcolor=TEXT_LABEL, fontsize=9, loc="upper right"
        )

        self.canvas = FigureCanvas(self.fig)
        self.canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        right_panel.addWidget(self.canvas)

        # Barra de estado inferior
        status_bar = QHBoxLayout()
        self.lbl_status = QLabel(f"Puerto: {puerto}  ·  Baudrate: 9600  ·  Modo: {self.umbralType}")
        self.lbl_status.setObjectName("labelStatus")
        status_bar.addWidget(self.lbl_status)
        status_bar.addStretch()
        self.lbl_count = QLabel("Muestras: 0")
        self.lbl_count.setObjectName("labelStatus")
        status_bar.addWidget(self.lbl_count)
        right_panel.addLayout(status_bar)

        # ── Hilo serial y timers ───────────────────────────────────────────────
        self.hilo = threading.Thread(target=self.leer_serial, daemon=True)
        self.hilo.start()

        self.timer_ui = QTimer()
        self.timer_ui.timeout.connect(self.actualizar_ui)
        self.timer_ui.start(50)

        self.timer_plot = QTimer()
        self.timer_plot.timeout.connect(self.actualizar_grafica)
        self.timer_plot.start(100)

    # ── Lógica (sin cambios respecto al original) ─────────────────────────────

    def leer_serial(self):
        while self.corriendo:
            linea = self.SC.catchSerial()
            if linea:
                try:
                    partes  = linea.strip().split(',')
                    valor   = float(partes[0])
                    promedio = float(partes[1]) if len(partes) > 1 else None
                    self.queue.put((valor, promedio))
                except (ValueError, IndexError):
                    pass

    def actualizar_ui(self):
        while not self.queue.empty():
            valor, promedio = self.queue.get()

            if promedio is not None:
                self.averageUmbral = promedio
                self.label_promedio.setText(f"Promedio móvil: {self.averageUmbral:.2f}")

            self.datos.append(valor)

            self.area_log.append(str(valor))
            # Limitar líneas del log
            doc = self.area_log.document()
            while doc.blockCount() > 200:
                cursor = self.area_log.textCursor()
                cursor.movePosition(cursor.MoveOperation.Start)
                cursor.select(cursor.SelectionType.LineUnderCursor)
                cursor.removeSelectedText()
                cursor.deleteChar()
            self.area_log.verticalScrollBar().setValue(
                self.area_log.verticalScrollBar().maximum()
            )

            if self.umbralType == "Promedio":
                self.logger.set_limit(self.averageUmbral)
            else:
                self.logger.set_limit(self.limit)

            self.logger.registrar(valor)

        self.lbl_count.setText(f"Muestras: {len(self.datos)}")

    def actualizar_grafica(self):
        if len(self.datos) > 0:
            n = len(self.datos)
            self.linea.set_data(range(n), list(self.datos))

            limite_actual = (
                self.averageUmbral if self.umbralType == "Promedio" else self.limit
            )
            self.linea_limite.set_data([0, 500], [limite_actual, limite_actual])

            if self.umbralType == "Promedio":
                self.linea_limite_azul.set_data(
                    [0, 500],
                    [self.averageUmbral + self.limit, self.averageUmbral + self.limit]
                )
                self.linea_limite_amarilla.set_data(
                    [0, 500],
                    [self.averageUmbral - self.limit, self.averageUmbral - self.limit]
                )
            else:
                self.linea_limite_azul.set_data([], [])
                self.linea_limite_amarilla.set_data([], [])

            self.canvas.draw_idle()

    def enviar_manual(self):
        try:
            mensaje = self.campo_texto.text()
            self.limit = float(mensaje)
            self.logger.set_limit(self.limit)
            self.SC.sendSignal(mensaje + "\n")
        except ValueError:
            pass

    def iniciar_muestreo(self):
        self.logger.iniciar()

    def detener_muestreo(self):
        self.logger.detener()

    def cambiar_modo(self):
        modo = "umbral" if self.modo_umbral_var.isChecked() else "continuo"
        self.logger.set_modo(modo)

    def _cerrar_sesion(self, reset_arduino=False):
        """Detiene timers, hilo y conexión. Si reset_arduino=True, pulsa DTR."""
        self.corriendo = False
        if hasattr(self, 'timer_ui'):
            self.timer_ui.stop()
        if hasattr(self, 'timer_plot'):
            self.timer_plot.stop()
        if hasattr(self, 'logger'):
            self.logger.detener()
        if reset_arduino and hasattr(self, 'SC'):
            try:
                self.SC.ser.dtr = False
                time.sleep(0.1)
                self.SC.ser.dtr = True
                time.sleep(0.05)
            except Exception:
                pass
        if hasattr(self, 'SC'):
            self.SC.closeConection()

    def solicitar_reconexion(self):
        self._reconectando = True
        self._cerrar_sesion(reset_arduino=True)
        self.reconectar_solicitado.emit()
        self.close()

    def closeEvent(self, event):
        if not self._reconectando:
            self._cerrar_sesion(reset_arduino=False)
            event.accept()
            sys.exit()
        # Si es reconexión, _cerrar_sesion ya fue llamado; solo aceptar el cierre
        event.accept()


# ── Entrada principal ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    while True:
        config = VentanaConexion()
        puerto, maxC, minC, umbral, promAmo = config.iniciar()

        if not puerto:          # usuario cerró el diálogo sin conectar
            sys.exit(0)

        reconectar = False

        ventana = MiVentana(puerto, maxC, minC, umbral, promAmo)

        def _pedir_reconexion():
            global reconectar
            reconectar = True

        ventana.reconectar_solicitado.connect(_pedir_reconexion)
        ventana.show()
        app.exec()

        if not reconectar:      # cerraron la ventana normalmente → salir
            sys.exit(0)
        # Si reconectar=True, el while vuelve a mostrar VentanaConexion