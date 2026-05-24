import serial
import time


class serialCatcher:

    def __init__(self, puerto, baudrate=9600, promLimit = 500, limMode = 0):
        self.serialLocation = puerto
        self.promSize = promLimit
        self.baudrate = baudrate
        self.limType = limMode
        self.ser = None  # Buena práctica: declarar atributos en __init__

    def openConection(self):
        self.ser = serial.Serial(self.serialLocation, self.baudrate, timeout=1)
        time.sleep(2)  # Esperar aquí una sola vez, tras abrir la conexión
        self.ser.reset_input_buffer()
        self.sendSignal(str(self.promSize)+"\n")
        time.sleep(0.1)
        self.sendSignal(str(self.limType)+"\n")
        

    def catchSerial(self):
        if self.ser and self.ser.in_waiting > 0:
            linea = self.ser.readline().decode('utf-8', errors='ignore').rstrip()
            return linea
        return None  # Explícito es mejor que implícito

    def closeConection(self):
        if self.ser and self.ser.is_open:
            self.ser.close()

    def sendSignal(self, data):
        bites = data.encode()
        self.ser.write(bites)
            