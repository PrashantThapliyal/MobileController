//! Receives what the left grip's chip sends.

use core::cell::Cell;

use embassy_rp::uart::BufferedUartRx;
use embassy_time::{Duration, Instant};
use embedded_io_async::Read;
use gamepad_core::link::{LeftInputs, Receiver, TIMEOUT_US};

#[derive(Default)]
pub struct LeftGrip {
    latest: Cell<Option<(LeftInputs, Instant)>>,
}

impl LeftGrip {
    /// Keeps the newest inputs. Never returns.
    pub async fn listen(&self, mut wire: BufferedUartRx) {
        let mut receiver = Receiver::default();
        let mut bytes = [0; 16];
        loop {
            // A damaged byte is left out, and the check byte then rejects its frame.
            let Ok(n) = wire.read(&mut bytes).await else {
                continue;
            };
            for &byte in &bytes[..n] {
                if let Some(inputs) = receiver.push(byte) {
                    self.latest.set(Some((inputs, Instant::now())));
                }
            }
        }
    }

    /// The newest inputs, or `None` when the grip has gone silent.
    pub fn inputs(&self) -> Option<LeftInputs> {
        let (inputs, at) = self.latest.get()?;
        (at.elapsed() < Duration::from_micros(TIMEOUT_US)).then_some(inputs)
    }
}
