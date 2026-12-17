#!/bin/sh
# Usage: test.sh <program>. Runs the program on scratch files and checks what it
# prints, its exit status and the stored file.
program=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
folder=$(mktemp -d) || exit 1
trap 'rm -rf "$folder"' EXIT
cd "$folder" || exit 1
checks=0
failures=0

# check <status> <expected standard output and error> <argument>...
check() {
    status=$1 expected=$2
    shift 2
    actual=$("$program" "$@" 2>&1)
    got=$?
    checks=$((checks + 1))
    if [ "$got" != "$status" ] || [ "$actual" != "$expected" ]; then
        failures=$((failures + 1))
        printf 'FAILED: %s\n  expected %s: %s\n  got      %s: %s\n' \
            "$*" "$status" "$expected" "$got" "$actual"
    fi
}

# usage_error <argument>...: one line "usage: ..." and status 2
usage_error() {
    actual=$("$program" "$@" 2>&1)
    got=$?
    checks=$((checks + 1))
    case $got$actual in
    *"
"*) ;;
    "2usage: "*) return ;;
    esac
    failures=$((failures + 1))
    printf 'FAILED: %s\n  expected a usage error\n  got %s: %s\n' "$*" "$got" "$actual"
}

# stored <file> <expected content>
stored() {
    checks=$((checks + 1))
    printf '%s\n' "$2" >expected
    if ! cmp -s "$1" expected; then
        failures=$((failures + 1))
        printf 'FAILED: content of %s\n' "$1"
        diff expected "$1"
    fi
}

# bad_line <n> <file content, with printf escapes>
bad_line() {
    printf "$2" >bad
    cp bad bad.before
    check 3 "error bad_file: line $1" --file bad balance
    check 3 "error bad_file: line $1" --file bad open zzz
    checks=$((checks + 1))
    cmp -s bad bad.before || { failures=$((failures + 1)); echo "FAILED: bad file was changed"; }
}

# An empty ledger; reading and failing create no file
check 0 "" balance
check 1 "error unknown_account: No account named a" balance a
check 1 "error unknown_account: No account named a" log a
check 1 "error unknown_account: No account named a" transfer a b 1 2026-01-01
checks=$((checks + 1))
[ ! -e ledger.txt ] || { failures=$((failures + 1)); echo "FAILED: reading made a file"; }

# Opening and moving money
check 0 "" open salary
check 0 "" open cash --floor 0
check 0 "" open card --floor -50.00
check 1 "error exists: Account cash already exists" open cash
check 1 "error exists: Account salary already exists" open salary --floor 0
check 0 "card   0.00
cash   0.00
salary 0.00" balance
check 0 "" log cash
check 0 "" transfer salary cash 1000 2026-02-28 "first  pay "
check 0 "" transfer cash card 12.50 2026-01-31
check 0 "" open late
check 0 "" transfer card late 62.50 2026-01-31 "på låtsas"
check 1 "error too_low: Not enough money in card" transfer card late 0.01 2026-01-31
check 1 "error too_low: Not enough money in cash" transfer cash late 987.51 2020-01-01
check 1 "error same_account: Cannot transfer to the same account" transfer cash cash 1 2026-01-01
check 1 "error unknown_account: No account named x" transfer x y 1 2026-01-01
check 1 "error unknown_account: No account named y" transfer cash y 1 2026-01-01
check 1 "error unknown_account: No account named x" transfer x x 1 2026-01-01
stored ledger.txt "account salary
limited cash 0.00
limited card -50.00
transfer 2026-02-28 salary cash 1000.00 first  pay 
transfer 2026-01-31 cash card 12.50
account late
transfer 2026-01-31 card late 62.50 på låtsas"
check 0 "-1000.00" balance salary
check 0 "card     -50.00
cash     987.50
late      62.50
salary -1000.00" balance
check 0 "2026-01-31 card -12.50 -12.50
2026-02-28 salary 1000.00 987.50" log cash
check 0 "2026-01-31 cash 12.50 12.50
2026-01-31 late -62.50 -50.00" log card

# Arguments, checked before the file is read
printf 'nonsense\n' >broken
usage_error
usage_error --file
usage_error --file broken
usage_error --file "" balance
usage_error --help
usage_error balance --file broken
usage_error --file broken open
usage_error --file broken open Upper
usage_error --file broken open ""
usage_error --file broken open abcdefghijklmnopqrstu
usage_error --file broken open a --floor
usage_error --file broken open a --floor 0.01
usage_error --file broken open a --floor -1000000000.01
usage_error --file broken open a b
usage_error --file broken open --floor -5 a
usage_error --file broken balance a b
usage_error --file broken log
usage_error --file broken transfer a b 1
usage_error --file broken transfer a b 1 2026-01-01 note extra
usage_error --file broken transfer a b 1 2026-01-01 ""
usage_error --file broken transfer a b 1 2026-01-01 "two
lines"
for amount in 0 0.00 -1 +12 12.5 1,000 1. .50 12.500 "" " 1" "1 " 1e3 1000000000.01 99999999999999999999; do
    usage_error --file broken transfer a b "$amount" 2026-01-01
