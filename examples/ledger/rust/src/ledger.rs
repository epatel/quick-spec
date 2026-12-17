//! The things of the ledger, their rules, and what can be done with them.
//! No input or output here. Values passed in already satisfy the constraints
//! of their fields, see `values`.

use crate::values::{Cents, Date};

/// Numbers accounts and transfers together, in the order they were created.
pub type Id = usize;

#[derive(Debug, Default)]
pub struct Ledger {
    pub accounts: Vec<Account>,
    pub transfers: Vec<Transfer>,
}

#[derive(Debug)]
pub struct Account {
    pub id: Id,
    pub name: String,
    /// All transfers to it minus all transfers from it, whatever their date.
    pub balance: Cents,
    pub kind: AccountKind,
}

#[derive(Debug)]
pub enum AccountKind {
    Plain,
    Limited { floor: Cents },
}

#[derive(Debug)]
pub struct Transfer {
    pub id: Id,
    pub on: Date,
    pub amount: Cents,
    pub note: Option<String>,
    pub from: Id,
    pub to: Id,
}

#[derive(Debug, PartialEq)]
pub enum Fail {
    Exists { name: String },
    UnknownAccount { name: String },
    SameAccount,
    TooLow { from: String },
}

/// One transfer as seen from one account.
pub struct LogEntry<'a> {
    pub on: Date,
    pub other: &'a Account,
    pub change: Cents,
    pub balance_so_far: Cents,
}

impl Ledger {
    pub fn open(&mut self, name: &str) -> Result<(), Fail> {
        self.create_account(name, AccountKind::Plain)
    }

    pub fn open_limited(&mut self, name: &str, floor: Cents) -> Result<(), Fail> {
        self.create_account(name, AccountKind::Limited { floor })
    }

    pub fn transfer(
        &mut self,
        from: &str,
        to: &str,
        amount: Cents,
        on: Date,
        note: Option<&str>,
    ) -> Result<(), Fail> {
        let from = self.position_of(from)?;
        let to = self.position_of(to)?;
        if from == to {
            return Err(Fail::SameAccount);
        }
        if !self.accounts[from].allows_balance(self.accounts[from].balance - amount) {
            return Err(Fail::TooLow { from: self.accounts[from].name.clone() });
        }
        self.accounts[from].balance -= amount;
        self.accounts[to].balance += amount;
        self.transfers.push(Transfer {
            id: self.next_id(),
            on,
            amount,
            note: note.map(str::to_string),
            from: self.accounts[from].id,
            to: self.accounts[to].id,
        });
        Ok(())
    }

    pub fn account_named(&self, name: &str) -> Result<&Account, Fail> {
        self.position_of(name).map(|position| &self.accounts[position])
    }

    /// The account a transfer refers to.
    pub fn account(&self, id: Id) -> &Account {
        let position = self
            .accounts
            .binary_search_by_key(&id, |account| account.id)
            .expect("accounts are never deleted");
        &self.accounts[position]
    }

    /// Each transfer from or to the account, by date, then in the order created.
    pub fn log(&self, account: &Account) -> Vec<LogEntry<'_>> {
        let mut transfers: Vec<&Transfer> = self
            .transfers
            .iter()
            .filter(|transfer| transfer.from == account.id || transfer.to == account.id)
            .collect();
        transfers.sort_by_key(|transfer| transfer.on); // a stable sort

        let mut balance_so_far = 0;
        let entry = |transfer: &Transfer| {
            let (other, change) = if transfer.from == account.id {
                (transfer.to, -transfer.amount)
            } else {
                (transfer.from, transfer.amount)
            };
            balance_so_far += change;
            LogEntry { on: transfer.on, other: self.account(other), change, balance_so_far }
        };
        transfers.into_iter().map(entry).collect()
    }

    fn create_account(&mut self, name: &str, kind: AccountKind) -> Result<(), Fail> {
        if self.account_named(name).is_ok() {
            return Err(Fail::Exists { name: name.to_string() });
        }
        let id = self.next_id();
        self.accounts.push(Account { id, name: name.to_string(), balance: 0, kind });
        Ok(())
    }

    fn position_of(&self, name: &str) -> Result<usize, Fail> {
        self.accounts
            .iter()
            .position(|account| account.name == name)
            .ok_or_else(|| Fail::UnknownAccount { name: name.to_string() })
    }

    fn next_id(&self) -> Id {
        self.accounts.len() + self.transfers.len()
    }
}

impl Account {
    /// The rule of a limited account: its balance is never below its floor.
    fn allows_balance(&self, balance: Cents) -> bool {
        match self.kind {
            AccountKind::Plain => true,
            AccountKind::Limited { floor } => balance >= floor,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::values::parse_date;

    fn ledger() -> Ledger {
        let mut ledger = Ledger::default();
        ledger.open("bank").unwrap();
        ledger.open_limited("alice", -1000).unwrap();
        ledger
    }

    fn day(text: &str) -> Date {
        parse_date(text).unwrap()
    }

    #[test]
    fn a_limited_account_can_reach_its_floor_but_not_pass_it() {
        let mut ledger = ledger();
        ledger.transfer("alice", "bank", 1000, day("2026-01-01"), None).unwrap();
        let result = ledger.transfer("alice", "bank", 1, day("2026-01-01"), None);
        assert_eq!(result, Err(Fail::TooLow { from: "alice".into() }));
        assert_eq!(ledger.account_named("alice").unwrap().balance, -1000);
        assert_eq!(ledger.account_named("bank").unwrap().balance, 1000);
        assert_eq!(ledger.transfers.len(), 1);
    }

    #[test]
    fn unknown_accounts_come_before_the_other_fails() {
        let mut ledger = ledger();
        let mut fail = |from, to| ledger.transfer(from, to, 9999, day("2026-01-01"), None).unwrap_err();
        assert_eq!(fail("x", "y"), Fail::UnknownAccount { name: "x".into() });
        assert_eq!(fail("alice", "y"), Fail::UnknownAccount { name: "y".into() });
        assert_eq!(fail("alice", "alice"), Fail::SameAccount);
    }

    #[test]
    fn a_name_is_unique_among_all_accounts() {
        let mut ledger = ledger();
        assert_eq!(ledger.open("alice"), Err(Fail::Exists { name: "alice".into() }));
        assert_eq!(ledger.open_limited("bank", 0), Err(Fail::Exists { name: "bank".into() }));
    }

    #[test]
    fn the_log_is_by_date_then_by_creation() {
        let mut ledger = ledger();
        ledger.transfer("bank", "alice", 500, day("2026-02-01"), None).unwrap();
        ledger.transfer("alice", "bank", 200, day("2026-01-01"), None).unwrap();
        ledger.transfer("bank", "alice", 10, day("2026-01-01"), None).unwrap();
        let log = ledger.log(ledger.account_named("alice").unwrap());
        let seen: Vec<_> = log.iter().map(|entry| (entry.change, entry.balance_so_far)).collect();
        assert_eq!(seen, [(-200, -200), (10, -190), (500, 310)]);
    }
}
