//! How names, money, dates and notes are written, and the constraints on them.
//! Used for both the arguments and the stored lines.

use std::fmt;

/// Wide enough that no possible file can overflow a balance.
pub type Cents = i128;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub struct Date {
    year: u32,
    month: u32,
    day: u32,
}

impl fmt::Display for Date {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "{:04}-{:02}-{:02}", self.year, self.month, self.day)
    }
}

pub fn format_money(cents: Cents) -> String {
    let sign = if cents < 0 { "-" } else { "" };
    let size = cents.unsigned_abs();
    format!("{sign}{}.{:02}", size / 100, size % 100)
}

pub fn parse_name(text: &str) -> Option<&str> {
    let allowed = |c: char| matches!(c, 'a'..='z' | '0'..='9' | '-');
    ((1..=20).contains(&text.len()) && text.chars().all(allowed)).then_some(text)
}

pub fn parse_note(text: &str) -> Option<&str> {
    let length = text.chars().count();
    ((1..=60).contains(&length) && !text.contains(['\n', '\r', '\0'])).then_some(text)
}

pub fn parse_floor(text: &str) -> Option<Cents> {
    parse_money(text).filter(|cents| (-100_000_000_000..=0).contains(cents))
}

pub fn parse_amount(text: &str) -> Option<Cents> {
    parse_money(text).filter(|cents| (1..=100_000_000_000).contains(cents))
}

/// Reads "-12.50" or "12", and nothing looser.
fn parse_money(text: &str) -> Option<Cents> {
    let size = text.strip_prefix('-').unwrap_or(text);
    let (whole, hundredths) = size.split_once('.').unwrap_or((size, "00"));
    if hundredths.len() != 2 {
        return None;
    }
    let cents = parse_digits::<Cents>(whole)?
        .checked_mul(100)?
        .checked_add(parse_digits(hundredths)?)?;
    Some(if text.starts_with('-') { -cents } else { cents })
}

/// Reads "2026-02-28", a real day in the years 1900 to 2100.
pub fn parse_date(text: &str) -> Option<Date> {
    let parts: Vec<&str> = text.split('-').collect();
    let [year, month, day] = parts[..] else { return None };
    if (year.len(), month.len(), day.len()) != (4, 2, 2) {
        return None;
    }
    let date = Date { year: parse_digits(year)?, month: parse_digits(month)?, day: parse_digits(day)? };
    let real = (1..=12).contains(&date.month)
        && (1..=days_in_month(date.year, date.month)).contains(&date.day);
    (real && (1900..=2100).contains(&date.year)).then_some(date)
}

fn days_in_month(year: u32, month: u32) -> u32 {
    let leap = year.is_multiple_of(4) && (!year.is_multiple_of(100) || year.is_multiple_of(400));
    match month {
        2 if leap => 29,
        2 => 28,
        4 | 6 | 9 | 11 => 30,
        _ => 31,
    }
}

/// Digits only; the standard `parse` would also take a leading "+".
fn parse_digits<T: std::str::FromStr>(text: &str) -> Option<T> {
    if !text.bytes().all(|byte| byte.is_ascii_digit()) {
        return None;
    }
    text.parse().ok() // an error for no digits at all, or too many
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn money() {
        for (text, cents) in [("12", 1200), ("-12.50", -1250), ("0.01", 1), ("-0.05", -5)] {
            assert_eq!(parse_money(text), Some(cents), "{text}");
        }
        let huge = "9".repeat(60);
        for text in ["", "-", "12.5", "12.", ".50", "+12", "1,000", "1.-5", "1.+5", "--1", " 1", "1.2.3", "1.é", &huge] {
            assert_eq!(parse_money(text), None, "{text}");
        }
        for (cents, text) in [(-5, "-0.05"), (0, "0.00"), (123456, "1234.56")] {
            assert_eq!(format_money(cents), text);
        }
    }

    #[test]
    fn ranges() {
        assert_eq!(parse_amount("1000000000.00"), Some(100_000_000_000));
        assert_eq!(parse_floor("-1000000000"), Some(-100_000_000_000));
        for text in ["0", "-1", "1000000000.01"] {
            assert_eq!(parse_amount(text), None, "{text}");
        }
        for text in ["0.01", "-1000000000.01"] {
            assert_eq!(parse_floor(text), None, "{text}");
        }
    }

    #[test]
    fn dates() {
        for text in ["2026-02-28", "2024-02-29", "2000-02-29", "1900-01-01", "2100-12-31"] {
            assert_eq!(parse_date(text).unwrap().to_string(), text);
        }
        for text in [
            "2026-02-29", "1900-02-29", "2026-04-31", "2026-13-01", "2026-00-01", "2026-01-00",
            "1899-12-31", "2101-01-01", "2026-1-01", "2026-01-01-", "2026/01/01", "+026-01-01", "",
        ] {
            assert_eq!(parse_date(text), None, "{text}");
        }
    }

    #[test]
    fn names_and_notes() {
        assert!(parse_name("a-9").is_some() && parse_name(&"a".repeat(20)).is_some());
        for text in ["", "A", "a b", "å", &"a".repeat(21)] {
            assert_eq!(parse_name(text), None, "{text}");
        }
        assert!(parse_note(&"å".repeat(60)).is_some() && parse_note(" ").is_some());
        for text in ["", "a\nb", "a\r", &"a".repeat(61)] {
            assert_eq!(parse_note(text), None, "{text}");
        }
    }
}
