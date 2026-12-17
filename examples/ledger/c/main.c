/* The command line: read arguments, call the ledger, print. */
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "ledger.h"
#include "store.h"
#include "text.h"

enum { EXIT_OK = 0, EXIT_FAIL = 1, EXIT_USAGE = 2, EXIT_BAD_FILE = 3, EXIT_IO = 4 };

static int usage(void)
{
    fputs("usage: ledger [--file <path>] (open <name> [--floor <money>] | "
          "transfer <from> <to> <amount> <date> [note] | balance [<name>] | log <name>)\n",
          stderr);
    return EXIT_USAGE;
}

static int io_error(const char *what)
{
    fprintf(stderr, "error io: %s: %s\n", what, strerror(errno));
    return EXIT_IO;
}

/* The name is the one the message mentions. */
static int fail(Error error, const char *name)
{
    switch (error) {
    case ok:
        return EXIT_OK;
    case exists:
        fprintf(stderr, "error exists: Account %s already exists\n", name);
        break;
    case same_account:
        fputs("error same_account: Cannot transfer to the same account\n", stderr);
        break;
    case too_low:
        fprintf(stderr, "error too_low: Not enough money in %s\n", name);
        break;
    case unknown_account:
        fprintf(stderr, "error unknown_account: No account named %s\n", name);
        break;
    }
    return EXIT_FAIL;
}

static int load_ledger(Ledger *ledger, const char *path)
{
    size_t line;
    switch (load(ledger, path, &line)) {
    case LOADED:
        return EXIT_OK;
    case BAD_LINE:
        fprintf(stderr, "error bad_file: line %zu\n", line);
        return EXIT_BAD_FILE;
    case CANNOT_READ:
        break;
    }
    return io_error("cannot read the ledger");
}

static int save_ledger(const Ledger *ledger, const char *path)
{
    return save(ledger, path) ? EXIT_OK : io_error("cannot write the ledger");
}

/* Each command gets the arguments after its own name. It checks all of them
 * before it touches the file. main frees the ledger. */

static int command_open(Ledger *ledger, const char *path, int count, char **arguments)
{
    if (count != 1 && count != 3)
        return usage();
    const char *name = arguments[0];
    bool limited = count == 3;
    int64_t floor = 0;
    if (!valid_name(name))
        return usage();
    if (limited && (strcmp(arguments[1], "--floor") != 0 || !read_floor(arguments[2], &floor)))
        return usage();

    int status = load_ledger(ledger, path);
    if (status != EXIT_OK)
        return status;
    Error error = limited ? open_limited(ledger, name, floor) : ledger_open(ledger, name);
    return error == ok ? save_ledger(ledger, path) : fail(error, name);
}

static int command_transfer(Ledger *ledger, const char *path, int count, char **arguments)
{
    if (count != 4 && count != 5)
        return usage();
    const char *from_name = arguments[0], *to_name = arguments[1];
    const char *note = count == 5 ? arguments[4] : NULL;
    int64_t amount;
    int on;
    if (!valid_name(from_name) || !valid_name(to_name) || !read_amount(arguments[2], &amount) ||
        !read_date(arguments[3], &on) || (note != NULL && !valid_note(note)))
        return usage();

    int status = load_ledger(ledger, path);
    if (status != EXIT_OK)
        return status;
    Account *from = find_account(ledger, from_name);
    Account *to = find_account(ledger, to_name);
    Error error = transfer(ledger, from, to, amount, on, note);
    if (error == unknown_account)
        return fail(error, from == NULL ? from_name : to_name);
    return error == ok ? save_ledger(ledger, path) : fail(error, from_name);
}

static int by_name(const void *a, const void *b)
{
    const Account *left = *(Account *const *)a, *right = *(Account *const *)b;
    return strcmp(left->name, right->name);
}

static void print_balances(Ledger *ledger)
{
    if (ledger->account_count == 0)
        return;
    Account **accounts = malloc(ledger->account_count * sizeof *accounts);
    if (accounts == NULL)
        abort();
    memcpy(accounts, ledger->accounts, ledger->account_count * sizeof *accounts);
    qsort(accounts, ledger->account_count, sizeof *accounts, by_name);

    char balance[MONEY_TEXT_SIZE];
    size_t name_width = 0, balance_width = 0;
    for (size_t i = 0; i < ledger->account_count; i++) {
        size_t name_length = strlen(accounts[i]->name);
        write_money(balance, accounts[i]->balance);
        if (name_length > name_width)
            name_width = name_length;
        if (strlen(balance) > balance_width)
            balance_width = strlen(balance);
    }
    for (size_t i = 0; i < ledger->account_count; i++) {
        write_money(balance, accounts[i]->balance);
        printf("%-*s %*s\n", (int)name_width, accounts[i]->name, (int)balance_width, balance);
    }
    free(accounts);
}

