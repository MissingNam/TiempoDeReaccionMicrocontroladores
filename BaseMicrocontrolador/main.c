/*
 * BaseMicrocontrolador.c
 *
 * Created: 26/4/2026 08:55:09
 * Author : jhare
 */ 

#include <avr/io.h>
#include <util/delay.h>
#include <avr/interrupt.h>
#include <stdbool.h>
#include "Librerias/PinControl.h"
#include "Librerias/UART.h"
#include <stdio.h>

volatile uint16_t referencia = 300;
bool RxFlag = false;
char rxBuffer[10];
uint8_t i = 0;
int promAddiv = 0;
uint8_t modeFlag = 0; // 0 = Static, 1 = Movile
bool firstMessage = false; // Primero esperara al establecimietno del limite del promedio
bool secondMessage = false; //Segunfo mensaje para saber si somos estatico o movil

uint8_t vector_maxSize = 500;

double suma = 0.0;
int indice = 0;
int cantidad = 0;



int main(void)
{
	//Configuracion
	DDRC &= ~(1<<0); //pin C0 como entrada 
	pinMode('D',2,OUTPUT); // PinB 0 como salida
	pinMode('D',3,OUTPUT); // PinB 0 como salida
	pinMode('D',4,OUTPUT); // PinB 0 como salida
	pinMode('B',2,INPUT);
	pinMode('B',3,INPUT);
	 
	// Configuracion del ADC
	ADMUX |= (0<<REFS1)|(1<<REFS0);
	ADMUX = (ADMUX & 0xF0); // limpia MUX bits
	ADMUX |= (0<<MUX3)|(0<<MUX2)|(0<<MUX1)|(0<<MUX0); // pin A0 portC
	ADCSRA |= (1<<ADPS2)|(1<<ADPS1)|(1<<ADPS0); // preescaler 128
	DIDR0 |= (1<<ADC0D); // No digital en ADC0
	ADCSRA |= (1<<ADEN); // ADC enable
	
	// Cofiguracion del timer 0 para el buzzer
	TCCR1B |= (1<<WGM12) | (1<<CS12) | (1<<CS10);
	// Para ~500ms con 16MHz
	OCR1A = 7811;
	
	UART_init(103,8,DISABLED,MONOBIT,DISABLED,ENABLED); // inicar UART
	sei();
	
	// Necesita que le llege el rango de affecion del promedio
	// Y si estamos en modo promedio antes de ponerse a trabajar
	while(firstMessage == false || secondMessage == false);
	
	int ADC_value = 0;
	char adc_str[30];
	uint16_t promBuffer[vector_maxSize];
	memset(promBuffer, 0, sizeof(promBuffer));
	int promedio = 0;
	
    while (1) 
    {
				
			ADCSRA |= (1<<ADSC); // iniciar conversion
			while(!(ADCSRA & (1<<ADIF))); // Esperar
			ADCSRA |= (1<<ADIF); // quitar bandera	
		
			ADC_value = ADC;
		
			// Si es por encima del umbral (promAddiv siempre sera 0)
			// a no ser que estemos en modo promedio
			if(ADC_value >= referencia+promAddiv)
			{
				setPinStatus('D',2,1);
				TIMSK1 |= (1<<OCIE1A);
				setPinStatus('D',4,1);
			} else if(modeFlag != 1) {
				TIMSK1 &= ~(1<<OCIE1A);
				setPinStatus('D',2,0);
				setPinStatus('D',3,0);
				setPinStatus('D',4,0);
			}
			
			// en modo promedio, tambien si estamos por debajo de referencia-offset
			if(modeFlag == 1 && ADC_value <= referencia-promAddiv)
			{
				setPinStatus('D',2,1);
				TIMSK1 |= (1<<OCIE1A); // timer 0 para que pite el buzzer
				setPinStatus('D',4,1);
			} else if(modeFlag == 1) {
				TIMSK1 &= ~(1<<OCIE1A);
				setPinStatus('D',2,0);
				setPinStatus('D',3,0);
				setPinStatus('D',4,0);
			}
			
			// Apartir de Aqui se calcula el promedio
			
			// Restar el valor viejo
			suma -= promBuffer[indice];

			// Guardar nuevo valor
			promBuffer[indice] = ADC_value;

			// Sumar nuevo valor
			suma += ADC_value;

			// Avanzar índice circular
			indice = (indice + 1) % vector_maxSize;

			// Mientras aún no llenas el buffer
			if (cantidad < vector_maxSize)
			{cantidad++;}
			
			if (cantidad == 0)
			{
				promedio = 0;
			} else {
				promedio = suma / cantidad;
			}
			
			// Cada que podamos, enviar (valor,promedio) por el serial
			snprintf(adc_str, sizeof(adc_str), "%d,%d\n\r", ADC_value, promedio);
			UART_string(adc_str);
			
			// Si estamos en promedio, modificar la referencia
			if(modeFlag == 1)
			{
				referencia = promedio;
			}
			
		
			ADC_value = 0;
	}
}

// Esto se queda aqui hasta que se llega a un \n o \r en UART
// Se guarda en rxBuffer para mas tarde
ISR(USART_RX_vect)
{
	char c = UDR0;

	if(c == '\n' || c == '\r')
	{
		rxBuffer[i] = '\0';
		i = 0;
		RxFlag = true;
		
		// Esperar ambos mensajes
		int val;
		if (sscanf(rxBuffer, "%d", &val) == 1) {
			if(!firstMessage)
			{
				vector_maxSize = val;
				firstMessage = true;
				} else {
					if(!secondMessage)
					{
						modeFlag = val;
						secondMessage = true;
					} else {
						if(modeFlag == 0)
						{
							referencia = val;
							} else {
							promAddiv = abs(val);
						}
					}
			}
			
		}
		
		rxBuffer[0] = '\0'; // limpiar buffer tras procesar
	}
	else if(i < sizeof(rxBuffer)-1)
	{
		rxBuffer[i++] = c;
		} else {
		i = 0;
	}
	
	
}

ISR(TIMER1_COMPA_vect)
{
	// Toggle del pin del buzzer
	PIND |= (1<<3); 
}
