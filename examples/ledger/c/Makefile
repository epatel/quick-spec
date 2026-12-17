CC ?= cc
CFLAGS ?= -O2
STRICT = -std=c11 -D_POSIX_C_SOURCE=200809L -Wall -Wextra -Wpedantic
SANITIZE = -O1 -g -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all

SOURCES = main.c store.c text.c ledger.c
HEADERS = store.h text.h ledger.h

all: ledger

ledger: $(SOURCES) $(HEADERS) Makefile
	$(CC) $(STRICT) $(CFLAGS) -o $@ $(SOURCES)

build/ledger-sanitized: $(SOURCES) $(HEADERS) Makefile
	mkdir -p build
	$(CC) $(STRICT) $(SANITIZE) -o $@ $(SOURCES)

# The same tests twice: the normal program, then one built with the sanitizers.
test: ledger build/ledger-sanitized
	sh test.sh ./ledger
	sh test.sh build/ledger-sanitized

clean:
	rm -rf ledger build

.PHONY: all test clean
