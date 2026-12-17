#include "text.h"

#include <inttypes.h>
#include <stdio.h>
#include <string.h>

#include "ledger.h"

#define MONEY_LIMIT INT64_C(100000000000) /* cents; bounds both floor and amount */
#define NOTE_MAX_CHARACTERS 60

static bool is_digit(char c)
{
    return c >= '0' && c <= '9';
}

bool valid_name(const char *text)
{
    size_t length = strspn(text, "abcdefghijklmnopqrstuvwxyz0123456789-");
    return length >= 1 && length <= NAME_MAX_LENGTH && text[length] == '\0';
}

/* The length in bytes of the UTF-8 character at s, 0 if it is not valid. */
static int character_length(const unsigned char *s)
{
    if (s[0] < 0x80)
        return 1;

    int length = s[0] >= 0xC2 && s[0] <= 0xDF ? 2
               : s[0] >= 0xE0 && s[0] <= 0xEF ? 3
               : s[0] >= 0xF0 && s[0] <= 0xF4 ? 4 : 0;
    for (int i = 1; i < length; i++)
        if ((s[i] & 0xC0) != 0x80)
            return 0;

    bool overlong = (s[0] == 0xE0 && s[1] < 0xA0) || (s[0] == 0xF0 && s[1] < 0x90);
    bool surrogate = s[0] == 0xED && s[1] > 0x9F;
    bool too_large = s[0] == 0xF4 && s[1] > 0x8F;
    return overlong || surrogate || too_large ? 0 : length;
}

bool valid_note(const char *text)
{
    int characters = 0;
    for (const unsigned char *s = (const unsigned char *)text; *s != '\0'; characters++) {
        int length = character_length(s);
        if (length == 0 || *s == '\n' || *s == '\r')
            return false;
        s += length;
    }
    return characters >= 1 && characters <= NOTE_MAX_CHARACTERS;
}

/* "-12.50" or "12"; nothing beyond MONEY_LIMIT on either side. */
static bool read_money(const char *text, int64_t *cents)
{
    bool negative = *text == '-';
    if (negative)
        text++;
    if (!is_digit(*text))
        return false;

    int64_t value = 0;
    for (; is_digit(*text); text++) {
        value = value * 10 + (*text - '0');
        if (value > MONEY_LIMIT / 100)
            return false;
    }
    value *= 100;
    if (*text == '.') {
        if (!is_digit(text[1]) || !is_digit(text[2]))
            return false;
        value += (text[1] - '0') * 10 + (text[2] - '0');
        text += 3;
    }
    if (*text != '\0' || value > MONEY_LIMIT)
        return false;
    *cents = negative ? -value : value;
    return true;
}

bool read_floor(const char *text, int64_t *floor)
{
    return read_money(text, floor) && *floor <= 0;
}

bool read_amount(const char *text, int64_t *amount)
{
    return read_money(text, amount) && *amount >= 1;
}

static int days_in_month(int year, int month)
{
    static const int days[] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
    bool leap = (year % 4 == 0 && year % 100 != 0) || year % 400 == 0;
    return month == 2 && leap ? 29 : days[month - 1];
}

bool read_date(const char *text, int *date)
{
    static const char shape[] = "dddd-dd-dd";
    if (strlen(text) != strlen(shape))
        return false;

    int digits = 0;
    for (int i = 0; shape[i] != '\0'; i++) {
        if (shape[i] == 'd' ? !is_digit(text[i]) : text[i] != shape[i])
            return false;
        if (shape[i] == 'd')
            digits = digits * 10 + (text[i] - '0');
    }
    int year = digits / 10000, month = digits / 100 % 100, day = digits % 100;
    if (year < 1900 || year > 2100 || month < 1 || month > 12)
        return false;
    if (day < 1 || day > days_in_month(year, month))
        return false;
    *date = digits;
    return true;
}

void write_money(char out[MONEY_TEXT_SIZE], int64_t cents)
{
    int64_t size = cents < 0 ? -cents : cents;
    snprintf(out, MONEY_TEXT_SIZE, "%s%" PRId64 ".%02d", cents < 0 ? "-" : "", size / 100,
             (int)(size % 100));
}

void write_date(char out[DATE_TEXT_SIZE], int date)
{
    snprintf(out, DATE_TEXT_SIZE, "%04d-%02d-%02d", date / 10000, date / 100 % 100, date % 100);
}
