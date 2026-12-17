/* The ledger as a text file, one line per thing in the order created. */
#ifndef STORE_H
#define STORE_H

#include <stdbool.h>
#include <stddef.h>

#include "ledger.h"

typedef enum LoadResult { LOADED, BAD_LINE, CANNOT_READ } LoadResult;

/* Fills an empty ledger. No file is an empty ledger. After BAD_LINE, *line is the
 * first bad line; after CANNOT_READ, errno says why. The caller frees the ledger. */
LoadResult load(Ledger *ledger, const char *path, size_t *line);

/* Replaces the file in one step. On false errno says why, and the file is as it was. */
bool save(const Ledger *ledger, const char *path);

#endif
