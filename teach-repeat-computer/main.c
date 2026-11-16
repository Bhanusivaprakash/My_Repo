#include "stm32f4xx.h"
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdbool.h>
#include <stdlib.h>
#include "uart.h"
#include "tim.h"


void FPU_enable(void)
{
    SCB->CPACR |= (0xFU << 20);

    __DSB();
    __ISB();
}


volatile uint32_t time_elapsed = 0;
volatile bool timer_finished = false;
volatile bool stop = false;

void TIM2_IRQHandler(void){
	if(TIM2->SR & SR_UIF){
		TIM2->SR &= ~(SR_UIF);
		time_elapsed++;
		timer_finished=true;
	}
}


int main(void)
{
	FPU_enable();

	RCC->AHB1ENR |= (1 << 0);	// GPIOA enable
	GPIOA->MODER &= ~(0x03 << 0);	// Clear bits
	GPIOA->MODER |= (0x00 << 0);	// 00 - Input mode

    uart_init();
    tim2_1hz_init();

    char rx_buffer[128] = {0};
    char tx_buffer[128] = {0};
    float joint_state[3][7] = {0};
    char* endptr;
    uint8_t count = 0;
    volatile uint8_t waypoint = 0, joint = 0;
    volatile double q[7][202] = {0}, alpha;
    volatile int row = 0;

    while (1)
    {
        	uart_get_data(rx_buffer, sizeof(rx_buffer));
        	if(count == 0){
        		if(GPIOA->IDR & (1U << 0))
				{
					uart_send_data("BUTTON DETECTED - \r\n");

					double value = strtod(rx_buffer + 2, &endptr);
					joint_state[count][0] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][1] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][2] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][3] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][4] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][5] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][6] = (float)value;

					count++;

				}
        	}
        	else if(count == 1){
        		if(GPIOA->IDR & (1U << 0))
				{
					uart_send_data("BUTTON DETECTED - \r\n");

					double value = strtod(rx_buffer + 2, &endptr);
					joint_state[count][0] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][1] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][2] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][3] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][4] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][5] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][6] = (float)value;

					count++;

				}
        	}
        	else if(count == 2){
        		if(GPIOA->IDR & (1U << 0))
				{
					uart_send_data("BUTTON DETECTED - \r\n");

					double value = strtod(rx_buffer + 2, &endptr);
					joint_state[count][0] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][1] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][2] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][3] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][4] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][5] = (float)value;

					value = strtod(endptr + 1, &endptr);
					joint_state[count][6] = (float)value;

					count++;

				}
        	}

    		//uart_get_data(rx_buffer, sizeof(rx_buffer));

    		if (rx_buffer[0] == 's')
    		{
    		    while (waypoint < 2)
    		    {
    		        for (int k = 0; k <= 100; k++)
    		        {
    		            alpha = (double)k / 100.0;

    		            for (joint = 0; joint < 7; joint++)
    		            {
    		                q[joint][row] =
    		                    joint_state[waypoint][joint]
    		                    + alpha * (joint_state[waypoint+1][joint]
    		                    - joint_state[waypoint][joint]);
    		            }

    		            row++;
    		        }

    		        waypoint++;
    		    }
				for(volatile int i = 0; i < 202; i++){
				    while (!timer_finished);
					 timer_finished = false;
					 snprintf(tx_buffer, sizeof(tx_buffer),
							"T,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f\r\n",
							q[0][i], q[1][i], q[2][i], q[3][i],
							q[4][i], q[5][i], q[6][i]);

					uart_send_data(tx_buffer);

				}
    		}
    		else
    		{
    		    uart_send_data("Received: ");
    		    uart_send_data(rx_buffer);
    		    uart_send_data("\r\n");
    		}
    }
}