done
for date in 2026-02-29 1900-02-29 2026-13-01 2026-00-01 2026-01-00 2026-04-31 1899-12-31 \
    2101-01-01 2026-1-1 26-01-01 2026/01/01 "2026-01-01 " ""; do
    usage_error --file broken transfer a b 1 "$date"
done

# The limits themselves
check 0 "" --file limits open abcdefghijklmnopqrst
check 0 "" --file limits open --floor --floor -1000000000
check 0 "" --file limits transfer --floor abcdefghijklmnopqrst 1000000000.00 2000-02-29
check 1 "error too_low: Not enough money in --floor" \
    --file limits transfer --floor abcdefghijklmnopqrst 0.01 2000-02-29
sixty=åäöåäöåäöåäöåäöåäöåäöåäöåäöåäöåäöåäöåäöåäöåäöåäöåäöåäöåäöåäö
check 0 "" --file limits transfer abcdefghijklmnopqrst --floor 0.01 2100-12-31 "$sixty"
usage_error --file limits transfer abcdefghijklmnopqrst --floor 0.01 2100-12-31 "${sixty}x"
check 0 "--floor              -999999999.99
abcdefghijklmnopqrst  999999999.99" --file limits balance

# Bad files: malformed lines, and lines that break a rule
bad_line 1 '\n'
bad_line 2 'account a\n\n'
bad_line 1 'account\n'
bad_line 1 'account \n'
bad_line 1 'account a \n'
bad_line 1 'account  a\n'
bad_line 1 'account a\r\n'
bad_line 1 'account a\000b\n'
bad_line 1 'account A\n'
bad_line 1 'limited a\n'
bad_line 1 'limited a 5.00\n'
bad_line 2 'account a\nlimited a 0.00\nnonsense\n'
bad_line 1 'transfer 2026-01-01 a b 1.00\naccount a\naccount b\n'
bad_line 2 'account a\ntransfer 2026-01-01 a a 1.00\n'
bad_line 3 'account a\naccount b\ntransfer 2026-01-01 a b 1.00 \n'
bad_line 3 'account a\naccount b\ntransfer 2026-02-30 a b 1.00\n'
bad_line 3 'account a\naccount b\ntransfer 2026-01-01 a b\n'
bad_line 3 'account a\naccount b\ntransfer 2026-01-01 a b 1.00 \377\n'
bad_line 3 'limited a 0.00\naccount b\ntransfer 2026-01-01 a b 1.00\ntransfer 2026-01-01 b a 1.00\n'
bad_line 3 'account a\naccount b\ntransfer 2026-01-01 a b 1.00 x\000y\n'

# Stored money without decimals is read, and written back with two
printf 'limited a -5\n' >whole
check 0 "0.00" --file whole balance a
check 0 "" --file whole open b
stored whole "limited a -5.00
account b"

# Files the system refuses
printf 'account a\n' >locked
chmod 444 locked
check 4 "error io: cannot write the ledger: Permission denied" --file locked open b
check 0 "a 0.00" --file locked balance
stored locked "account a"
check 4 "error io: cannot read the ledger: Is a directory" --file . balance
check 4 "error io: cannot write the ledger: No such file or directory" --file no/such open a

# Output that cannot be written. The error goes to a file, since standard output is the problem.
output_error() {
    checks=$((checks + 1))
    if [ "$1" != 4 ] || [ "$(cat error)" != "error io: cannot write the output: $2" ]; then
        failures=$((failures + 1))
        printf 'FAILED: output error\n  expected 4: %s\n  got %s: %s\n' "$2" "$1" "$(cat error)"
    fi
}
printf 'account a\n' >output
"$program" --file output balance 2>error >&-
output_error $? "Bad file descriptor"
"$program" --file output balance 2>error 1</dev/null
output_error $? "Bad file descriptor"
mkfifo pipe
exec 3<>pipe 4>pipe 3<&-
"$program" --file output balance 2>error >&4
output_error $? "Broken pipe"
exec 4>&-

# Links and permissions survive, nothing temporary is left
mkdir links
printf 'account a' >links/real
chmod 600 links/real
ln -s real links/link
check 0 "" --file links/link open b
stored links/real "account a
account b"
checks=$((checks + 1))
if [ ! -L links/link ] || [ "$(ls -l links/real | cut -c1-10)" != "-rw-------" ] ||
    [ "$(ls -A links | wc -l)" -ne 2 ]; then
    failures=$((failures + 1))
    echo "FAILED: link, permissions or a temporary file"
    ls -lA links
fi

echo "$1: $checks checks, $failures failed"
[ "$failures" = 0 ]
