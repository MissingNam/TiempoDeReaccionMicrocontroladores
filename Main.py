import SerialCatcher

SC = SerialCatcher.serialCatcher('COM5')
SC.openConection()
referencia = 300

try:
    while True:
        linea = SC.catchSerial()
        if linea is not None:   # Solo imprimir si llegó algo
            print(linea)

        
except KeyboardInterrupt:
    print("Programa detenido")
finally:
    SC.closeConection()         # Siempre cerrar el puerto al salir