#ifndef UART_H_
#define UART_H_
#include <stdint.h>
void uart_init();
void uart_send_char(char ch);
void uart_send_data(const char *data);
char uart_get_char(void);
void uart_get_data(char *data, uint32_t max_length);

#endif /* UART_H_ */
