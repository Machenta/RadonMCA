use crate::hub::{Hub, Link};
use crate::protocol;
use serialport::SerialPortType;
use std::io::{self, Read, Write};
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::Arc;
use std::time::{Duration, Instant};

const RASPBERRY_PI: u16 = 0x2e8a;
const MAX_LINE: usize = 16 * 1024;
const SILENCE: Duration = Duration::from_secs(5);

pub enum Source {
    /// The named port, or the first Raspberry Pi USB serial port.
    Serial(Option<String>),
    Simulator {
        path: PathBuf,
        speed: f64,
    },
}

struct Connection {
    reader: Box<dyn Read>,
    writer: Box<dyn Write + Send>,
    name: String,
    child: Option<Child>,
}

impl Drop for Connection {
    fn drop(&mut self) {
        if let Some(child) = &mut self.child {
            let _ = child.kill();
            let _ = child.wait();
        }
    }
}

fn open(source: &Source) -> io::Result<Connection> {
    match source {
        Source::Serial(port) => {
            let port =
                match port {
                    Some(p) => p.clone(),
                    None => serialport::available_ports()?
                        .into_iter()
                        .find(|p| matches!(&p.port_type, SerialPortType::UsbPort(u) if u.vid == RASPBERRY_PI))
                        .ok_or_else(|| io::Error::other("no Pico found on USB"))?
                        .port_name,
                };
            let mut writer = serialport::new(&port, 115_200)
                .timeout(Duration::from_millis(500))
                .open()
                .map_err(|e| io::Error::other(format!("{port}: {e}")))?;
            // Some USB serial stacks only send while DTR is set. Not every port has it.
            let _ = writer.write_data_terminal_ready(true);
            Ok(Connection {
                reader: Box::new(writer.try_clone()?),
                writer: Box::new(writer),
                name: format!("Pico ({port})"),
                child: None,
            })
        }
        Source::Simulator { path, speed } => {
            let mut child = Command::new(path)
                .args(["--speed", &speed.to_string()])
                .stdin(Stdio::piped())
                .stdout(Stdio::piped())
                .spawn()
                .map_err(|e| io::Error::other(format!("{}: {e}", path.display())))?;
            Ok(Connection {
                reader: Box::new(child.stdout.take().unwrap()),
                writer: Box::new(child.stdin.take().unwrap()),
                name: "Simulator".into(),
                child: Some(child),
            })
        }
    }
}

fn receive(hub: &Hub, reader: &mut dyn Read, name: &str) -> io::Error {
    let mut chunk = [0; 4096];
    let mut line = Vec::new();
    let mut last_valid = Instant::now();
    let mut foreign = 0;
    loop {
        match reader.read(&mut chunk) {
            Ok(0) => return io::ErrorKind::UnexpectedEof.into(),
            Ok(n) => {
                for &byte in &chunk[..n] {
                    if byte != b'\n' {
                        if line.len() < MAX_LINE {
                            line.push(byte);
                        }
                        continue;
                    }
                    if let Some(snapshot) = protocol::parse(&line) {
                        hub.snapshot(snapshot, name);
                        last_valid = Instant::now();
                        foreign = 0;
                    } else {
                        foreign += 1;
                    }
                    line.clear();
                }
            }
            Err(e) if matches!(e.kind(), io::ErrorKind::TimedOut | io::ErrorKind::Interrupted) => {}
            Err(e) => return e,
        }
        if last_valid.elapsed() > SILENCE {
            hub.set_link(if foreign > 1 { Link::Incompatible } else { Link::Waiting });
        }
    }
}

/// Runs forever, reconnecting whenever the device goes away.
pub fn run(hub: Arc<Hub>, source: Source) {
    let mut reported = String::new();
    loop {
        let error = match open(&source) {
            Ok(mut connection) => {
                crate::log(format_args!("Connected to {}", connection.name));
                let idle: Box<dyn Write + Send> = Box::new(io::sink());
                *hub.writer.lock().unwrap() = Some(std::mem::replace(&mut connection.writer, idle));
                hub.set_link(Link::Waiting);
                let name = connection.name.clone();
                let error = receive(&hub, &mut connection.reader, &name);
                *hub.writer.lock().unwrap() = None;
                hub.save_current();
                format!("{name} disconnected: {error}")
            }
            Err(e) => format!("Waiting for detector: {e}"),
        };
        hub.set_link(Link::Disconnected);
        if error != reported {
            crate::log(format_args!("{error}"));
            reported = error;
        }
        std::thread::sleep(Duration::from_secs(1));
    }
}
