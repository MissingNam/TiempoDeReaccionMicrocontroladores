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


int main(void)
{
	//Configuracion
	DDRC &= ~(1<<0); //pin C0 como entrada 
	pinMode('B',0,OUTPUT); // PinB 0 como salida
	pinMode('B',2,INPUT);
	pinMode('B',3,INPUT);
	 
	// Configuracion del ADC
	ADMUX |= (0<<REFS1)|(1<<REFS0);
	ADMUX = (ADMUX & 0xF0); // limpia MUX bits
	ADMUX |= (0<<MUX3)|(0<<MUX2)|(0<<MUX1)|(0<<MUX0); // pin A0 portC
	ADCSRA |= (1<<ADPS2)|(1<<ADPS1)|(1<<ADPS0); // preescaler 128
	DIDR0 |= (1<<ADC0D); // No digital en ADC0
	ADCSRA |= (1<<ADEN); // ADC enable
	
	UART_init(103,8,DISABLED,MONOBIT,DISABLED,ENABLED); // inicar UART
	sei();
	
	int ADC_value = 0;
	char adc_str[30];
	
	
    /* Replace with your application code */
    while (1) 
    {
				
				ADCSRA |= (1<<ADSC); // iniciar conversion
				while(!(ADCSRA & (1<<ADIF))); // Esperar
				ADCSRA |= (1<<ADIF); // quitar bandera
					
		
				ADC_value = ADC;
				
		
				snprintf(adc_str, sizeof(adc_str), "%d\n\r", ADC_value);
				UART_string(adc_str);
		
				if(ADC_value >= referencia)
				{
					setPinStatus('B',0,1);
				} else {
					setPinStatus('B',0,0);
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
	}
	else if(i < sizeof(rxBuffer)-1)
	{
		rxBuffer[i++] = c;
		} else {
		i = 0;
	}
	
	int val;
	if (sscanf(rxBuffer, "%d", &val) == 1) {
		referencia = val;
	}
}

