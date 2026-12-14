#![cfg_attr(not(test), no_std)]

pub fn crc8(bytes: &[u8]) -> u8 {
    let mut crc = 0u8;
    for &byte in bytes {
        crc ^= byte;
        for _ in 0..8 {
            crc = if crc & 0x80 != 0 {
                (crc << 1) ^ 0x07
            } else {
                crc << 1
            };
        }
    }
    crc
}

#[cfg(test)]
mod tests {
    use super::crc8;

    #[test]
    fn matches_crc8_reference_vector() {
        assert_eq!(crc8(b"123456789"), 0xf4);
    }

    #[test]
    fn handles_empty_input() {
        assert_eq!(crc8(&[]), 0);
    }
}
