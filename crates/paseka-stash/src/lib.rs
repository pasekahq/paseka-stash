//! Empty placeholder crate. It is not product code.
//!
//! It exists only so that CI exercises `cargo fmt`, `cargo clippy`, `cargo test` and
//! `cargo deny` from the first commit. Product code starts only after the ADR that decides it is
//! Accepted by the owner (ADR-0001). Until then this crate holds no logic and no dependencies.

#[cfg(test)]
mod tests {
    #[test]
    fn crate_name_is_paseka_stash() {
        assert_eq!(env!("CARGO_PKG_NAME"), "paseka-stash");
    }
}

// ci-measure probe 2 (h_d1a75c53), do not merge
