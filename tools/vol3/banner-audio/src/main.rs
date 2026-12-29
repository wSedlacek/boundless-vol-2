// Play the supplied DS sequence and its original instruments at the native sample rate.
use nitro_sequencer::{Renderer, SequenceData, Variant};
use std::io::{self, Write};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let seq = std::fs::read("farewell.sseq")?;
    let bank = std::fs::read("farewell.sbnk")?;
    let waves = std::fs::read("farewell.swar")?;
    let data = SequenceData::sseq(&seq, &bank, [Some(&waves), None, None, None]);
    let mut player = Renderer::new(&data, Variant::NITRO_4)?;
    let mut pcm = Vec::new();
    while pcm.len() < 2 * 32728 * 4 && !player.is_finished() {
        player.tick();
        player.render_interval(&mut pcm);
    }
    let mut out = io::BufWriter::new(io::stdout().lock());
    for sample in pcm {
        out.write_all(&sample.to_le_bytes())?;
    }
    out.flush()?;
    Ok(())
}
