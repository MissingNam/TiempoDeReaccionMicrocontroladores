import time
import tkinter as tk
import sys
import threading
import SerialCatcher
import DataLogger as DL
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from collections import deque

class VentanaConexion:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Conectar")
        self.root.geometry("300x300")
        self.puerto = None  # Aqui va el resultado
        self.maxC = None
        self.minC = None
        self.umbral = None
       

        label = tk.Label(self.root, text="Puerto COM:")
        label.grid(row=0, column=0, padx=10, pady=20)

        slabel = tk.Label(self.root, text="Valor Maximo:")
        slabel.grid(row=1,column = 0,padx=10, pady=20)
        
        ilabel = tk.Label(self.root, text="Valor Minimo: ")
        ilabel.grid(row=2,column = 0, padx=10,pady=20)

        self.campo_com = tk.Entry(self.root, width=10)
        self.campo_com.insert(0, "COM5")  # Valor por defecto
        self.campo_com.grid(row=0, column=1, padx=10, pady=20)

        self.campo_max = tk.Entry(self.root,width=10)
        self.campo_max.insert(0,"1000")
        self.campo_max.grid(row=1,column=1, padx=10, pady=20)

        self.campo_min = tk.Entry(self.root,width=10)
        self.campo_min.insert(0,"0")
        self.campo_min.grid(row=2,column=1, padx=10, pady=20)

        self.umbral_var = tk.BooleanVar(value=False)
        self.checkUmbral = tk.Checkbutton(
            self.root,
            text="Limite por Promedio Movil",
            variable=self.umbral_var
        )

        boton = tk.Button(self.root, text="Conectar", command=self.conectar)
        boton.grid(row=4, column=0, columnspan=2, pady=5)

    def conectar(self):
        self.puerto = self.campo_com.get()
        self.maxC = int(self.campo_max.get())
        self.minC = int(self.campo_min.get())
        self.umbral = self.umbral_var.get()
        self.root.destroy()

    def iniciar(self):
        self.root.mainloop()
        return self.puerto, self.maxC, self.minC, self.umbral

