use serde::{Deserialize, Serialize};
use worker::*;

const MIB: usize = 1024 * 1024;
const LOG_LIMIT: usize = 8 * MIB;

pub async fn route(req: Request, env: Env) -> Result<Response> {
    match req.method() {
        Method::Get => {
            let Ok(token) = env.secret("BUG_REPORTS_TOKEN") else {
                return Response::error("Report access disabled", 503);
            };
            if token.to_string().trim().is_empty()
                || req.headers().get("Authorization")? != Some(format!("Bearer {token}"))
            {
                return Response::error("Unauthorized", 401);
            }
        }
        Method::Post => {
            let content_type = req.headers().get("Content-Type")?.unwrap_or_default();
            let limit = match content_type.split(';').next() {
                Some("application/json") => 16384,
                Some("multipart/form-data") => LOG_LIMIT + MIB + 16384,
                _ => return Response::error("Expected JSON or form data", 415),
            };
            let length = req
                .headers()
                .get("Content-Length")?
                .and_then(|v| v.parse::<usize>().ok());
            if !length.is_some_and(|n| (1..=limit).contains(&n)) {
                return Response::error("Missing or excessive body length", 413);
            }
            let key = req.headers().get("CF-Connecting-IP")?.unwrap_or_default();
            if !env.rate_limiter("REPORT_LIMIT")?.limit(key).await?.success {
                return Response::error("Try again later", 429);
            }
        }
        _ => return Response::error("Method not allowed", 405),
    }
    env.durable_object("BUG_REPORTS")?
        .id_from_name("inbox")?
        .get_stub()?
        .fetch_with_request(req)
        .await
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Submission {
    area: String,
    details: String,
}

#[derive(Deserialize, Serialize)]
struct Report {
    screenshot_bytes: usize,
    telemetry_bytes: usize,
    telemetry_format: Option<String>,
    id: i64,
    created: String,
    area: String,
    details: String,
}

struct Attachment {
    kind: &'static str,
    format: &'static str,
    bytes: Vec<u8>,
}

async fn submission(req: &mut Request) -> Result<(Submission, Vec<Attachment>)> {
    if !req
        .headers()
        .get("Content-Type")?
        .unwrap_or_default()
        .starts_with("multipart/form-data")
    {
        return Ok((req.json().await?, vec![]));
    }
    let form = req.form_data().await?;
    let input = Submission {
        area: form.get_field("area").unwrap_or_default(),
        details: form.get_field("details").unwrap_or_default(),
    };
    let mut files = Vec::new();
    for (kind, limit) in [("screenshot", MIB), ("telemetry", LOG_LIMIT)] {
        let Some(mut entries) = form.get_all(kind) else {
            continue;
        };
        if entries.is_empty() {
            continue;
        }
        let Some(FormEntry::File(file)) = entries.pop() else {
            return Err("Expected file".into());
        };
        if !entries.is_empty() || !(1..=limit).contains(&file.size()) {
            return Err("Invalid attachment size or count".into());
        }
        let bytes = file.bytes().await?;
        let name = file.name().to_ascii_lowercase();
        let format = match kind {
            "screenshot"
                if bytes.starts_with(&[0xff, 0xd8, 0xff]) && bytes.ends_with(&[0xff, 0xd9]) =>
            {
                "jpg"
            }
            "telemetry" if name.ends_with(".otel.bin") && valid_otel(&bytes) => "otel.bin",
            "telemetry"
                if [".txt", ".log", ".jsonl"]
                    .iter()
                    .any(|ext| name.ends_with(ext))
                    && !bytes.contains(&0)
                    && std::str::from_utf8(&bytes).is_ok() =>
            {
                "txt"
            }
            _ => return Err("Invalid attachment".into()),
        };
        files.push(Attachment {
            kind,
            format,
            bytes,
        });
    }
    Ok((input, files))
}

fn valid_otel(bytes: &[u8]) -> bool {
    // A crash can truncate the last frame. Require a complete first B2OT frame.
    let [0xb2, 0x0e, 1..=4, _, a, b, c, d, payload @ ..] = bytes else {
        return false;
    };
    let size = u32::from_le_bytes([*a, *b, *c, *d]) as usize;
    (4..=65536).contains(&size) && size <= payload.len()
}

fn download(sql: &SqlStorage, url: &Url, kind: String) -> Result<Response> {
    let id = super::query_param(url, "id").and_then(|s| s.parse::<u32>().ok());
    let Some(id) = id else {
        return Response::error("Missing report ID", 400);
    };
    let rows = sql.exec(
        "SELECT data FROM report_files WHERE report_id = ? AND kind = ? ORDER BY part",
        vec![(id as i64).into(), kind.into()],
    )?;
    let mut bytes = Vec::new();
    for row in rows.raw() {
        let Some(SqlStorageValue::Blob(mut part)) = row?.pop() else {
            return Err("Invalid file data".into());
        };
        bytes.append(&mut part);
    }
    if bytes.is_empty() {
        return Response::error("Attachment not found", 404);
    }
    let response = Response::from_bytes(bytes)?;
    response
        .headers()
        .set("Content-Disposition", "attachment")?;
    response
        .headers()
        .set("X-Content-Type-Options", "nosniff")?;
    Ok(response)
}

#[durable_object]
pub struct BugReports {
    state: State,
}

impl DurableObject for BugReports {
    fn new(state: State, _: Env) -> Self {
        Self { state }
    }

    async fn fetch(&self, mut req: Request) -> Result<Response> {
        let sql = self.state.storage().sql();
        sql.exec(
            "CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY, created TEXT DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
            area TEXT NOT NULL, details TEXT NOT NULL)",
            None,
        )?;
        sql.exec(
            "CREATE TABLE IF NOT EXISTS report_files (
            report_id INTEGER REFERENCES reports(id) ON DELETE CASCADE, kind TEXT, format TEXT,
            part INTEGER, data BLOB NOT NULL, PRIMARY KEY (report_id, kind, part))",
            None,
        )?;
        if req.method() == Method::Post {
            let Ok((input, files)) = submission(&mut req).await else {
                return Response::error("Invalid report", 400);
            };
            let details = input.details.trim();
            if !matches!(input.area.as_str(), "web" | "patcher" | "nds" | "3ds")
                || details.is_empty()
                || input.details.chars().count() > 3000
            {
                return Response::error("Invalid report", 400);
            }
            #[derive(Deserialize, Serialize)]
            struct Receipt {
                id: i64,
            }
            let receipt = sql
                .exec(
                    "INSERT INTO reports (area, details) VALUES (?, ?) RETURNING id",
                    vec![input.area.into(), details.into()],
                )?
                .one::<Receipt>()?;
            // Keep each SQLite row below the Durable Object row limit. No awaits between writes.
            for file in files {
                for (part, chunk) in file.bytes.chunks(MIB).enumerate() {
                    if let Err(error) = sql.exec(
                        "INSERT INTO report_files (report_id, kind, format, part, data) VALUES (?, ?, ?, ?, ?)",
                        vec![receipt.id.into(), file.kind.into(), file.format.into(), (part as i32).into(), chunk.to_vec().into()],
                    ) {
                        sql.exec("DELETE FROM reports WHERE id = ?", vec![receipt.id.into()])?;
                        return Err(error);
                    }
                }
            }
            return Ok(Response::from_json(&receipt)?.with_status(201));
        }

        let url = req.url()?;
        if let Some(kind) = super::query_param(&url, "file") {
            return download(&sql, &url, kind);
        }
        let before = match super::query_param(&url, "before") {
            Some(raw) => match raw.parse::<i64>() {
                Ok(id) if (1..=9_007_199_254_740_991).contains(&id) => id,
                _ => return Response::error("Invalid cursor", 400),
            },
            None => 9_007_199_254_740_991,
        };
        let reports = sql.exec("SELECT r.*,
            COALESCE(SUM(length(f.data)) FILTER (WHERE f.kind = 'screenshot'), 0) AS screenshot_bytes,
            COALESCE(SUM(length(f.data)) FILTER (WHERE f.kind = 'telemetry'), 0) AS telemetry_bytes,
            MAX(f.format) FILTER (WHERE f.kind = 'telemetry') AS telemetry_format
            FROM (SELECT * FROM reports WHERE id < ? ORDER BY id DESC LIMIT 25) r
            LEFT JOIN report_files f ON f.report_id = r.id GROUP BY r.id ORDER BY r.id DESC",
            vec![before.into()])?.to_array::<Report>()?;
        Response::from_json(&reports)
    }
}
