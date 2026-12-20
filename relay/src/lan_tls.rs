use std::collections::HashMap;
use std::net::Ipv4Addr;

use base64::engine::general_purpose::{STANDARD as B64_STD, URL_SAFE_NO_PAD as B64_URL};
use base64::Engine as _;
use p256::ecdsa::signature::Signer;
use p256::ecdsa::{DerSignature, Signature, SigningKey};
use p256::elliptic_curve::sec1::ToEncodedPoint;
use p256::pkcs8::{DecodePrivateKey, EncodePrivateKey, LineEnding};
use p256::SecretKey;
use rand_core::OsRng;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use worker::*;

const DEFAULT_LAN_DOMAIN: &str = "lan.pokebw.dev";
const DEFAULT_ACME_DIR: &str = "https://acme-v02.api.letsencrypt.org/directory";
const RENEW_WINDOW_MS: u64 = 30 * 24 * 60 * 60 * 1000; // Renew when < 30 days remain
const ORDER_RETRY_COOLDOWN_MS: u64 = 60 * 1000; // Minimum 60s between failed order retries
const ORDER_STALE_MS: u64 = 10 * 60 * 1000; // Abandon stuck orders after 10 minutes
const MAX_CACHED_DNS_IPS: usize = 850; // Stay safely under CF Free 1,000 record zone cap
const PRUNE_TARGET_DNS_IPS: usize = 750;
const DISCOVER_TTL_MS: u64 = 20 * 60 * 1000; // 20-minute LAN discovery TTL
const MAX_DEVICES_PER_WAN: usize = 8;
const DNS_PROPAGATION_WAIT_MS: i64 = 12_000;
const ACME_POLL_WAIT_MS: i64 = 4_000;
const MAX_ORDER_ATTEMPTS: u32 = 20;

const KEY_ACCOUNT: &str = "lan_tls:account";
const KEY_CERT: &str = "lan_tls:cert";
const KEY_ORDER: &str = "lan_tls:order";
const KEY_DNS_RECORDS: &str = "lan_tls:dns_records";
const KEY_LAST_ERROR: &str = "lan_tls:last_error";