static int command_balance(Ledger *ledger, const char *path, int count, char **arguments)
{
    if (count > 1 || (count == 1 && !valid_name(arguments[0])))
        return usage();

    int status = load_ledger(ledger, path);
    if (status != EXIT_OK)
        return status;
    if (count == 0) {
        print_balances(ledger);
        return EXIT_OK;
    }
    const Account *account = find_account(ledger, arguments[0]);
    if (account == NULL)
        return fail(unknown_account, arguments[0]);
    char balance[MONEY_TEXT_SIZE];
    write_money(balance, account->balance);
    printf("%s\n", balance);
    return EXIT_OK;
}

static int by_date_then_creation(const void *a, const void *b)
{
    const Transfer *left = *(Transfer *const *)a, *right = *(Transfer *const *)b;
    if (left->on != right->on)
        return left->on < right->on ? -1 : 1;
    return left->id < right->id ? -1 : left->id > right->id;
}

static void print_log(const Ledger *ledger, const Account *account)
{
    if (ledger->transfer_count == 0)
        return;
    Transfer **transfers = malloc(ledger->transfer_count * sizeof *transfers);
    if (transfers == NULL)
        abort();
    size_t count = 0;
    for (size_t i = 0; i < ledger->transfer_count; i++)
        if (ledger->transfers[i]->from == account || ledger->transfers[i]->to == account)
            transfers[count++] = ledger->transfers[i];
    qsort(transfers, count, sizeof *transfers, by_date_then_creation);

    int64_t so_far = 0;
    for (size_t i = 0; i < count; i++) {
        bool outgoing = transfers[i]->from == account;
        const Account *other = outgoing ? transfers[i]->to : transfers[i]->from;
        int64_t change = outgoing ? -transfers[i]->amount : transfers[i]->amount;
        char on[DATE_TEXT_SIZE], change_text[MONEY_TEXT_SIZE], so_far_text[MONEY_TEXT_SIZE];
        so_far += change;
        write_date(on, transfers[i]->on);
        write_money(change_text, change);
        write_money(so_far_text, so_far);
        printf("%s %s %s %s\n", on, other->name, change_text, so_far_text);
    }
    free(transfers);
}

static int command_log(Ledger *ledger, const char *path, int count, char **arguments)
{
    if (count != 1 || !valid_name(arguments[0]))
        return usage();

    int status = load_ledger(ledger, path);
    if (status != EXIT_OK)
        return status;
    const Account *account = find_account(ledger, arguments[0]);
    if (account == NULL)
        return fail(unknown_account, arguments[0]);
    print_log(ledger, account);
    return EXIT_OK;
}

static int run(Ledger *ledger, int count, char **arguments)
{
    static const struct {
        const char *name;
        int (*run)(Ledger *ledger, const char *path, int count, char **arguments);
    } commands[] = {
        {"open", command_open},
        {"transfer", command_transfer},
        {"balance", command_balance},
        {"log", command_log},
    };

    const char *path = "ledger.txt";
    if (count >= 2 && strcmp(arguments[0], "--file") == 0) {
        path = arguments[1];
        arguments += 2;
        count -= 2;
    }
    if (count < 1 || *path == '\0')
        return usage();
    for (size_t i = 0; i < sizeof commands / sizeof *commands; i++)
        if (strcmp(arguments[0], commands[i].name) == 0)
            return commands[i].run(ledger, path, count - 1, arguments + 1);
    return usage();
}

int main(int argc, char **argv)
{
    /* A reader that has quit is then a write error to report, not a silent death. */
    signal(SIGPIPE, SIG_IGN);
    Ledger ledger = {0};
    int status = argc < 1 ? usage() : run(&ledger, argc - 1, argv + 1);
    ledger_free(&ledger);
    if ((fflush(stdout) != 0 || ferror(stdout)) && status == EXIT_OK)
        return io_error("cannot write the output");
    return status;
}
