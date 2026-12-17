#include "store.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#include "text.h"

/* Cuts the next word off *rest, which becomes NULL after the last one.
 * Words are separated by exactly one space. */
static char *next_word(char **rest)
{
    char *word = *rest;
    if (word == NULL)
        return NULL;
    char *space = strchr(word, ' ');
    if (space != NULL)
        *space++ = '\0';
    *rest = space;
    return word;
}

static bool load_account(Ledger *ledger, char *rest)
{
    char *name = next_word(&rest);
    return name != NULL && rest == NULL && valid_name(name) && ledger_open(ledger, name) == ok;
}

static bool load_limited(Ledger *ledger, char *rest)
{
    char *name = next_word(&rest);
    char *floor_text = next_word(&rest);
    int64_t floor;
    return floor_text != NULL && rest == NULL && valid_name(name) &&
           read_floor(floor_text, &floor) && open_limited(ledger, name, floor) == ok;
}

static bool load_transfer(Ledger *ledger, char *rest)
{
    char *on_text = next_word(&rest);
    char *from = next_word(&rest);
    char *to = next_word(&rest);
    char *amount_text = next_word(&rest);
    char *note = rest;
    int on;
    int64_t amount;
    return amount_text != NULL && read_date(on_text, &on) && read_amount(amount_text, &amount) &&
           (note == NULL || valid_note(note)) &&
           transfer(ledger, find_account(ledger, from), find_account(ledger, to), amount, on,
                    note) == ok;
}

/* The same functions that change the ledger load it, so the same rules are checked. */
static bool load_line(Ledger *ledger, char *line)
{
    char *rest = line;
    const char *kind = next_word(&rest);
    if (strcmp(kind, "account") == 0)
        return load_account(ledger, rest);
    if (strcmp(kind, "limited") == 0)
        return load_limited(ledger, rest);
    if (strcmp(kind, "transfer") == 0)
        return load_transfer(ledger, rest);
    return false;
}

LoadResult load(Ledger *ledger, const char *path, size_t *line)
{
    FILE *file = fopen(path, "r");
    if (file == NULL)
        return errno == ENOENT ? LOADED : CANNOT_READ;

    LoadResult result = LOADED;
    char *text = NULL;
    size_t capacity = 0;
    ssize_t length;
    for (*line = 1; (length = getline(&text, &capacity, file)) > 0; ++*line) {
        if (text[length - 1] == '\n')
            text[--length] = '\0';
        if (strlen(text) != (size_t)length || !load_line(ledger, text)) {
            result = BAD_LINE;
            break;
        }
    }
    int error = errno;
    if (result == LOADED && !feof(file))
        result = CANNOT_READ;
    free(text);
    fclose(file);
    errno = error;
    return result;
}

static void write_account(FILE *file, const Account *account)
{
    if (account->kind == LIMITED) {
        char floor[MONEY_TEXT_SIZE];
        write_money(floor, account->floor);
        fprintf(file, "limited %s %s\n", account->name, floor);
    } else {
        fprintf(file, "account %s\n", account->name);
    }
}

static void write_transfer(FILE *file, const Transfer *transfer)
{
    char on[DATE_TEXT_SIZE], amount[MONEY_TEXT_SIZE];
    write_date(on, transfer->on);
    write_money(amount, transfer->amount);
    fprintf(file, "transfer %s %s %s %s", on, transfer->from->name, transfer->to->name, amount);
    if (transfer->note != NULL)
        fprintf(file, " %s", transfer->note);
    fputc('\n', file);
}

/* Accounts and transfers are each in creation order already; merge them by id. */
static void write_ledger(FILE *file, const Ledger *ledger)
{
    size_t a = 0, t = 0;
    while (a < ledger->account_count || t < ledger->transfer_count) {
        bool account_next = t == ledger->transfer_count ||
                            (a < ledger->account_count &&
                             ledger->accounts[a]->id < ledger->transfers[t]->id);
        if (account_next)
            write_account(file, ledger->accounts[a++]);
        else
            write_transfer(file, ledger->transfers[t++]);
    }
}

/* The permissions of the file being replaced, or the usual ones for a new file. */
static mode_t mode_for(const char *path)
{
    struct stat status;
    if (stat(path, &status) == 0)
        return status.st_mode & 0777;
    mode_t mask = umask(0);
    umask(mask);
    return 0666 & ~mask;
}

/* Writes everything to the open temporary file, through to the disk. */
static bool write_file(int descriptor, const Ledger *ledger, mode_t mode)
{
    FILE *file = fdopen(descriptor, "w");
    if (file == NULL) {
        close(descriptor);
        return false;
    }
    write_ledger(file, ledger);
    bool written = !ferror(file) && fflush(file) == 0 && fchmod(descriptor, mode) == 0 &&
                   fsync(descriptor) == 0;
    int error = errno;
    if (fclose(file) != 0)
        return false;
    errno = error;
    return written;
}

bool save(const Ledger *ledger, const char *path)
{
    static const char suffix[] = ".XXXXXX";

    /* Follow a symbolic link, so that the file is replaced and not the link. */
    char *target = realpath(path, NULL);
    if (target == NULL)
        target = strdup(path);
    char *temporary = target == NULL ? NULL : malloc(strlen(target) + sizeof suffix);
    if (temporary == NULL) {
        free(target);
        return false;
    }
    strcpy(temporary, target);
    strcat(temporary, suffix);

    /* Replacing a file needs only a writable folder, so ask about the file itself. */
    bool allowed = access(target, W_OK) == 0 || errno == ENOENT;
    bool saved = false;
    int descriptor = allowed ? mkstemp(temporary) : -1;
    if (descriptor >= 0) {
        saved = write_file(descriptor, ledger, mode_for(target)) &&
                rename(temporary, target) == 0;
        if (!saved) {
            int error = errno;
            unlink(temporary);
            errno = error;
        }
    }
    int error = errno;
    free(temporary);
    free(target);
    errno = error;
    return saved;
}
