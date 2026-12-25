"""The ledger spec: things, constraints, rules and dos. No input or output here."""

import datetime
import re
from typing import List, Optional, Union

# Constraints from ledger.qspec. Money is held as whole cents.
NAME_PATTERN = re.compile(r"[a-z0-9-]{1,20}")
FLOOR_MIN, FLOOR_MAX = -100000000000, 0
AMOUNT_MIN, AMOUNT_MAX = 1, 100000000000
YEAR_MIN, YEAR_MAX = 1900, 2100
NOTE_MIN, NOTE_MAX = 1, 60
NOTE_FORBIDDEN = re.compile("[\n\r\0\ud800-\udfff]")  # the last range stands for bytes that are not UTF-8


class Fail(Exception):
    """A fail of a do: a code and a message. Only the command layer prints it."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


# --- constraints: each returns True when the value is allowed ---------------

def valid_name(name: str) -> bool:
    return NAME_PATTERN.fullmatch(name) is not None


def valid_floor(floor: int) -> bool:
    return FLOOR_MIN <= floor <= FLOOR_MAX


def valid_amount(amount: int) -> bool:
    return AMOUNT_MIN <= amount <= AMOUNT_MAX


def valid_on(on: datetime.date) -> bool:
    return YEAR_MIN <= on.year <= YEAR_MAX


def valid_note(note: Optional[str]) -> bool:
    if note is None:
        return True
    if not NOTE_MIN <= len(note) <= NOTE_MAX:
        return False
    return NOTE_FORBIDDEN.search(note) is None


# --- things -----------------------------------------------------------------

class Account:
    def __init__(self, ledger: "Ledger", id: int, name: str) -> None:
        self.ledger = ledger
        self.id = id
        self.name = name
        # All transfers to it minus all transfers from it, kept up to date by Ledger.
        self.balance = 0


class Limited(Account):
    def __init__(self, ledger: "Ledger", id: int, name: str, floor: int) -> None:
        super().__init__(ledger, id, name)
        self.floor = floor


class Transfer:
    def __init__(self, ledger: "Ledger", id: int, transfer_from: Account, to: Account,
                 amount: int, on: datetime.date, note: Optional[str]) -> None:
        self.ledger = ledger
        self.id = id
        self.transfer_from = transfer_from  # "from" is reserved in Python
        self.to = to
        self.amount = amount
        self.on = on
        self.note = note


# --- rules: checked here only, used by the dos and so by loading the store ---

def rule_from_is_not_to(transfer_from: Account, to: Account) -> bool:
    return transfer_from is not to


def rule_balance_not_below_floor(account: Account, balance: int) -> bool:
    return not isinstance(account, Limited) or balance >= account.floor


class Ledger:
    def __init__(self) -> None:
        self.accounts: List[Account] = []
        self.transfers: List[Transfer] = []
        self._next_id = 1

    def _new_id(self) -> int:
        id = self._next_id
        self._next_id += 1
        return id

    def find(self, name: str) -> Account:
        for account in self.accounts:
            if account.name == name:
                return account
        raise Fail("unknown_account", f"No account named {name}")

    def _has_account(self, name: str) -> bool:
        return any(account.name == name for account in self.accounts)

    def open(self, name: str) -> Account:
        if self._has_account(name):
            raise Fail("exists", f"Account {name} already exists")
        account = Account(self, self._new_id(), name)
        self.accounts.append(account)
        return account

    def open_limited(self, name: str, floor: int) -> Limited:
        if self._has_account(name):
            raise Fail("exists", f"Account {name} already exists")
        account = Limited(self, self._new_id(), name, floor)
        self.accounts.append(account)
        return account

    def transfer(self, transfer_from: str, to: str, amount: int,
                 on: datetime.date, note: Optional[str]) -> Transfer:
        """from and to are account names: unknown_account comes first, from before to."""
        source = self.find(transfer_from)
        target = self.find(to)
        if not rule_from_is_not_to(source, target):
            raise Fail("same_account", "Cannot transfer to the same account")
        if not rule_balance_not_below_floor(source, source.balance - amount):
            raise Fail("too_low", f"Not enough money in {source.name}")
        transfer = Transfer(self, self._new_id(), source, target, amount, on, note)
        self.transfers.append(transfer)
        source.balance -= amount
        target.balance += amount
        return transfer

    def entries(self) -> List[Union[Account, Transfer]]:
        """Accounts and transfers, mixed, in the order created."""
        both: List[Union[Account, Transfer]] = [*self.accounts, *self.transfers]
        return sorted(both, key=lambda entry: entry.id)

    def log(self, account: Account) -> List[Transfer]:
        """Transfers from or to the account, by date, same date in the order created."""
        mine = [t for t in self.transfers if account in (t.transfer_from, t.to)]
        return sorted(mine, key=lambda t: (t.on, t.id))
