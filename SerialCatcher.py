import serial
import time


class serialCatcher:

    def __init__(self, puerto, baudrate=9600):
        self.serialLocation = puerto
        self.baudrate = baudrate
        self.ser = None  # Buena práctica: declarar atributos en __init__

    def openConection(self):
        self.ser = serial.Serial(self.serialLocation, self.baudrate, timeout=1)
        time.sleep(2)  # Esperar aquí una sola vez, tras abrir la conexión
        self.ser.reset_input_buffer()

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
            