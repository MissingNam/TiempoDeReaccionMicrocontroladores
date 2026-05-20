import tkinter as tk
import csv
from tkinter import simpledialog
from tkinterdnd2 import TkinterDnD, DND_FILES
import threading
import pandas as pd
from pathlib import Path


class CSVProcessorApp:

    def __init__(self, root):
        self.root = root
        self.root.title("Procesador CSV")
        self.root.geometry("400x200")
        self.clase = 'NONE'

        self.label = tk.Label(
            root,
            text="Arrastra un archivo CSV aquí",
            font=("Arial", 14),
            relief="groove",
            width=30,
            height=8
        )
        self.label.pack(padx=20, pady=20, fill="both", expand=True)

        # Habilitar drag & drop
        self.label.drop_target_register(DND_FILES)
        self.label.dnd_bind("<<Drop>>", self.drop_file)

        # Ventana de procesamiento
        self.processing_label = tk.Label(
            root,
            text="Procesando...",
            font=("Arial", 12),
            fg="blue"
        )

    def drop_file(self, event):
        # Obtener ruta
        file_path = event.data.strip("{}")

        # Validar extensión
        if not file_path.lower().endswith(".csv"):
            self.label.config(text="Solo archivos CSV")
            return

        # Mostrar mensaje
        self.processing_label.pack()
        # pedir clase
        self.clase = simpledialog.askstring('Procesador','Ingrese la clase que el archivo contiene')

        # Procesar en segundo plano
        thread = threading.Thread(
            target=self.process_csv,
            args=(file_path,),
            daemon=True
        )
        thread.start()

    def process_csv(self, file_path):
        
        try:
            df = pd.read_csv(file_path)

            # Segunda columna
            columna = df.iloc[:, 1]

            # Convertir a números
            columna = pd.to_numeric(columna, errors="coerce")
            columna = columna.dropna()

            promedio = columna.mean()
            varianza = columna.var()
            maximo = columna.max()
            minimo = columna.min()

            resultado = (
                f"Archivo procesado\n\n"
                f"Promedio: {promedio:.2f}\n"
                f"Varianza: {varianza:.2f}\n"
                f"Máximo: {maximo:.2f}\n"
                f"Mínimo: {minimo:.2f}"
            )
            datos = [promedio, varianza, maximo, minimo, self.clase]

            ruta = Path('muestreoToCSV/data.csv')
            #Pasarlo a data.csv
            with open(ruta,mode='a',newline='',encoding='utf-8') as archivo:
                escritor = csv.writer(archivo)
                escritor.writerow(datos)

            self.root.after(
                0,
                lambda: self.label.config(text=resultado)
            )

        except Exception as e:
            self.root.after(
                0,
                lambda: self.label.config(text=f"Error:\n{e}")
            )

        finally:
            self.root.after(
                0,
                self.processing_label.pack_forget
            )


# Crear app
root = TkinterDnD.Tk()
app = CSVProcessorApp(root)

root.mainloop()