#[derive(Clone, Debug, Serialize, Deserialize)]
struct AcmeAccountState {
    key_pem: String,
    account_url: String,
    #[serde(default)]
    directory_url: String,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct CachedWildcardCert {
    pub domain: String,
    pub wildcard: String,
    pub key_pem: String,
    pub cert_pem: String,
    pub issued_at_ms: u64,
    pub expires_at_ms: u64,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
struct PendingAcmeOrder {
    state: String, // "dns_wait" | "validating" | "finalizing"
    domain: String,
    wildcard: String,
    directory_url: String,
    order_url: String,
    challenge_url: String,
    finalize_url: String,
    dns_record_id: String,
    leaf_key_pem: String,
    csr_der_b64: String,
    attempts: u32,
    started_at_ms: u64,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
struct LanDnsEntry {
    record_id: String,
    hostname: String,
    last_seen_ms: u64,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
struct LastErrorState {
    message: String,
    at_ms: u64,
}

#[derive(Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct LanRegisterReq {
    pub ip: String,
    #[serde(default)]
    pub port: Option<u16>,
    #[serde(default)]
    pub mdns: String,
    #[serde(default)]
    pub have_expires_at_ms: u64,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct LanDiscoveredDevice {
    ip: String,
    port: u16,
    hostname: String,
    wss_url: String,
    mdns: String,
    last_seen_ms: u64,
}

#[derive(Debug, Deserialize)]
struct AcmeDirectory {
    #[serde(rename = "newNonce")]
    new_nonce: String,
    #[serde(rename = "newAccount")]
    new_account: String,
    #[serde(rename = "newOrder")]
    new_order: String,
}

/* ============================================================================
 * Pure-Rust Helpers (IP validation, ASN.1 DER CSR, X.509 notAfter, JWS ES256)
 * ============================================================================ */

pub fn parse_rfc1918_ipv4(ip_str: &str) -> Option<Ipv4Addr> {
    let ip: Ipv4Addr = ip_str.trim().parse().ok()?;
    let [a, b, _, _] = ip.octets();
    let is_private = a == 10 || (a == 172 && (16..=31).contains(&b)) || (a == 192 && b == 168);
    if is_private {
        Some(ip)
    } else {
        None
    }
}

pub fn lan_hostname_for_ip(ip: Ipv4Addr, domain: &str) -> String {
    let [a, b, c, d] = ip.octets();
    format!("{a}-{b}-{c}-{d}.{domain}")
}

fn wan_discover_key(req: &Request) -> Option<String> {
    let raw = req
        .headers()
        .get("cf-connecting-ip")
        .ok()
        .flatten()
        .or_else(|| req.headers().get("x-forwarded-for").ok().flatten())?;
    let ip = raw.split(',').next()?.trim();
    if ip.is_empty() {
        return None;
    }
    let digest = Sha256::digest(ip.as_bytes());
    let mut hex = String::with_capacity(32);
    for b in &digest[..16] {
        use std::fmt::Write as _;
        let _ = write!(&mut hex, "{b:02x}");
    }
    Some(format!("lan_discover:{hex}"))
}

fn sanitize_mdns_name(raw: &str) -> String {
    let cleaned: String = raw
        .trim()
        .to_ascii_lowercase()
        .chars()
        .filter(|c| c.is_ascii_alphanumeric() || *c == '-' || *c == '.')
        .take(40)
        .collect();
    if cleaned.is_empty() {
        "pokebw.local".to_string()
    } else {
        cleaned
    }
}

fn der_len(len: usize) -> Vec<u8> {
    if len < 0x80 {
        vec![len as u8]
    } else if len <= 0xFF {
        vec![0x81, len as u8]
    } else if len <= 0xFFFF {
        vec![0x82, (len >> 8) as u8, (len & 0xFF) as u8]
    } else {
        vec![
            0x83,
            ((len >> 16) & 0xFF) as u8,
            ((len >> 8) & 0xFF) as u8,
            (len & 0xFF) as u8,
        ]
    }
}

fn der_tlv(tag: u8, body: &[u8]) -> Vec<u8> {
    let mut out = Vec::with_capacity(1 + 4 + body.len());
    out.push(tag);
    out.extend_from_slice(&der_len(body.len()));
    out.extend_from_slice(body);
    out
}

fn der_seq(parts: &[&[u8]]) -> Vec<u8> {
    let mut body = Vec::new();
    for p in parts {
        body.extend_from_slice(p);
    }
    der_tlv(0x30, &body)
}

fn der_set(parts: &[&[u8]]) -> Vec<u8> {
    let mut body = Vec::new();
    for p in parts {
        body.extend_from_slice(p);
    }
    der_tlv(0x31, &body)
}

fn der_bitstring(bytes: &[u8]) -> Vec<u8> {
    let mut body = Vec::with_capacity(1 + bytes.len());
    body.push(0x00); // 0 unused bits
    body.extend_from_slice(bytes);
    der_tlv(0x03, &body)
}

/// Builds a valid PKCS#10 DER CSR signed with ECDSA P-256 + SHA-256 for `dns_name`
/// (with both CN and SubjectAltName DNS extension).
pub fn build_csr_der(secret_key: &SecretKey, dns_name: &str) -> Vec<u8> {
    // OID bytes (value only)
    const OID_CN: &[u8] = &[0x55, 0x04, 0x03]; // 2.5.4.3
    const OID_EC_PUBKEY: &[u8] = &[0x2A, 0x86, 0x48, 0xCE, 0x3D, 0x02, 0x01]; // 1.2.840.10045.2.1
    const OID_PRIME256V1: &[u8] = &[0x2A, 0x86, 0x48, 0xCE, 0x3D, 0x03, 0x01, 0x07]; // 1.2.840.10045.3.1.7
    const OID_ECDSA_SHA256: &[u8] = &[0x2A, 0x86, 0x48, 0xCE, 0x3D, 0x04, 0x03, 0x02]; // 1.2.840.10045.4.3.2
    const OID_EXT_REQ: &[u8] = &[0x2A, 0x86, 0x48, 0x86, 0xF7, 0x0D, 0x01, 0x09, 0x0E]; // 1.2.840.113549.1.9.14
    const OID_SAN: &[u8] = &[0x55, 0x1D, 0x11]; // 2.5.29.17

    let version = der_tlv(0x02, &[0x00]); // INTEGER 0

    let cn_oid = der_tlv(0x06, OID_CN);
    let cn_val = der_tlv(0x0C, dns_name.as_bytes()); // UTF8String
    let cn_atv = der_seq(&[&cn_oid, &cn_val]);
    let cn_rdn = der_set(&[&cn_atv]);
    let subject = der_seq(&[&cn_rdn]);

    let pub_point = secret_key.public_key().to_encoded_point(false);
    let alg_ec = der_tlv(0x06, OID_EC_PUBKEY);
    let alg_curve = der_tlv(0x06, OID_PRIME256V1);
    let spki_alg = der_seq(&[&alg_ec, &alg_curve]);
    let spki_key = der_bitstring(pub_point.as_bytes());
    let spki = der_seq(&[&spki_alg, &spki_key]);

    // ExtensionRequest -> SubjectAltName -> GeneralNames -> dNSName [2] IA5String
    let san_dns = der_tlv(0x82, dns_name.as_bytes());
    let san_general_names = der_seq(&[&san_dns]);
    let san_oid = der_tlv(0x06, OID_SAN);
    let san_octets = der_tlv(0x04, &san_general_names);
    let san_ext = der_seq(&[&san_oid, &san_octets]);
    let extensions = der_seq(&[&san_ext]);
    let ext_set = der_set(&[&extensions]);
    let ext_req_oid = der_tlv(0x06, OID_EXT_REQ);
    let ext_attr = der_seq(&[&ext_req_oid, &ext_set]);
    let attrs = der_tlv(0xA0, &ext_attr); // [0] IMPLICIT Attributes

    let cri = der_seq(&[&version, &subject, &spki, &attrs]);

    let signing_key = SigningKey::from(secret_key);
    let sig: DerSignature = signing_key.sign(&cri);
    let sig_alg_oid = der_tlv(0x06, OID_ECDSA_SHA256);
    let sig_alg = der_seq(&[&sig_alg_oid]);
    let sig_bits = der_bitstring(sig.as_bytes());

    der_seq(&[&cri, &sig_alg, &sig_bits])
}

fn jwk_json(secret_key: &SecretKey) -> serde_json::Value {
    let pt = secret_key.public_key().to_encoded_point(false);
    let x = B64_URL.encode(pt.x().expect("P-256 x coord"));
    let y = B64_URL.encode(pt.y().expect("P-256 y coord"));
    serde_json::json!({
        "crv": "P-256",
        "kty": "EC",
        "x": x,
        "y": y
    })
}

pub fn jwk_thumbprint(secret_key: &SecretKey) -> String {
    let pt = secret_key.public_key().to_encoded_point(false);
    let x = B64_URL.encode(pt.x().expect("P-256 x coord"));
    let y = B64_URL.encode(pt.y().expect("P-256 y coord"));
    // RFC 7638 canonical JSON (keys sorted lexicographically, no spaces)
    let canonical = format!(r#"{{"crv":"P-256","kty":"EC","x":"{x}","y":"{y}"}}"#);
    let digest = Sha256::digest(canonical.as_bytes());
    B64_URL.encode(digest)
}

pub fn dns01_txt_value(token: &str, secret_key: &SecretKey) -> String {
    let key_auth = format!("{token}.{}", jwk_thumbprint(secret_key));
    B64_URL.encode(Sha256::digest(key_auth.as_bytes()))
}

fn sign_jws(
    account_key: &SecretKey,
    account_url: Option<&str>,
    nonce: &str,
    url: &str,
    payload: Option<&str>,
) -> String {
    let protected_val = if let Some(kid) = account_url {
        serde_json::json!({
            "alg": "ES256",
            "kid": kid,
            "nonce": nonce,
            "url": url
        })
    } else {
        serde_json::json!({
            "alg": "ES256",
            "jwk": jwk_json(account_key),
            "nonce": nonce,
            "url": url
        })
    };
    let protected_b64 = B64_URL.encode(protected_val.to_string().as_bytes());
    let payload_b64 = match payload {
        Some(p) => B64_URL.encode(p.as_bytes()),
        None => String::new(),
    };
    let signing_input = format!("{protected_b64}.{payload_b64}");
    let signing_key = SigningKey::from(account_key);
    let sig: Signature = signing_key.sign(signing_input.as_bytes());
    let sig_b64 = B64_URL.encode(sig.to_bytes());
    serde_json::json!({
        "protected": protected_b64,
        "payload": payload_b64,
        "signature": sig_b64
    })
    .to_string()
}

fn read_der_tlv(data: &[u8]) -> Option<(u8, &[u8], &[u8])> {
    let &tag = data.first()?;
    let &b1 = data.get(1)?;
    let (len, hdr_len) = if b1 < 0x80 {
        (b1 as usize, 2usize)
    } else {
        let n = (b1 & 0x7F) as usize;
        if n == 0 || n > 4 || data.len() < 2 + n {
            return None;
        }
        let mut l = 0usize;
        for &b in &data[2..2 + n] {
            l = (l << 8) | (b as usize);
        }
        (l, 2 + n)
    };
    if data.len() < hdr_len + len {
        return None;
    }
    Some((tag, &data[hdr_len..hdr_len + len], &data[hdr_len + len..]))
}

fn days_from_civil(y: i64, m: u32, d: u32) -> i64 {
    let y = y - if m <= 2 { 1 } else { 0 };
    let era = if y >= 0 { y } else { y - 399 } / 400;
    let yoe = (y - era * 400) as u64;
    let m = m as u64;
    let d = d as u64;
    let doy = (153 * (if m > 2 { m - 3 } else { m + 9 }) + 2) / 5 + d - 1;
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    era * 146_097 + (doe as i64) - 719_468
}

fn parse_x509_time_ms(tag: u8, bytes: &[u8]) -> Option<u64> {
    let s = std::str::from_utf8(bytes).ok()?;
    let s = s.strip_suffix('Z')?;
    let (year, rest) = if tag == 0x17 && s.len() == 12 {
        let yy: i64 = s[0..2].parse().ok()?;
        let y = if yy >= 50 { 1900 + yy } else { 2000 + yy };
        (y, &s[2..])
    } else if tag == 0x18 && s.len() == 14 {
        let yyyy: i64 = s[0..4].parse().ok()?;
        (yyyy, &s[4..])
    } else {
        return None;
    };
    let mon: u32 = rest[0..2].parse().ok()?;
    let day: u32 = rest[2..4].parse().ok()?;
    let hour: i64 = rest[4..6].parse().ok()?;
    let min: i64 = rest[6..8].parse().ok()?;
    let sec: i64 = rest[8..10].parse().ok()?;
    if !(1..=12).contains(&mon) || !(1..=31).contains(&day) || hour > 23 || min > 59 || sec > 60 {
        return None;
    }
    let days = days_from_civil(year, mon, day);
    let secs = days * 86_400 + hour * 3600 + min * 60 + sec;
    u64::try_from(secs).ok().map(|v| v * 1000)
}

/// Parses the `notAfter` timestamp (Unix ms) from the leaf certificate in a PEM chain.
pub fn parse_cert_not_after_ms(fullchain_pem: &str) -> Option<u64> {
    let start_marker = "-----BEGIN CERTIFICATE-----";
    let end_marker = "-----END CERTIFICATE-----";
    let start = fullchain_pem.find(start_marker)? + start_marker.len();
    let end = fullchain_pem[start..].find(end_marker)? + start;
    let b64: String = fullchain_pem[start..end]
        .chars()
        .filter(|c| !c.is_ascii_whitespace())
        .collect();
    let der = B64_STD.decode(b64).ok()?;

    // Certificate ::= SEQUENCE { tbsCertificate, signatureAlgorithm, signatureValue }
    let (tag, cert_body, _) = read_der_tlv(&der)?;
    if tag != 0x30 {
        return None;
    }
    let (tbs_tag, mut tbs, _) = read_der_tlv(cert_body)?;
    if tbs_tag != 0x30 {
        return None;
    }
    // Optional explicit [0] version
    if tbs.first() == Some(&0xA0) {
        let (_, _, rest) = read_der_tlv(tbs)?;
        tbs = rest;
    }
    // Skip serialNumber, signature, issuer
    for _ in 0..3 {
        let (_, _, rest) = read_der_tlv(tbs)?;
        tbs = rest;
    }
    // Validity ::= SEQUENCE { notBefore, notAfter }
    let (val_tag, val_body, _) = read_der_tlv(tbs)?;
    if val_tag != 0x30 {
        return None;
    }
    let (_, _, rest) = read_der_tlv(val_body)?; // skip notBefore
    let (na_tag, na_bytes, _) = read_der_tlv(rest)?;
    parse_x509_time_ms(na_tag, na_bytes)
}

/* ============================================================================
 * Outbound HTTP Helpers (Cloudflare DNS API + Let's Encrypt ACME v2)
 * ============================================================================ */

fn env_var_or(env: &Env, key: &str, default: &str) -> String {
    env.var(key)
        .ok()
        .map(|v| v.to_string())
        .filter(|s| !s.trim().is_empty())
        .unwrap_or_else(|| default.to_string())
}

fn env_secret_opt(env: &Env, key: &str) -> Option<String> {
    env.secret(key)
        .ok()
        .map(|v| v.to_string())
        .filter(|s| !s.trim().is_empty())
}

struct HttpResp {
    status: u16,
    body: String,
    replay_nonce: Option<String>,
    location: Option<String>,
}

async fn http_call(
    method: Method,
    url: &str,
    headers: &[(&str, &str)],
    body: Option<String>,
) -> Result<HttpResp> {
    let hdrs = Headers::new();
    for (k, v) in headers {
        hdrs.set(k, v)?;
    }
    let mut init = RequestInit::new();
    init.with_method(method).with_headers(hdrs);
    if let Some(b) = body {
        init.with_body(Some(b.into()));
    }
    let req = Request::new_with_init(url, &init)?;
    let mut resp = Fetch::Request(req).send().await?;
    let status = resp.status_code();
    let replay_nonce = resp.headers().get("replay-nonce").ok().flatten();
    let location = resp.headers().get("location").ok().flatten();
    let text = resp.text().await.unwrap_or_default();
    Ok(HttpResp {
        status,
        body: text,
        replay_nonce,
        location,
    })
}

async fn cf_resolve_zone_id(env: &Env, token: &str, domain: &str) -> Result<String> {
    if let Ok(z) = env.var("CF_ZONE_ID") {
        let s = z.to_string();
        if !s.trim().is_empty() {
            return Ok(s.trim().to_string());
        }
    }
    // Derive apex domain (last two labels, e.g. lan.pokebw.dev -> pokebw.dev)
    let parts: Vec<&str> = domain.split('.').collect();
    let apex = if parts.len() >= 2 {
        format!("{}.{}", parts[parts.len() - 2], parts[parts.len() - 1])
    } else {
        domain.to_string()
    };
    let auth = format!("Bearer {token}");
    let url = format!("https://api.cloudflare.com/client/v4/zones?name={apex}");
    let resp = http_call(Method::Get, &url, &[("Authorization", &auth)], None).await?;
    let val: serde_json::Value = serde_json::from_str(&resp.body)
        .map_err(|e| Error::RustError(format!("CF zones parse: {e}")))?;
    if let Some(id) = val
        .get("result")
        .and_then(|r| r.as_array())
        .and_then(|a| a.first())
        .and_then(|z| z.get("id"))
        .and_then(|i| i.as_str())
    {
        return Ok(id.to_string());
    }
    Err(Error::RustError(format!(
        "CF zone lookup failed for {apex} (HTTP {})",
        resp.status
    )))
}

async fn cf_dns_upsert_a(
    token: &str,
    zone_id: &str,
    fqdn: &str,
    ip: &str,
) -> Result<String> {
    let auth = format!("Bearer {token}");
    let list_url = format!(
        "https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records?type=A&name={fqdn}"
    );
    let list_resp = http_call(Method::Get, &list_url, &[("Authorization", &auth)], None).await?;
    let list_json: serde_json::Value = serde_json::from_str(&list_resp.body)
        .map_err(|e| Error::RustError(format!("CF DNS list parse: {e}")))?;
    if let Some(existing) = list_json
        .get("result")
        .and_then(|r| r.as_array())
        .and_then(|a| a.first())
    {
        let rec_id = existing.get("id").and_then(|v| v.as_str()).unwrap_or("");
        let content = existing.get("content").and_then(|v| v.as_str()).unwrap_or("");
        if !rec_id.is_empty() && content == ip {
            return Ok(rec_id.to_string());
        }
        if !rec_id.is_empty() {
            let put_url = format!(
                "https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records/{rec_id}"
            );
            let payload = serde_json::json!({
                "type": "A",
                "name": fqdn,
                "content": ip,
                "ttl": 300,
                "proxied": false
            })
            .to_string();
            let resp = http_call(
                Method::Put,
                &put_url,
                &[("Authorization", &auth), ("Content-Type", "application/json")],
                Some(payload),
            )
            .await?;
            if resp.status >= 200 && resp.status < 300 {
                return Ok(rec_id.to_string());
            }
            return Err(Error::RustError(format!(
                "CF DNS PUT A failed (HTTP {}): {}",
                resp.status, resp.body
            )));
        }
    }

    let post_url = format!("https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records");
    let payload = serde_json::json!({
        "type": "A",
        "name": fqdn,
        "content": ip,
        "ttl": 300,
        "proxied": false
    })
    .to_string();
    let resp = http_call(
        Method::Post,
        &post_url,
        &[("Authorization", &auth), ("Content-Type", "application/json")],
        Some(payload),
    )
    .await?;
    let val: serde_json::Value = serde_json::from_str(&resp.body)
        .map_err(|e| Error::RustError(format!("CF DNS POST A parse: {e}")))?;
    if resp.status >= 200 && resp.status < 300 {
        if let Some(id) = val
            .get("result")
            .and_then(|r| r.get("id"))
            .and_then(|i| i.as_str())
        {
            return Ok(id.to_string());
        }
    }
    Err(Error::RustError(format!(
        "CF DNS POST A failed (HTTP {}): {}",
        resp.status, resp.body
    )))
}

async fn cf_dns_delete(token: &str, zone_id: &str, record_id: &str) {
    if record_id.is_empty() {
        return;
    }
    let auth = format!("Bearer {token}");
    let url = format!(
        "https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records/{record_id}"
    );
    let _ = http_call(Method::Delete, &url, &[("Authorization", &auth)], None).await;
}

async fn cf_dns_replace_acme_txt(
    token: &str,
    zone_id: &str,
    fqdn: &str,
    txt_value: &str,
) -> Result<String> {
    let auth = format!("Bearer {token}");
    let list_url = format!(
        "https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records?type=TXT&name={fqdn}"
    );
    if let Ok(list_resp) = http_call(Method::Get, &list_url, &[("Authorization", &auth)], None).await {
        if let Ok(list_json) = serde_json::from_str::<serde_json::Value>(&list_resp.body) {
            if let Some(arr) = list_json.get("result").and_then(|r| r.as_array()) {
                for rec in arr {
                    if let Some(id) = rec.get("id").and_then(|v| v.as_str()) {
                        cf_dns_delete(token, zone_id, id).await;
                    }
                }
            }
        }
    }

    let post_url = format!("https://api.cloudflare.com/client/v4/zones/{zone_id}/dns_records");
    let payload = serde_json::json!({
        "type": "TXT",
        "name": fqdn,
        "content": format!("\"{txt_value}\""),
        "ttl": 60
    })
    .to_string();
    let resp = http_call(
        Method::Post,
        &post_url,
        &[("Authorization", &auth), ("Content-Type", "application/json")],
        Some(payload),
    )
    .await?;
    let val: serde_json::Value = serde_json::from_str(&resp.body)
        .map_err(|e| Error::RustError(format!("CF DNS TXT parse: {e}")))?;
    if resp.status >= 200 && resp.status < 300 {
        if let Some(id) = val
            .get("result")
            .and_then(|r| r.get("id"))
            .and_then(|i| i.as_str())
        {
            return Ok(id.to_string());
        }
    }
    Err(Error::RustError(format!(
        "CF DNS TXT create failed (HTTP {}): {}",
        resp.status, resp.body
    )))
}

async fn acme_fetch_directory(dir_url: &str) -> Result<AcmeDirectory> {
    let resp = http_call(Method::Get, dir_url, &[("User-Agent", "pokebw-unova-link/1.0")], None).await?;
    if resp.status < 200 || resp.status >= 300 {
        return Err(Error::RustError(format!(
            "ACME directory HTTP {}: {}",
            resp.status, resp.body
        )));
    }
    serde_json::from_str(&resp.body)
        .map_err(|e| Error::RustError(format!("ACME directory parse: {e}")))
}

async fn acme_fetch_nonce(new_nonce_url: &str) -> Result<String> {
    let resp = http_call(
        Method::Head,
        new_nonce_url,
        &[("User-Agent", "pokebw-unova-link/1.0")],
        None,
    )
    .await?;
    resp.replay_nonce
        .ok_or_else(|| Error::RustError(format!("ACME missing Replay-Nonce (HTTP {})", resp.status)))
}

async fn acme_jws_post(
    new_nonce_url: &str,
    account_key: &SecretKey,
    account_url: Option<&str>,
    nonce: &mut Option<String>,
    url: &str,
    payload: Option<&str>,
) -> Result<HttpResp> {
    for attempt in 0..2 {
        let cur_nonce = match nonce.take() {
            Some(n) => n,
            None => acme_fetch_nonce(new_nonce_url).await?,
        };
        let body = sign_jws(account_key, account_url, &cur_nonce, url, payload);
        let resp = http_call(
            Method::Post,
            url,
            &[
                ("Content-Type", "application/jose+json"),
                ("User-Agent", "pokebw-unova-link/1.0"),
            ],
            Some(body),
        )
        .await?;
        if let Some(next_n) = resp.replay_nonce.clone() {
            *nonce = Some(next_n);
        }
        if resp.status == 400 && resp.body.contains("badNonce") && attempt == 0 {
            continue;
        }
        return Ok(resp);
    }
    Err(Error::RustError("ACME badNonce retry exhausted".to_string()))
}

/* ============================================================================
 * Durable Object Manager (integrated into MarketDurableObject)
 * ============================================================================ */

async fn load_or_create_account(
    storage: &Storage,
    dir: &AcmeDirectory,
    dir_url: &str,
    nonce: &mut Option<String>,
) -> Result<(SecretKey, String)> {
    if let Some(acc) = storage.get::<AcmeAccountState>(KEY_ACCOUNT).await.ok().flatten() {
        if (acc.directory_url.is_empty() || acc.directory_url == dir_url)
            && !acc.account_url.is_empty()
        {
            if let Ok(sk) = SecretKey::from_pkcs8_pem(&acc.key_pem) {
                return Ok((sk, acc.account_url));
            }
        }
    }
    let sk = SecretKey::random(&mut OsRng);
    let key_pem = sk
        .to_pkcs8_pem(LineEnding::LF)
        .map_err(|e| Error::RustError(format!("ACME key PEM: {e}")))?
        .to_string();
    let payload = serde_json::json!({
        "termsOfServiceAgreed": true
    })
    .to_string();
    let resp = acme_jws_post(&dir.new_nonce, &sk, None, nonce, &dir.new_account, Some(&payload)).await?;
    if resp.status < 200 || resp.status >= 300 {
        return Err(Error::RustError(format!(
            "ACME newAccount failed (HTTP {}): {}",
            resp.status, resp.body
        )));
    }
    let account_url = resp
        .location
        .ok_or_else(|| Error::RustError("ACME newAccount missing Location header".to_string()))?;
    storage
        .put(
            KEY_ACCOUNT,
            &AcmeAccountState {
                key_pem,
                account_url: account_url.clone(),
                directory_url: dir_url.to_string(),
            },
        )
        .await?;
    Ok((sk, account_url))
}

async fn record_error(storage: &Storage, msg: impl Into<String>) {
    let message = msg.into();
    let _ = storage
        .put(
            KEY_LAST_ERROR,
            &LastErrorState {
                message,
                at_ms: worker::Date::now().as_millis(),
            },
        )
        .await;
}

fn cert_needs_renewal(cert: Option<&CachedWildcardCert>, domain: &str, now_ms: u64) -> bool {
    match cert {
        None => true,
        Some(c) => c.domain != domain || c.expires_at_ms <= now_ms.saturating_add(RENEW_WINDOW_MS),
    }
}

pub async fn start_order_if_needed(
    storage: &Storage,
    env: &Env,
    force: bool,
) -> Result<serde_json::Value> {
    let domain = env_var_or(env, "LAN_TLS_DOMAIN", DEFAULT_LAN_DOMAIN);
    let dir_url = env_var_or(env, "ACME_DIRECTORY_URL", DEFAULT_ACME_DIR);
    let now_ms = worker::Date::now().as_millis();

    let cached = storage.get::<CachedWildcardCert>(KEY_CERT).await.ok().flatten();
    if !force && !cert_needs_renewal(cached.as_ref(), &domain, now_ms) {
        return Ok(serde_json::json!({
            "started": false,
            "reason": "cert_valid",
            "expiresAtMs": cached.as_ref().map(|c| c.expires_at_ms).unwrap_or(0)
        }));
    }

    if let Some(existing) = storage.get::<PendingAcmeOrder>(KEY_ORDER).await.ok().flatten() {
        if now_ms.saturating_sub(existing.started_at_ms) < ORDER_STALE_MS {
            return Ok(serde_json::json!({
                "started": false,
                "reason": "order_in_progress",
                "state": existing.state
            }));
        }
        // Clean up stale order TXT record
        if let Some(tok) = env_secret_opt(env, "CF_DNS_TOKEN") {
            if let Ok(zone_id) = cf_resolve_zone_id(env, &tok, &existing.domain).await {
                cf_dns_delete(&tok, &zone_id, &existing.dns_record_id).await;
            }
        }
        let _ = storage.delete(KEY_ORDER).await;
    }

    if !force {
        if let Some(err) = storage.get::<LastErrorState>(KEY_LAST_ERROR).await.ok().flatten() {
            if now_ms.saturating_sub(err.at_ms) < ORDER_RETRY_COOLDOWN_MS {
                return Ok(serde_json::json!({
                    "started": false,
                    "reason": "cooldown",
                    "lastError": err.message
                }));
            }
        }
    }

    let Some(cf_token) = env_secret_opt(env, "CF_DNS_TOKEN") else {
        let msg = "CF_DNS_TOKEN secret not configured";
        record_error(storage, msg).await;
        return Ok(serde_json::json!({ "started": false, "reason": "missing_cf_token", "error": msg }));
    };

    let wildcard = format!("*.{domain}");
    let zone_id = match cf_resolve_zone_id(env, &cf_token, &domain).await {
        Ok(z) => z,
        Err(e) => {
            record_error(storage, e.to_string()).await;
            return Err(e);
        }
    };

    let dir = acme_fetch_directory(&dir_url).await?;
    let mut nonce = None;
    let (acc_key, acc_url) = load_or_create_account(storage, &dir, &dir_url, &mut nonce).await?;

    let order_payload = serde_json::json!({
        "identifiers": [{ "type": "dns", "value": wildcard }]
    })
    .to_string();
    let order_resp = acme_jws_post(
        &dir.new_nonce,
        &acc_key,
        Some(&acc_url),
        &mut nonce,
        &dir.new_order,
        Some(&order_payload),
    )
    .await?;
    if order_resp.status < 200 || order_resp.status >= 300 {
        let msg = format!("ACME newOrder HTTP {}: {}", order_resp.status, order_resp.body);
        record_error(storage, &msg).await;
        return Err(Error::RustError(msg));
    }
    let order_url = order_resp
        .location
        .ok_or_else(|| Error::RustError("ACME newOrder missing Location".to_string()))?;
    let order_json: serde_json::Value = serde_json::from_str(&order_resp.body)
        .map_err(|e| Error::RustError(format!("ACME newOrder parse: {e}")))?;
    let authz_url = order_json
        .get("authorizations")
        .and_then(|a| a.as_array())
        .and_then(|a| a.first())
        .and_then(|v| v.as_str())
        .ok_or_else(|| Error::RustError("ACME order missing authorization URL".to_string()))?
        .to_string();
    let finalize_url = order_json
        .get("finalize")
        .and_then(|v| v.as_str())
        .ok_or_else(|| Error::RustError("ACME order missing finalize URL".to_string()))?
        .to_string();

    // Fetch authorization to find dns-01 challenge
    let authz_resp = acme_jws_post(
        &dir.new_nonce,
        &acc_key,
        Some(&acc_url),
        &mut nonce,
        &authz_url,
        None,
    )
    .await?;
    let authz_json: serde_json::Value = serde_json::from_str(&authz_resp.body)
        .map_err(|e| Error::RustError(format!("ACME authz parse: {e}")))?;
    let authz_status = authz_json.get("status").and_then(|v| v.as_str()).unwrap_or("");

    let leaf_key = SecretKey::random(&mut OsRng);
    let leaf_key_pem = leaf_key
        .to_pkcs8_pem(LineEnding::LF)
        .map_err(|e| Error::RustError(format!("leaf key PEM: {e}")))?
        .to_string();
    let csr_der = build_csr_der(&leaf_key, &wildcard);
    let csr_der_b64 = B64_URL.encode(&csr_der);

    if authz_status == "valid" {
        // Already authorized by LE (cached authz); jump straight to finalizing!
        let order = PendingAcmeOrder {
            state: "validating".to_string(),
            domain,
            wildcard,
            directory_url: dir_url,
            order_url,
            challenge_url: String::new(),
            finalize_url,
            dns_record_id: String::new(),
            leaf_key_pem,
            csr_der_b64,
            attempts: 0,
            started_at_ms: now_ms,
        };
        storage.put(KEY_ORDER, &order).await?;
        storage.set_alarm(std::time::Duration::from_millis(1_500)).await?;
        return Ok(serde_json::json!({ "started": true, "state": "validating" }));
    }

    let dns_chal = authz_json
        .get("challenges")
        .and_then(|c| c.as_array())
        .and_then(|arr| arr.iter().find(|c| c.get("type").and_then(|t| t.as_str()) == Some("dns-01")))
        .ok_or_else(|| Error::RustError("ACME authz missing dns-01 challenge".to_string()))?;
    let challenge_url = dns_chal
        .get("url")
        .and_then(|v| v.as_str())
        .ok_or_else(|| Error::RustError("ACME dns-01 missing url".to_string()))?
        .to_string();
    let token = dns_chal
        .get("token")
        .and_then(|v| v.as_str())
        .ok_or_else(|| Error::RustError("ACME dns-01 missing token".to_string()))?;

    let txt_fqdn = format!("_acme-challenge.{domain}");
    let txt_val = dns01_txt_value(token, &acc_key);
    let dns_record_id = cf_dns_replace_acme_txt(&cf_token, &zone_id, &txt_fqdn, &txt_val).await?;

    let order = PendingAcmeOrder {
        state: "dns_wait".to_string(),
        domain,
        wildcard,
        directory_url: dir_url,
        order_url,
        challenge_url,
        finalize_url,
        dns_record_id,
        leaf_key_pem,
        csr_der_b64,
        attempts: 0,
        started_at_ms: now_ms,
    };
    storage.put(KEY_ORDER, &order).await?;
    storage
        .set_alarm(std::time::Duration::from_millis(DNS_PROPAGATION_WAIT_MS as u64))
        .await?;
    Ok(serde_json::json!({
        "started": true,
        "state": "dns_wait",
        "txtFqdn": txt_fqdn
    }))
}

async fn finish_and_cleanup_order(
    storage: &Storage,
    env: &Env,
    order: &PendingAcmeOrder,
) {
    if !order.dns_record_id.is_empty() {
        if let Some(tok) = env_secret_opt(env, "CF_DNS_TOKEN") {
            if let Ok(zone_id) = cf_resolve_zone_id(env, &tok, &order.domain).await {
                cf_dns_delete(&tok, &zone_id, &order.dns_record_id).await;
            }
        }
    }
    let _ = storage.delete(KEY_ORDER).await;
}

pub async fn step_pending_order(storage: &Storage, env: &Env) -> Result<serde_json::Value> {
    let Some(mut order) = storage.get::<PendingAcmeOrder>(KEY_ORDER).await.ok().flatten() else {
        // No pending order; check if cert needs renewal (e.g. scheduled renewal alarm fired)
        return start_order_if_needed(storage, env, false).await;
    };

    order.attempts += 1;
    if order.attempts > MAX_ORDER_ATTEMPTS {
        let msg = format!("ACME order timed out in state {}", order.state);
        record_error(storage, &msg).await;
        finish_and_cleanup_order(storage, env, &order).await;
        return Ok(serde_json::json!({ "ok": false, "error": msg }));
    }

    let dir = acme_fetch_directory(&order.directory_url).await?;
    let mut nonce = None;
    let (acc_key, acc_url) =
        load_or_create_account(storage, &dir, &order.directory_url, &mut nonce).await?;

    if order.state == "dns_wait" {
        if !order.challenge_url.is_empty() {
            let resp = acme_jws_post(
                &dir.new_nonce,
                &acc_key,
                Some(&acc_url),
                &mut nonce,
                &order.challenge_url,
                Some("{}"),
            )
            .await?;
            if resp.status < 200 || resp.status >= 300 {
                let msg = format!(
                    "ACME challenge trigger HTTP {}: {}",
                    resp.status, resp.body
                );
                record_error(storage, &msg).await;
                finish_and_cleanup_order(storage, env, &order).await;
                return Ok(serde_json::json!({ "ok": false, "error": msg }));
            }
        }
        order.state = "validating".to_string();
        storage.put(KEY_ORDER, &order).await?;
        storage
            .set_alarm(std::time::Duration::from_millis(ACME_POLL_WAIT_MS as u64))
            .await?;
        return Ok(serde_json::json!({ "ok": true, "state": "validating" }));
    }

    // Poll current order status
    let ord_resp = acme_jws_post(
        &dir.new_nonce,
        &acc_key,
        Some(&acc_url),
        &mut nonce,
        &order.order_url,
        None,
    )
    .await?;
    let ord_json: serde_json::Value = serde_json::from_str(&ord_resp.body)
        .map_err(|e| Error::RustError(format!("ACME order poll parse: {e}")))?;
    let status = ord_json.get("status").and_then(|v| v.as_str()).unwrap_or("");

    if status == "invalid" {
        let msg = format!("ACME order invalid: {}", ord_resp.body);
        record_error(storage, &msg).await;
        finish_and_cleanup_order(storage, env, &order).await;
        return Ok(serde_json::json!({ "ok": false, "state": "invalid", "error": msg }));
    }

    let mut cert_url_opt = ord_json
        .get("certificate")
        .and_then(|v| v.as_str())
        .map(|s| s.to_string());

    if status == "ready" {
        let fin_payload = serde_json::json!({ "csr": order.csr_der_b64 }).to_string();
        let fin_resp = acme_jws_post(
            &dir.new_nonce,
            &acc_key,
            Some(&acc_url),
            &mut nonce,
            &order.finalize_url,
            Some(&fin_payload),
        )
        .await?;
        if fin_resp.status < 200 || fin_resp.status >= 300 {
            let msg = format!("ACME finalize HTTP {}: {}", fin_resp.status, fin_resp.body);
            record_error(storage, &msg).await;
            finish_and_cleanup_order(storage, env, &order).await;
            return Ok(serde_json::json!({ "ok": false, "error": msg }));
        }
        if let Ok(fin_json) = serde_json::from_str::<serde_json::Value>(&fin_resp.body) {
            if let Some(cu) = fin_json.get("certificate").and_then(|v| v.as_str()) {
                cert_url_opt = Some(cu.to_string());
            }
        }
        if cert_url_opt.is_none() {
            order.state = "finalizing".to_string();
            storage.put(KEY_ORDER, &order).await?;
            storage
                .set_alarm(std::time::Duration::from_millis(ACME_POLL_WAIT_MS as u64))
                .await?;
            return Ok(serde_json::json!({ "ok": true, "state": "finalizing" }));
        }
    }

    if let Some(cert_url) = cert_url_opt {
        let cert_resp = acme_jws_post(
            &dir.new_nonce,
            &acc_key,
            Some(&acc_url),
            &mut nonce,
            &cert_url,
            None,
        )
        .await?;
        if cert_resp.status < 200 || cert_resp.status >= 300 || !cert_resp.body.contains("BEGIN CERTIFICATE") {
            let msg = format!("ACME cert download HTTP {}: {}", cert_resp.status, cert_resp.body);
            record_error(storage, &msg).await;
            finish_and_cleanup_order(storage, env, &order).await;
            return Ok(serde_json::json!({ "ok": false, "error": msg }));
        }
        let now_ms = worker::Date::now().as_millis();
        let expires_at_ms = parse_cert_not_after_ms(&cert_resp.body)
            .unwrap_or_else(|| now_ms + 89 * 24 * 60 * 60 * 1000);
        let cached = CachedWildcardCert {
            domain: order.domain.clone(),
            wildcard: order.wildcard.clone(),
            key_pem: order.leaf_key_pem.clone(),
            cert_pem: cert_resp.body,
            issued_at_ms: now_ms,
            expires_at_ms,
        };
        storage.put(KEY_CERT, &cached).await?;
        let _ = storage.delete(KEY_LAST_ERROR).await;
        finish_and_cleanup_order(storage, env, &order).await;
        return Ok(serde_json::json!({
            "ok": true,
            "state": "valid",
            "wildcard": cached.wildcard,
            "expiresAtMs": cached.expires_at_ms
        }));
    }

    // Still pending or processing
    storage.put(KEY_ORDER, &order).await?;
    storage
        .set_alarm(std::time::Duration::from_millis(ACME_POLL_WAIT_MS as u64))
        .await?;
    Ok(serde_json::json!({
        "ok": true,
        "state": status,
        "attempts": order.attempts
    }))
}

async fn prune_old_dns_records(
    storage: &Storage,
    env: &Env,
    records: &mut HashMap<String, LanDnsEntry>,
    domain: &str,
) {
    if records.len() <= MAX_CACHED_DNS_IPS {
        return;
    }
    let Some(token) = env_secret_opt(env, "CF_DNS_TOKEN") else {
        return;
    };
    let Ok(zone_id) = cf_resolve_zone_id(env, &token, domain).await else {
        return;
    };
    let mut entries: Vec<(String, u64, String)> = records
        .iter()
        .map(|(ip, e)| (ip.clone(), e.last_seen_ms, e.record_id.clone()))
        .collect();
    entries.sort_by_key(|(_, seen, _)| *seen);
    let remove_count = entries.len().saturating_sub(PRUNE_TARGET_DNS_IPS);
    for (ip, _, rec_id) in entries.into_iter().take(remove_count) {
        cf_dns_delete(&token, &zone_id, &rec_id).await;
        records.remove(&ip);
    }
    let _ = storage.put(KEY_DNS_RECORDS, records).await;
}

pub async fn handle_lan_request(
    storage: &Storage,
    env: &Env,
    path: &str,
    method: Method,
    mut req: Request,
) -> Result<Response> {
    let domain = env_var_or(env, "LAN_TLS_DOMAIN", DEFAULT_LAN_DOMAIN);
    let wildcard = format!("*.{domain}");

    if path == "/api/v1/lan/status" && method == Method::Get {
        let cert = storage.get::<CachedWildcardCert>(KEY_CERT).await.ok().flatten();
        let order = storage.get::<PendingAcmeOrder>(KEY_ORDER).await.ok().flatten();
        let last_err = storage.get::<LastErrorState>(KEY_LAST_ERROR).await.ok().flatten();
        let records = storage
            .get::<HashMap<String, LanDnsEntry>>(KEY_DNS_RECORDS)
            .await
            .ok()
            .flatten()
            .unwrap_or_default();
        let now_ms = worker::Date::now().as_millis();
        let cert_valid = cert
            .as_ref()
            .map(|c| c.domain == domain && c.expires_at_ms > now_ms)
            .unwrap_or(false);
        return Response::from_json(&serde_json::json!({
            "ok": true,
            "domain": domain,
            "wildcard": wildcard,
            "cfTokenConfigured": env_secret_opt(env, "CF_DNS_TOKEN").is_some(),
            "certReady": cert_valid,
            "issuedAtMs": cert.as_ref().map(|c| c.issued_at_ms).unwrap_or(0),
            "expiresAtMs": cert.as_ref().map(|c| c.expires_at_ms).unwrap_or(0),
            "pendingOrderState": order.as_ref().map(|o| o.state.as_str()).unwrap_or(""),
            "pendingOrderAttempts": order.as_ref().map(|o| o.attempts).unwrap_or(0),
            "lastError": last_err.as_ref().map(|e| e.message.as_str()).unwrap_or(""),
            "registeredIpCount": records.len()
        }));
    }

    if path == "/api/v1/lan/renew" && method == Method::Post {
        let url = req.url()?;
        let force = url
            .query_pairs()
            .any(|(k, v)| k == "force" && (v == "1" || v == "true"));
        match start_order_if_needed(storage, env, force).await {
            Ok(v) => return Response::from_json(&serde_json::json!({ "ok": true, "result": v })),
            Err(e) => {
                return Ok(Response::from_json(&serde_json::json!({
                    "ok": false,
                    "error": e.to_string()
                }))?
                .with_status(500));
            }
        }
    }

    if path == "/api/v1/lan/cron" && method == Method::Post {
        let mut records = storage
            .get::<HashMap<String, LanDnsEntry>>(KEY_DNS_RECORDS)
            .await
            .ok()
            .flatten()
            .unwrap_or_default();
        prune_old_dns_records(storage, env, &mut records, &domain).await;
        let res = start_order_if_needed(storage, env, false).await;
        return match res {
            Ok(v) => Response::from_json(&serde_json::json!({ "ok": true, "result": v })),
            Err(e) => Response::from_json(&serde_json::json!({ "ok": false, "error": e.to_string() })),
        };
    }

    if path == "/api/v1/lan/discover" && method == Method::Get {
        let now_ms = worker::Date::now().as_millis();
        let url = req.url()?;
        let want_mdns = url
            .query_pairs()
            .find(|(k, _)| k == "mdns")
            .map(|(_, v)| sanitize_mdns_name(&v));
        let mut devices: Vec<LanDiscoveredDevice> = if let Some(dkey) = wan_discover_key(&req) {
            storage
                .get::<Vec<LanDiscoveredDevice>>(&dkey)
                .await
                .ok()
                .flatten()
                .unwrap_or_default()
        } else {
            Vec::new()
        };
        devices.retain(|d| now_ms.saturating_sub(d.last_seen_ms) <= DISCOVER_TTL_MS);
        devices.sort_by(|a, b| b.last_seen_ms.cmp(&a.last_seen_ms));
        let matched = want_mdns
            .as_deref()
            .and_then(|want| devices.iter().find(|d| d.mdns == want).cloned())
            .or_else(|| devices.first().cloned());
        return Response::from_json(&serde_json::json!({
            "ok": true,
            "domain": domain,
            "devices": devices,
            "matched": matched
        }));
    }

    if path == "/api/v1/lan/register" && method == Method::Post {
        let discover_key = wan_discover_key(&req);
        let body: LanRegisterReq = req.json().await?;
        let Some(ip_addr) = parse_rfc1918_ipv4(&body.ip) else {
            return Response::error("Only RFC1918 private LAN IPv4 addresses are allowed", 400);
        };
        let ip_str = ip_addr.to_string();
        let hostname = lan_hostname_for_ip(ip_addr, &domain);
        let port = body.port.unwrap_or(8765);
        let mdns = sanitize_mdns_name(&body.mdns);
        let wss_url = format!("wss://{hostname}:{port}/ws");
        let now_ms = worker::Date::now().as_millis();

        // Record ephemeral same-WAN-IP discovery entry for zero-config browser auto-discovery
        if let Some(dkey) = discover_key {
            let mut list = storage
                .get::<Vec<LanDiscoveredDevice>>(&dkey)
                .await
                .ok()
                .flatten()
                .unwrap_or_default();
            list.retain(|d| {
                now_ms.saturating_sub(d.last_seen_ms) <= DISCOVER_TTL_MS
                    && !(d.ip == ip_str && d.port == port)
            });
            list.push(LanDiscoveredDevice {
                ip: ip_str.clone(),
                port,
                hostname: hostname.clone(),
                wss_url: wss_url.clone(),
                mdns: mdns.clone(),
                last_seen_ms: now_ms,
            });
            list.sort_by(|a, b| b.last_seen_ms.cmp(&a.last_seen_ms));
            list.truncate(MAX_DEVICES_PER_WAN);
            let _ = storage.put(&dkey, &list).await;
        }

        // Ensure DNS A record exists for <a-b-c-d>.lan.pokebw.dev -> a.b.c.d
        let mut records = storage
            .get::<HashMap<String, LanDnsEntry>>(KEY_DNS_RECORDS)
            .await
            .ok()
            .flatten()
            .unwrap_or_default();
        let need_cf_upsert = match records.get_mut(&ip_str) {
            Some(entry) if entry.hostname == hostname => {
                entry.last_seen_ms = now_ms;
                false
            }
            _ => true,
        };
        if need_cf_upsert {
            let Some(cf_token) = env_secret_opt(env, "CF_DNS_TOKEN") else {
                return Response::error("CF_DNS_TOKEN secret not configured", 503);
            };
            let zone_id = cf_resolve_zone_id(env, &cf_token, &domain).await?;
            let rec_id = cf_dns_upsert_a(&cf_token, &zone_id, &hostname, &ip_str).await?;
            records.insert(
                ip_str.clone(),
                LanDnsEntry {
                    record_id: rec_id,
                    hostname: hostname.clone(),
                    last_seen_ms: now_ms,
                },
            );
            prune_old_dns_records(storage, env, &mut records, &domain).await;
        }
        storage.put(KEY_DNS_RECORDS, &records).await?;

        // Kick off automated cert issuance/renewal in background if needed
        let cert = storage.get::<CachedWildcardCert>(KEY_CERT).await.ok().flatten();
        if cert_needs_renewal(cert.as_ref(), &domain, now_ms) {
            let _ = start_order_if_needed(storage, env, false).await;
        }

        let order = storage.get::<PendingAcmeOrder>(KEY_ORDER).await.ok().flatten();
        let cert_valid = cert
            .as_ref()
            .map(|c| c.domain == domain && c.expires_at_ms > now_ms)
            .unwrap_or(false);

        let mut resp_obj = serde_json::json!({
            "ok": true,
            "ip": ip_str,
            "hostname": hostname,
            "wssUrl": wss_url,
            "certReady": cert_valid,
            "certExpiresAtMs": cert.as_ref().map(|c| c.expires_at_ms).unwrap_or(0),
            "certStatus": if cert_valid {
                "ready"
            } else if let Some(ref o) = order {
                o.state.as_str()
            } else {
                "pending"
            }
        });

        if cert_valid {
            if let Some(c) = cert {
                if body.have_expires_at_ms != c.expires_at_ms {
                    resp_obj["certPem"] = serde_json::Value::String(c.cert_pem);
                    resp_obj["keyPem"] = serde_json::Value::String(c.key_pem);
                }
            }
        }
        return Response::from_json(&resp_obj);
    }

    Response::error("Not found", 404)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rfc1918_validation_and_hostname() {
        assert_eq!(
            lan_hostname_for_ip(parse_rfc1918_ipv4("192.168.1.42").unwrap(), "lan.pokebw.dev"),
            "192-168-1-42.lan.pokebw.dev"
        );
        assert!(parse_rfc1918_ipv4("10.0.0.5").is_some());
        assert!(parse_rfc1918_ipv4("172.16.0.1").is_some());
        assert!(parse_rfc1918_ipv4("172.31.255.254").is_some());
        assert!(parse_rfc1918_ipv4("172.15.0.1").is_none());
        assert!(parse_rfc1918_ipv4("172.32.0.1").is_none());
        assert!(parse_rfc1918_ipv4("8.8.8.8").is_none());
        assert!(parse_rfc1918_ipv4("127.0.0.1").is_none());
        assert!(parse_rfc1918_ipv4("169.254.1.1").is_none());
        assert!(parse_rfc1918_ipv4("not-an-ip").is_none());
    }

    #[test]
    fn csr_verifies_with_openssl() {
        let sk = SecretKey::random(&mut OsRng);
        let csr = build_csr_der(&sk, "*.lan.pokebw.dev");
        let tmp = std::env::temp_dir().join("pokebw_test_csr.der");
        std::fs::write(&tmp, &csr).unwrap();
        let out = std::process::Command::new("openssl")
            .args(["req", "-inform", "DER", "-in", tmp.to_str().unwrap(), "-verify", "-noout", "-text"])
            .output()
            .expect("openssl installed");
        let _ = std::fs::remove_file(&tmp);
        let stdout = String::from_utf8_lossy(&out.stdout);
        let stderr = String::from_utf8_lossy(&out.stderr);
        assert!(
            out.status.success(),
            "openssl CSR verification failed:\nstdout: {stdout}\nstderr: {stderr}"
        );
        assert!(stdout.contains("DNS:*.lan.pokebw.dev"), "SAN missing in CSR:\n{stdout}");
        assert!(stdout.contains("CN=*.lan.pokebw.dev") || stdout.contains("CN = *.lan.pokebw.dev"), "CN missing:\n{stdout}");
    }

    #[test]
    fn parse_real_x509_not_after() {
        // Generate a real self-signed EC cert with openssl and verify notAfter parsing
        let key_path = std::env::temp_dir().join("pokebw_test_key.pem");
        let cert_path = std::env::temp_dir().join("pokebw_test_cert.pem");
        let status = std::process::Command::new("openssl")
            .args([
                "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
                "-nodes", "-keyout", key_path.to_str().unwrap(),
                "-out", cert_path.to_str().unwrap(),
                "-days", "90", "-subj", "/CN=*.lan.pokebw.dev",
            ])
            .output()
            .expect("openssl installed");
        assert!(status.status.success(), "openssl cert gen failed: {:?}", status);
        let pem = std::fs::read_to_string(&cert_path).unwrap();
        let _ = std::fs::remove_file(&key_path);
        let _ = std::fs::remove_file(&cert_path);
        let exp_ms = parse_cert_not_after_ms(&pem).expect("should parse notAfter");
        let now_ms = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap()
            .as_millis() as u64;
        let diff_days = (exp_ms as i128 - now_ms as i128) / (86_400_000i128);
        assert!((89..=90).contains(&diff_days), "expected ~90 days, got {diff_days}");
    }

    #[test]
    fn jws_and_dns01_values() {
        let sk = SecretKey::random(&mut OsRng);
        let tp = jwk_thumbprint(&sk);
        assert_eq!(tp.len(), 43); // 32 bytes SHA-256 base64url no pad
        let txt = dns01_txt_value("test-token-123", &sk);
        assert_eq!(txt.len(), 43);
        let jws = sign_jws(&sk, Some("https://acme/acct/1"), "nonce123", "https://acme/order", Some("{}"));
        let v: serde_json::Value = serde_json::from_str(&jws).unwrap();
        assert!(v.get("protected").and_then(|s| s.as_str()).is_some());
        assert!(v.get("signature").and_then(|s| s.as_str()).unwrap().len() == 86); // 64 bytes base64url
    }
}
