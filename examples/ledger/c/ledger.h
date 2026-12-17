/* The ledger itself: things, rules and what can happen. No input or output. */
#ifndef LEDGER_H
#define LEDGER_H

#include <stddef.h>
#include <stdint.h>

#define NAME_MAX_LENGTH 20

typedef enum Error {
    ok = 0,
    exists,
    same_account,
    too_low,
    unknown_account
} Error;

typedef enum AccountKind { PLAIN, LIMITED } AccountKind;

typedef struct Account {
    uint64_t id; /* creation order, shared with Transfer */
    AccountKind kind;
    char name[NAME_MAX_LENGTH + 1];
    int64_t balance; /* cents, kept up to date by transfer() */
    int64_t floor;   /* cents, only for LIMITED */
} Account;

typedef struct Transfer {
    uint64_t id;
    int on;         /* 2026-02-28 is 20260228 */
    int64_t amount; /* cents */
    char *note;     /* NULL when there is none */
    Account *from;
    Account *to;
} Transfer;

/* The arrays hold pointers, so an Account never moves while a Transfer refers to it. */
typedef struct Ledger {
    uint64_t last_id;
    Account **accounts;
    size_t account_count, account_capacity;
    Transfer **transfers;
    size_t transfer_count, transfer_capacity;
} Ledger;

/* Start from a zeroed Ledger. */
void ledger_free(Ledger *ledger);

/* NULL if there is no such account. */
Account *find_account(const Ledger *ledger, const char *name);

/* The arguments must already satisfy the constraints of their fields (see text.h).
 * When a function fails, the ledger is unchanged. */

/* "open" in the specification; that name belongs to POSIX. */
Error ledger_open(Ledger *ledger, const char *name);
Error open_limited(Ledger *ledger, const char *name, int64_t floor);

/* from and to may be NULL, meaning the account does not exist. The note is copied. */
Error transfer(Ledger *ledger, Account *from, Account *to, int64_t amount, int on,
               const char *note);

#endif
