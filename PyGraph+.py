import queue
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
        self.checkUmbral.grid(row=4, column=0, padx=10, pady=20)

        boton = tk.Button(self.root, text="Conectar", command=self.conectar)
        boton.grid(row=5, column=0, columnspan=2, pady=5)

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
        self.root.geometry("900x600")


        self.corriendo = True
        self.limit = 300
        self.window_size = 500
        self.forAverage = deque(maxlen=self.window_size)
        self.running_sum = 0.0
        self.averageUmbral = 0.0
        self.datos = deque(maxlen=500)
        self.queue = queue.Queue()
        self.last_send = 0

        if umbral:
            self.umbralType = "Promedio"
        else:
            self.umbralType = "Limite"

        # Logger
        self.logger = DL.DataLogger(
            modo='continuo',
            limit=self.limit
        )

        # Comunicacion Serial
        self.SC = SerialCatcher.serialCatcher(puerto)
        self.SC.openConection()

        # Implementacion del UI
        label_enviar = tk.Label(
            self.root,
            text="Enviar al Arduino:"
        )

        label_enviar.grid(
            row=0,
            column=0,
            padx=10,
            pady=10
        )

        self.campo_texto = tk.Entry(
            self.root,
            width=20
        )

        self.campo_texto.insert(0, "300")

        self.campo_texto.grid(
            row=0,
            column=1,
            padx=10,
            pady=10
        )

        boton_enviar = tk.Button(
            self.root,
            text="Enviar",
            command=self.enviar_manual
        )

        boton_enviar.grid(
            row=0,
            column=2,
            padx=10,
            pady=10
        )

        
        # Cuadrado del LOG
        self.area_log = tk.Text(
            self.root,
            width=25,
            height=15,
            state="disabled"
        )

        self.area_log.grid(
            row=1,
            column=0,
            padx=10,
            pady=10
        )

        
        #Promedio movil
        self.label_promedio = tk.Label(
            self.root,
            text="Promedio móvil: 0.00",
            font=("Arial", 11, "bold"),
            fg="blue"
        )

        self.label_promedio.grid(
            row=2,
            column=0,
            sticky="w",
            padx=10
        )

        # Muestreo
        self.labelFrame = tk.LabelFrame(
            self.root,
            text="Muestreo"
        )

        self.labelFrame.grid(
            row=3,
            column=0,
            columnspan=3,
            sticky="ew",
            padx=10,
            pady=5
        )

        self.buttonStart = tk.Button(
            self.labelFrame,
            text='Iniciar muestreo',
            command=self.iniciar_muestreo
        )

        self.buttonStart.grid(row=0, column=0, padx=5)

        self.buttonFinish = tk.Button(
            self.labelFrame,
            text='Finalizar muestreo',
            command=self.detener_muestreo
        )

        self.buttonFinish.grid(row=0, column=1, padx=5)
        self.modo_umbral_var = tk.BooleanVar(value=False)

        self.checkType = tk.Checkbutton(
            self.labelFrame,
            text='Muestreo por Umbral',
            variable=self.modo_umbral_var,
            command=self.cambiar_modo
        )

        self.checkType.grid(row=0, column=2, padx=5)

       
        # Todo lo relacionado a la grafica
        self.fig, self.ax = plt.subplots(figsize=(7, 4))
        self.linea, = self.ax.plot(
            [],
            [],
            color='cyan'
        )

        self.linea_limite, = self.ax.plot(
            [],
            [],
            color='red',
            linestyle='--'
        )

        self.ax.set_title("Señal Arduino")
        self.ax.set_ylim(minC, maxC)
        self.ax.set_xlim(0, 500)

        self.canvas = FigureCanvasTkAgg(
            self.fig,
            master=self.root
        )

        self.canvas.get_tk_widget().grid(
            row=1,
            column=1,
            columnspan=2
        )


        # Hilo de la lectura del Serial
        self.hilo = threading.Thread(
            target=self.leer_serial,
            daemon=True
        )

        self.hilo.start()

        # Temporizadores para la actualizacion
        self.actualizar_ui()
        self.actualizar_grafica()
        self.actualizar_promedio_serial()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.cerrar
        )


    # Leer el Serial
    def leer_serial(self):

        while self.corriendo:
            linea = self.SC.catchSerial()
            if linea:
                try:

                    valor = float(linea.strip())
                    self.queue.put(valor)
                except ValueError:
                    pass

    
    # Actualizacion del UI
    def actualizar_ui(self):

        while not self.queue.empty():

            valor = self.queue.get()

            # Aqui se saca el promedio movil
            if len(self.forAverage) == self.window_size:

                self.running_sum -= self.forAverage[0]

            self.forAverage.append(valor)
            self.running_sum += valor
            self.averageUmbral = (
                self.running_sum /
                len(self.forAverage)
            )

           
            # Append de los datos a al grafica
            self.datos.append(valor)

            
            # Actualizar el texto del promedio
            self.label_promedio.config(
                text=f"Promedio móvil: {self.averageUmbral:.2f}"
            )

            # log
            self.area_log.config(state="normal")
            self.area_log.insert(
                tk.END,
                f"{valor}\n"
            )

            lineas = int(
                self.area_log.index('end-1c').split('.')[0]
            )

            if lineas > 200:
                self.area_log.delete("1.0", "2.0")

            self.area_log.see(tk.END)
            self.area_log.config(state="disabled")

            
            # Para el data Logger
            if self.umbralType == "Promedio":
                self.logger.set_limit(
                    self.averageUmbral
                )
            else:
                self.logger.set_limit(
                    self.limit
                )

            self.logger.registrar(valor)

        if self.corriendo:
            self.root.after(50, self.actualizar_ui)

    
    # Actualizar la Grafica
    def actualizar_grafica(self):

        if len(self.datos) > 0:

            n = len(self.datos)

            self.linea.set_data(
                range(n),
                list(self.datos)
            )

            if self.umbralType == "Promedio":
                limite_actual = self.averageUmbral
            else:
                limite_actual = self.limit

            self.linea_limite.set_data(
                [0, 500],
                [limite_actual, limite_actual]
            )

            self.canvas.draw_idle()

        if self.corriendo:
            self.root.after(100, self.actualizar_grafica)

    
    # Actualizar el promedio por el serial
    def actualizar_promedio_serial(self):

        if self.umbralType == "Promedio":

            mensaje = str(int(self.averageUmbral))+"\n"
            self.SC.sendSignal(mensaje)

        if self.corriendo:
            self.root.after(
                200,
                self.actualizar_promedio_serial
            )

    
    # Envio del limite manual
    def enviar_manual(self):

        try:

            mensaje = self.campo_texto.get()
            self.limit = float(mensaje)
            self.logger.set_limit(self.limit)
            self.SC.sendSignal(
                mensaje + "\n"
            )

        except ValueError:
            pass

    # Llamar al Logger a loggear
    def iniciar_muestreo(self):

        self.logger.iniciar()

    def detener_muestreo(self):

        self.logger.detener()

    
    # Modos del Logger (El umbral se refiere a ambos)
    def cambiar_modo(self):

        modo = (
            "umbral"
            if self.modo_umbral_var.get()
            else "continuo"
        )

        self.logger.set_modo(modo)


    # Cerrar todo
    def cerrar(self):

        self.corriendo = False
        self.SC.closeConection()
        self.logger.detener()
        self.root.destroy()
        #Bomba a Casa
        sys.exit()

    # El tutorial que vi tenia esto
    def iniciar(self):

        self.root.mainloop()

## 6 lineas para llamar a todo lo anterior 
config = VentanaConexion()
puerto, maxC, minC, umbral = config.iniciar()

if puerto:
    app = MiVentana(puerto, maxC, minC, umbral)
    app.iniciar()