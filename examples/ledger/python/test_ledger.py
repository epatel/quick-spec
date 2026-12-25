"""Tests for the ledger. Run with: python3 -m unittest"""

import datetime
import os
import subprocess
import sys
import tempfile
import unittest

from ledger_model import Fail, Ledger
from ledger_store import BadFile, format_ledger, format_money, parse_ledger, parse_money

HERE = os.path.dirname(os.path.abspath(__file__))
DAY = datetime.date(2026, 2, 28)


class MoneyTest(unittest.TestCase):
    def test_input(self) -> None:
        self.assertEqual(parse_money("12"), 1200)
        self.assertEqual(parse_money("-12.50"), -1250)
        for bad in ("12.5", "+12", "1,000", "", "1_000", "١٢"):
            self.assertIsNone(parse_money(bad), bad)

    def test_thousands_of_digits(self) -> None:
        self.assertIsNone(parse_money("9" * 5000))
        self.assertEqual(parse_money("0" * 5000 + "1"), 100)

    def test_output(self) -> None:
        self.assertEqual(format_money(-50), "-0.50")
        self.assertEqual(format_money(123456), "1234.56")


class DoTest(unittest.TestCase):
    def test_transfer_moves_money(self) -> None:
        ledger = Ledger()
        ledger.open("a")
        ledger.open("b")
        ledger.transfer("a", "b", 500, DAY, None)
        self.assertEqual(ledger.find("a").balance, -500)
        self.assertEqual(ledger.find("b").balance, 500)

    def test_fails(self) -> None:
        ledger = Ledger()
        ledger.open("a")
        ledger.open_limited("b", -100)
        cases = [
            (lambda: ledger.open("a"), "exists"),
            (lambda: ledger.transfer("x", "y", 1, DAY, None), "unknown_account"),
            (lambda: ledger.transfer("a", "a", 1, DAY, None), "same_account"),
            (lambda: ledger.transfer("b", "a", 101, DAY, None), "too_low"),
        ]
        for do, code in cases:
            with self.assertRaises(Fail) as caught:
                do()
            self.assertEqual(caught.exception.code, code)


class StoreTest(unittest.TestCase):
    def test_round_trip_normalizes_money(self) -> None:
        text = "account a\nlimited b -5\ntransfer 2026-02-28 a b 12  a note \n"
        ledger = parse_ledger(text)
        self.assertEqual(format_ledger(ledger),
                         "account a\nlimited b -5.00\ntransfer 2026-02-28 a b 12.00  a note \n")

    def test_bad_lines(self) -> None:
        for text, line in [("account a\naccount a\n", 2),
                           ("account a\n\n", 2),
                           ("account a\naccount b\ntransfer 2026-02-30 a b 1\n", 3),
                           ("limited a -1\naccount b\ntransfer 2026-01-01 a b 2\n", 3),
                           ("account a\ntransfer 2026-01-01 a z 1\n", 2)]:
            with self.assertRaises(BadFile) as caught:
                parse_ledger(text)
            self.assertEqual(caught.exception.line, line, text)


class CommandTest(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.file = os.path.join(self.directory.name, "ledger.txt")

    def tearDown(self) -> None:
        self.directory.cleanup()

    def ledger(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, os.path.join(HERE, "ledger"), "--file", self.file, *args],
                              capture_output=True, text=True)

    def test_session(self) -> None:
        self.assertEqual(self.ledger("open", "alice").returncode, 0)
        self.assertEqual(self.ledger("open", "bo", "--floor", "-10").returncode, 0)
        self.assertEqual(self.ledger("transfer", "bo", "alice", "7.5", "2026-01-01").returncode, 2)
        self.assertEqual(self.ledger("transfer", "bo", "alice", "7.50", "2026-03-01").returncode, 0)
        self.assertEqual(self.ledger("transfer", "alice", "bo", "1", "2026-01-01", "back").returncode, 0)
        self.assertEqual(self.ledger("balance").stdout, "alice  6.50\nbo    -6.50\n")
        self.assertEqual(self.ledger("log", "bo").stdout,
                         "2026-01-01 alice 1.00 1.00\n2026-03-01 alice -7.50 -6.50\n")

    def test_note_must_be_utf8(self) -> None:
        self.ledger("open", "a")
        self.ledger("open", "b")
        self.assertEqual(self.ledger("transfer", "a", "b", "1", "2026-01-01", "\udcff").returncode, 2)
        with open(self.file, "ab") as file:
            file.write(b"transfer 2026-01-01 a b 1.00 \xff\n")
        self.assertEqual(self.ledger("balance").stderr, "error bad_file: line 3\n")

    def test_failure_leaves_file(self) -> None:
        self.ledger("open", "a")
        with open(self.file, "rb") as file:
            before = file.read()
        result = self.ledger("open", "a")
        self.assertEqual((result.returncode, result.stderr),
                         (1, "error exists: Account a already exists\n"))
        with open(self.file, "rb") as file:
            self.assertEqual(file.read(), before)

    def test_unknown_account_in_balance(self) -> None:
        result = self.ledger("balance", "nobody")
        self.assertEqual((result.returncode, result.stderr),
                         (1, "error unknown_account: No account named nobody\n"))
        self.assertFalse(os.path.exists(self.file))


if __name__ == "__main__":
    unittest.main()