class MiVentana:
    def __init__(self, puerto, maxC, minC, umbral):
        self.root = tk.Tk()
        self.root.title("Monitor Serial")
        self.root.geometry("800x600")
        self.limit = 300
        self.window_size = 500
        self.forAverage = deque(maxlen=self.window_size)
        self.running_sum = 0.0
        self.averageUmbral = 0

        if umbral:
            self.umbralType = "Promedio"
        else:
            self.umbralType = "Limite"

        self.logger = DL.DataLogger(modo='continuo',limit=self.limit)

        # --- Serial ---
        self.SC = SerialCatcher.serialCatcher(puerto)
        self.SC.openConection()
        self.corriendo = True  # Bandera para detener el hilo

        # --- Widgets ---
        label_enviar = tk.Label(self.root, text="Enviar al Arduino:")
        label_enviar.grid(row=0, column=0, padx=10, pady=10)

        self.campo_texto = tk.Entry(self.root, width=30)
        self.campo_texto.insert(0, "300")
        self.campo_texto.grid(row=0, column=1, padx=10, pady=10)

        boton_enviar = tk.Button(self.root, text="Enviar", command=self.enviar)
        boton_enviar.grid(row=0, column=2, padx=10, pady=10)

        self.area_log = tk.Text(self.root, width=20, height=10, state="disabled")
        self.area_log.grid(row=1, column=0, columnspan=1, padx=10, pady=10)

        self.label_promedio = tk.Label(self.root, text="Promedio móvil: 0.00", font=("Arial", 10, "bold"), fg="blue")
        self.label_promedio.grid(row=2, column=0, padx=10, pady=5, sticky="w")

        self.labelFrame = tk.LabelFrame(self.root, text="Muestreo")
        self.labelFrame.grid(row=3, column=0, columnspan=3, padx=10, pady=5, sticky="ew")

        self.buttonStart = tk.Button(self.labelFrame, text='Iniciar muestreo', command=self.iniciar_muestreo)
        self.buttonStart.grid(row=0, column=0, padx=6, pady=4)

        self.buttonFinish = tk.Button(self.labelFrame, text='Finalizar Muestreo', command=self.detener_muestreo)
        self.buttonFinish.grid(row=0, column=1, padx=6, pady=4)

        self.modo_umbral_var = tk.BooleanVar(value=False)
        self.checkType = tk.Checkbutton(self.labelFrame, text='Muestreo por Umbral',
                                        variable=self.modo_umbral_var,
                                        command=self.cambiar_modo)
        self.checkType.grid(row=0, column=2, padx=6, pady=4)
                               

        # --- Hilo serial ---
        self.hilo = threading.Thread(target=self.leer_serial, daemon=True)
        self.hilo.start()

        # --- Cerrar limpiamente ---
        self.root.protocol("WM_DELETE_WINDOW", self.cerrar)

        # --- Datos de la gráfica ---
        self.datos = deque(maxlen=500)  # Guarda solo los últimos 100 puntos

        # --- Figura de Matplotlib ---
        self.fig, self.ax = plt.subplots(figsize=(6, 4))
        self.linea, = self.ax.plot([], [], color='cyan')
        self.ax.set_title("Señal Arduino")
        self.ax.set_xlabel("Muestras")
        self.ax.set_ylabel("Valor")
        self.ax.set_ylim(minC, maxC) # poder modificar aqui es lo que quiero
        self.ax.set_xlim(0, 500)  # 100 es tu maxlen del deque

    
        # --- Linea del limite ---
        self.linea_limite, = self.ax.plot([], [], color='red', linestyle='--', label='Límite')


        # --- Incrustar en Tkinter ---
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.root)
        self.canvas.get_tk_widget().grid(row=1, column=1, columnspan=2, padx=10, pady=10)

        # --- Guardar Afters ---
        self.after_ids = []  

        # --- Animación ---
        after_id = self.root.after(500, self.actualizar_grafica)
        self.after_ids.append(after_id)

    # --- Llamar a SerialCatcher ---
    def leer_serial(self):
        while self.corriendo:
            linea = self.SC.catchSerial()
            if linea and self.corriendo:
                after_id = self.root.after(0, self.log, linea)
                self.after_ids.append(after_id) 
                try:
                    valor = float(linea.strip())
                    # Si el deque ya está lleno
                    if len(self.forAverage) == self.window_size:

                        # Restar el valor que será eliminado
                        self.running_sum -= self.forAverage[0]

                    # Agregar nuevo valor
                    self.forAverage.append(valor)

                    # Sumar nuevo valor
                    self.running_sum += valor

                    # Calcular promedio
                    self.averageUmbral = self.running_sum / len(self.forAverage)
                    self.root.after(
                        0,
                        lambda: self.label_promedio.config(
                            text=f"Promedio móvil: {self.averageUmbral:.2f}"
                        )
                    )

                    ahora = time.time()

                    if ahora - self.last_send > 0.2:
                        self.enviar(self.averageUmbral)
                        self.last_send = ahora

                    self.datos.append(valor)

                    if self.umbralType == "Promedio":
                        self.logger.set_limit(self.averageUmbral)
                    else:
                        self.logger.set_limit(self.limit)

                    self.logger.registrar(valor)     
                except ValueError:
                    pass
        
    # --- Escribir por SerialCatcher ---
    def enviar(self, valor=None):

        if self.umbralType == "Promedio":
            mensaje = f"{valor:.2f}"
        else:
            mensaje = self.campo_texto.get()

        try:
            self.limit = float(mensaje)
            self.logger.set_limit(self.limit)
            self.SC.sendSignal(mensaje + "\n")
            #
            if self.umbralType != "Promedio":
                self.campo_texto.delete(0, tk.END)
        except ValueError:
            pass

    # --- Mostrar en el Log ---
    def log(self, texto):
        self.area_log.config(state="normal")
        self.area_log.insert(tk.END, texto + "\n")
        lineas = int(self.area_log.index('end-1c').split('.')[0])
        if lineas > 200:
            self.area_log.delete("1.0", "2.0")
            
        self.area_log.see(tk.END)
        self.area_log.config(state="disabled")

    # --- Cerrar Todo ---
    def cerrar(self):
        self.corriendo = False
        for after_id in self.after_ids:  # ← cancelar todos los guardados
            self.root.after_cancel(after_id)
        self.after_ids.clear()
        self.SC.closeConection()
        self.logger.detener()
        self.root.destroy()
        #No logre cerrar todos los post
        #Asi que bomba a casa y finalizamos
        sys.exit()

    # --- El tutorial que vi tenia esto ---
    def iniciar(self):
        self.root.mainloop()

    # --- Actualizar la grafica en tiempo real ---
    # Nota: esto tiene un poco de retraso 
    def actualizar_grafica(self):
        if not self.corriendo:
            return
        if len(self.datos) > 0:
            n = len(self.datos)
            
            self.linea.set_data(range(n), list(self.datos))
            
            # Actualiza la línea límite con el valor actual de self.limit
            if self.umbralType == "Promedio":
                limite_actual = self.averageUmbral
            else:
                limite_actual = self.limite

            self.linea_limite.set_data(
                [0, n],
                [limite_actual, limite_actual]
            )
            
            self.ax.set_xlim(0, n)
            self.canvas.draw_idle()
        
        after_id = self.root.after(500, self.actualizar_grafica)
        self.after_ids.append(after_id)
    
    def iniciar_muestreo(self):
        archivo = self.logger.iniciar()

    def detener_muestreo(self):
        self.logger.detener()
    
    def cambiar_modo(self):
        modo = "umbral" if self.modo_umbral_var.get() else "continuo"
        self.logger.set_modo(modo)

config = VentanaConexion()
puerto, maxC, minC, umbral = config.iniciar()

if puerto:
    app = MiVentana(puerto, maxC, minC, umbral)
    app.iniciar()