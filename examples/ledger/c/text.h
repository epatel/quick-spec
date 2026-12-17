/* How values look as text, and the constraints on them. Shared by the command
 * line and the store. The read functions return false for malformed text. */
#ifndef TEXT_H
#define TEXT_H

#include <stdbool.h>
#include <stdint.h>

#define MONEY_TEXT_SIZE 24
#define DATE_TEXT_SIZE 16

bool valid_name(const char *text);
bool valid_note(const char *text);
bool read_floor(const char *text, int64_t *floor);
bool read_amount(const char *text, int64_t *amount);
bool read_date(const char *text, int *date);

void write_money(char out[MONEY_TEXT_SIZE], int64_t cents);
void write_date(char out[DATE_TEXT_SIZE], int date);

#endif
