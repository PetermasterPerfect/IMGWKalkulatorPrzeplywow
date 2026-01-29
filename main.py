import sys
import os
import zipfile
import pandas as pd
import requests

from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QSpinBox, QPushButton, QProgressBar,
    QMessageBox
)
from PySide6.QtCore import Qt, QThread, Signal

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure


BASE_URL = (
    "https://danepubliczne.imgw.pl/data/"
    "dane_pomiarowo_obserwacyjne/dane_hydrologiczne/dobowe"
)

COLUMNS = [
    'Kod stacji', 'Nazwa stacji', 'Nazwa rzeki/jeziora',
    'Rok hydrologiczny', 'Wskaznik miesiaca w roku hydrologicznym',
    'Dzien', 'Stan wody [cm]', 'Przeplyw [m3/s]',
    'Temperatura wody [st. C]', 'Miesiac kalendarzowy'
]


def request_rec(url):
    try:
        r = requests.get(url, timeout=6)
        return r
    except Exception as e:
        print(e)
        return request_rec(url)


class DataWorker(QThread):
    progress = Signal(int)
    finished = Signal(pd.DataFrame)
    error = Signal(str)

    def __init__(self, year_start, year_end, station_nr):
        super().__init__()
        self.year_start = year_start
        self.year_end = year_end
        self.station_nr = station_nr

    def run(self):
        try:
            os.makedirs("data_zip", exist_ok=True)
            os.makedirs("data_csv", exist_ok=True)

            for f in os.listdir("data_zip"):
                os.remove(os.path.join("data_zip", f))
            for f in os.listdir("data_csv"):
                os.remove(os.path.join("data_csv", f))

            total = (self.year_end - self.year_start) * 12
            step = 0


            for y in range(self.year_start, self.year_end):
                for m in range(1, 13):
                    mm = f"{m:02d}"
                    name = f"codz_{y}_{mm}"
                    url = f"{BASE_URL}/{y}/{name}.zip"

                    r = request_rec(url)

                    zip_path = f"data_zip/{name}.zip"
                    with open(zip_path, "wb") as f:
                        f.write(r.content)

                    with zipfile.ZipFile(zip_path) as z:
                        z.extract(f"{name}.csv", "data_csv")

                    step += 1
                    self.progress.emit(int(step / total * 50))

            buffers = []
            lines = []

            for y in range(self.year_start, self.year_end):
                count = 0
                for m in range(1, 13):
                    path = f"data_csv/codz_{y}_{m:02d}.csv"
                    if not os.path.exists(path):
                        continue

                    dt = pd.read_csv(
                        path, encoding="ISO-8859-2",
                        names=COLUMNS
                    )

                    interest = dt[dt["Kod stacji"] == self.station_nr]
                    b = interest.to_csv(
                        None, index=False, header=False
                    ).encode()
                    count += len(b.splitlines())
                    buffers.append(b)

                lines.append(count)

            open("complete.csv", "wb").write(b"".join(buffers))

            dt = pd.read_csv(
                "complete.csv", encoding="ISO-8859-2",
                names=COLUMNS
            )

            nr = []
            for x in lines:
                for i in range(x):
                    nr.append(i + 1)
            dt["nr_dzien"] = nr
            self.finished.emit(pd.DataFrame(dt))

        except Exception as e:
            self.error.emit(str(e))

import numpy as np
import matplotlib.cm as cm

class PlotCanvas(FigureCanvasQTAgg):
    def __init__(self):
        self.fig = Figure(figsize=(11, 7))
        super().__init__(self.fig)
        self.ax = self.fig.add_subplot(111)

    def plot(self, dt, year_start, year_end):
        self.ax.clear()

        years = list(range(year_start, year_end))
        colors = cm.viridis(np.linspace(0, 1, len(years)))

        for i, (y, color) in enumerate(zip(years, colors)):
            cond = dt['Rok hydrologiczny'] == y
            year_dt = dt[cond]

            self.ax.plot(
                year_dt['nr_dzien'],
                year_dt['Przeplyw [m3/s]'],
                color=color,
                linewidth=1.8,
                label=str(y)
            )

            mx = year_dt['Przeplyw [m3/s]'].max()
            mi = year_dt['Przeplyw [m3/s]'].min()

            mxidx = (
                year_dt['Przeplyw [m3/s]'].idxmax()
                - i * 365
            )
            miidx = (
                year_dt['Przeplyw [m3/s]'].idxmin()
                - i * 365
            )

            self.ax.scatter(mxidx, mx, color=color, s=50, zorder=3)
            self.ax.scatter(miidx, mi, color=color, s=50, marker='x', zorder=3)

        self.ax.set_title("Przepływy dobowe – lata hydrologiczne")
        self.ax.set_xlabel("Numer dnia")
        self.ax.set_ylabel("Q [m³/s]")

        self.ax.legend(
            title="Rok hydrologiczny",
            ncol=2,
            fontsize=9
        )

        self.fig.tight_layout()
        self.draw()


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("IMGW – analiza hydrologiczna")

        layout = QVBoxLayout(self)

        p = QHBoxLayout()
        self.y_start = QSpinBox()
        self.y_start.setRange(1950, 2025)
        self.y_start.setValue(1990)

        self.y_end = QSpinBox()
        self.y_end.setRange(1951, 2026)
        self.y_end.setValue(1995)

        self.station = QSpinBox()
        self.station.setRange(1, 999999999)
        self.station.setValue(149200240)

        p.addWidget(QLabel("Rok od"))
        p.addWidget(self.y_start)
        p.addWidget(QLabel("Rok do"))
        p.addWidget(self.y_end)
        p.addWidget(QLabel("Stacja"))
        p.addWidget(self.station)

        layout.addLayout(p)

        self.btn = QPushButton("Pobierz i przetwórz")
        self.btn.clicked.connect(self.run)
        layout.addWidget(self.btn)

        self.progress = QProgressBar()
        layout.addWidget(self.progress)

        self.canvas = PlotCanvas()
        layout.addWidget(self.canvas)

    def run(self):
        self.btn.setEnabled(False)
        self.worker = DataWorker(
            self.y_start.value(),
            self.y_end.value(),
            self.station.value()
        )
        self.worker.progress.connect(self.progress.setValue)
        self.worker.finished.connect(self.done)
        self.worker.error.connect(self.fail)
        self.worker.start()

    def done(self, df):
        self.canvas.plot(df, self.y_start.value(), self.y_end.value())
        self.progress.setValue(100)
        self.btn.setEnabled(True)

    def fail(self, msg):
        QMessageBox.critical(self, "Błąd", msg)
        self.btn.setEnabled(True)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = MainWindow()
    w.resize(900, 600)
    w.show()
    sys.exit(app.exec())
