#include "ledger.h"

#include <stdbool.h>
#include <stdlib.h>
#include <string.h>

/* Out of memory ends the program; the stored file is only ever replaced whole. */
static void *must(void *memory)
{
    if (memory == NULL)
        abort();
    return memory;
}

static size_t grown(size_t capacity)
{
    return capacity == 0 ? 16 : capacity * 2;
}

void ledger_free(Ledger *ledger)
{
    for (size_t i = 0; i < ledger->transfer_count; i++) {
        free(ledger->transfers[i]->note);
        free(ledger->transfers[i]);
    }
    for (size_t i = 0; i < ledger->account_count; i++)
        free(ledger->accounts[i]);
    free(ledger->transfers);
    free(ledger->accounts);
    *ledger = (Ledger){0};
}

Account *find_account(const Ledger *ledger, const char *name)
{
    for (size_t i = 0; i < ledger->account_count; i++)
        if (strcmp(ledger->accounts[i]->name, name) == 0)
            return ledger->accounts[i];
    return NULL;
}

/* rule: from is not to */
static bool from_is_not_to(const Account *from, const Account *to)
{
    return from != to;
}

/* rule: balance is never below floor */
static bool balance_not_below_floor(const Account *account, int64_t balance)
{
    return account->kind != LIMITED || balance >= account->floor;
}

static Error create_account(Ledger *ledger, AccountKind kind, const char *name, int64_t floor)
{
    if (find_account(ledger, name) != NULL)
        return exists;

    if (ledger->account_count == ledger->account_capacity) {
        ledger->account_capacity = grown(ledger->account_capacity);
        ledger->accounts = must(realloc(ledger->accounts,
                                        ledger->account_capacity * sizeof *ledger->accounts));
    }
    Account *account = must(calloc(1, sizeof *account));
    account->id = ++ledger->last_id;
    account->kind = kind;
    strncpy(account->name, name, NAME_MAX_LENGTH);
    account->floor = floor;
    ledger->accounts[ledger->account_count++] = account;
    return ok;
}

Error ledger_open(Ledger *ledger, const char *name)
{
    return create_account(ledger, PLAIN, name, 0);
}

Error open_limited(Ledger *ledger, const char *name, int64_t floor)
{
    return create_account(ledger, LIMITED, name, floor);
}

Error transfer(Ledger *ledger, Account *from, Account *to, int64_t amount, int on,
               const char *note)
{
    if (from == NULL || to == NULL)
        return unknown_account;
    if (!from_is_not_to(from, to))
        return same_account;
    if (!balance_not_below_floor(from, from->balance - amount))
        return too_low;

    if (ledger->transfer_count == ledger->transfer_capacity) {
        ledger->transfer_capacity = grown(ledger->transfer_capacity);
        ledger->transfers = must(realloc(ledger->transfers,
                                         ledger->transfer_capacity * sizeof *ledger->transfers));
    }
    Transfer *created = must(calloc(1, sizeof *created));
    created->id = ++ledger->last_id;
    created->on = on;
    created->amount = amount;
    created->note = note == NULL ? NULL : must(strdup(note));
    created->from = from;
    created->to = to;
    ledger->transfers[ledger->transfer_count++] = created;

    /* At most 10^11 per transfer: overflow would take some 90 million of them. */
    from->balance -= amount;
    to->balance += amount;
    return ok;
}
