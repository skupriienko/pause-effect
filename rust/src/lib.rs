//! Zero-dependency Rust prosodic & orthographic pause-boundary scanner with C-ABI exports.

use std::collections::HashSet;
use std::ffi::{CStr, CString};
use std::os::raw::c_char;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PauseKind {
    Heading,
    Definitional,
    Terminal,
    SemicolonDash,
    ClauseComma,
    ParentheticalQuote,
}

impl PauseKind {
    pub fn as_str(self) -> &'static str {
        match self {
            PauseKind::Heading => "HEADING",
            PauseKind::Definitional => "DEFINITIONAL",
            PauseKind::Terminal => "TERMINAL",
            PauseKind::SemicolonDash => "SEMICOLON_DASH",
            PauseKind::ClauseComma => "CLAUSE_COMMA",
            PauseKind::ParentheticalQuote => "PARENTHETICAL_QUOTE",
        }
    }

    pub fn weight(self) -> f64 {
        match self {
            PauseKind::Heading => 3.0,
            PauseKind::Definitional => 2.4,
            PauseKind::Terminal => 2.0,
            PauseKind::SemicolonDash => 1.6,
            PauseKind::ClauseComma => 1.2,
            PauseKind::ParentheticalQuote => 1.1,
        }
    }

    pub fn polarity(self) -> &'static str {
        match self {
            PauseKind::Heading | PauseKind::Definitional => "theme",
            PauseKind::Terminal | PauseKind::SemicolonDash | PauseKind::ClauseComma => "rheme",
            PauseKind::ParentheticalQuote => "modifier",
        }
    }
}

#[derive(Debug, Clone)]
pub struct PauseAnchor {
    pub token: String,
    pub phrase: String,
    pub kind: PauseKind,
    pub weight: f64,
    pub polarity: &'static str,
    pub position_ratio: f64,
    pub char_offset: usize,
}

#[derive(Debug, Clone)]
pub struct ScanResult {
    pub language: String,
    pub total_tokens: usize,
    pub anchors: Vec<PauseAnchor>,
}

fn is_word_char(ch: char) -> bool {
    ch.is_alphanumeric() || ch == '_' || ch == '\'' || ch == '’' || ch == '-'
}

fn is_stopword(word: &str, lang: &str) -> bool {
    match lang {
        "uk" => matches!(
            word,
            "а" | "або" | "але" | "би" | "без" | "бо" | "був" | "буде" | "бути" | "в" | "вам"
                | "вами" | "вас" | "ваш" | "вже" | "від" | "він" | "вона" | "вони" | "воно"
                | "все" | "всі" | "де" | "для" | "до" | "дуже" | "є" | "ж" | "же" | "з" | "за"
                | "зі" | "і" | "із" | "й" | "його" | "її" | "їх" | "коли" | "лише" | "ми"
                | "може" | "на" | "над" | "нам" | "нас" | "наш" | "не" | "ні" | "но" | "об"
                | "от" | "під" | "після" | "по" | "при" | "про" | "проти" | "саме" | "себе"
                | "серед" | "собі" | "та" | "так" | "також" | "там" | "те" | "теж" | "ти"
                | "то" | "того" | "тоді" | "той" | "тому" | "тут" | "у" | "хоч" | "це" | "цей"
                | "цих" | "цього" | "чи" | "через" | "що" | "щоб" | "як" | "яка" | "яке"
                | "які" | "якщо"
        ),
        "de" => matches!(
            word,
            "aber" | "als" | "am" | "an" | "auch" | "auf" | "aus" | "bei" | "bin" | "bis"
                | "da" | "das" | "dass" | "dem" | "den" | "der" | "des" | "die" | "dies"
                | "doch" | "durch" | "ein" | "eine" | "einem" | "einen" | "einer" | "er"
                | "es" | "für" | "hat" | "ich" | "im" | "in" | "ist" | "mit" | "nach"
                | "nicht" | "nur" | "oder" | "sie" | "sind" | "so" | "über" | "um" | "und"
                | "unter" | "von" | "vor" | "war" | "was" | "wenn" | "wie" | "wir" | "zu"
                | "zum" | "zur"
        ),
        "fr" => matches!(
            word,
            "à" | "au" | "aux" | "avec" | "ce" | "ces" | "dans" | "de" | "des" | "du"
                | "elle" | "en" | "est" | "et" | "être" | "il" | "ils" | "je" | "la" | "le"
                | "les" | "leur" | "mais" | "ne" | "nous" | "ou" | "par" | "pas" | "pour"
                | "que" | "qui" | "se" | "son" | "sur" | "un" | "une" | "vous"
        ),
        "es" => matches!(
            word,
            "a" | "al" | "como" | "con" | "de" | "del" | "el" | "en" | "es" | "esta"
                | "este" | "la" | "las" | "le" | "lo" | "los" | "más" | "no" | "o" | "para"
                | "pero" | "por" | "que" | "se" | "sin" | "su" | "sus" | "un" | "una" | "y"
        ),
        _ => matches!(
            word,
            "a" | "about" | "above" | "after" | "again" | "against" | "all" | "also" | "am"
                | "an" | "and" | "any" | "are" | "as" | "at" | "be" | "because" | "been"
                | "before" | "being" | "below" | "between" | "both" | "but" | "by" | "can"
                | "could" | "did" | "do" | "does" | "doing" | "down" | "during" | "each"
                | "even" | "few" | "for" | "from" | "further" | "had" | "has" | "have"
                | "having" | "he" | "her" | "here" | "hers" | "herself" | "him" | "himself"
                | "his" | "how" | "i" | "if" | "in" | "into" | "is" | "it" | "its"
                | "itself" | "just" | "many" | "may" | "me" | "might" | "more" | "most"
                | "must" | "my" | "myself" | "no" | "nor" | "not" | "now" | "of" | "off"
                | "on" | "once" | "only" | "or" | "other" | "our" | "ours" | "ourselves"
                | "out" | "over" | "own" | "same" | "shall" | "she" | "should" | "so"
                | "some" | "such" | "than" | "that" | "the" | "their" | "theirs" | "them"
                | "themselves" | "then" | "there" | "these" | "they" | "this" | "those"
                | "through" | "to" | "too" | "under" | "until" | "up" | "very" | "was"
                | "we" | "well" | "were" | "what" | "when" | "where" | "which" | "while"
                | "who" | "whom" | "why" | "will" | "with" | "would" | "you" | "your"
                | "yours" | "yourself" | "yourselves"
        ),
    }
}

fn is_abbreviation(tok_lower: &str) -> bool {
    matches!(
        tok_lower,
        "e.g" | "i.e" | "etc" | "vs" | "dr" | "mr" | "mrs" | "ms" | "prof" | "sr" | "jr"
            | "inc" | "ltd" | "corp" | "fig" | "eq" | "vol" | "no" | "al" | "u.s.a" | "u.s"
            | "u.k" | "м" | "вул" | "ім" | "т.д" | "т.ін" | "р" | "рр" | "ст" | "проф"
            | "акад" | "доц" | "див" | "пор" | "стор"
    )
}

pub fn detect_language(text: &str) -> String {
    if text.is_empty() {
        return "en".to_string();
    }
    let mut cyr = 0usize;
    let mut alpha = 0usize;
    for ch in text.chars() {
        if ch.is_alphabetic() {
            alpha += 1;
            if ('\u{0400}'..='\u{04FF}').contains(&ch) {
                cyr += 1;
            }
        }
    }
    if alpha > 0 && (cyr as f64 / alpha as f64) >= 0.25 {
        return "uk".to_string();
    }
    let prefix: String = text.chars().take(2000).collect();
    let words: Vec<String> = prefix
        .split_whitespace()
        .map(|w| w.trim_matches(|c: char| ".,!?;:\"'()[]{}".contains(c)).to_lowercase())
        .collect();
    let mut best_lang = "en";
    let mut best_hits: isize = -1;
    for lang in ["en", "de", "fr", "es"] {
        let hits = words.iter().filter(|w| is_stopword(w, lang)).count() as isize;
        if hits > best_hits {
            best_hits = hits;
            best_lang = lang;
        }
    }
    best_lang.to_string()
}

fn find_protected_ranges(text: &str) -> Vec<(usize, usize)> {
    let mut ranges = Vec::new();
    let mut i = 0usize;
    while i < text.len() {
        let rest = &text[i..];
        if rest.starts_with("http://") || rest.starts_with("https://") || rest.starts_with("www.") {
            let start = i;
            let mut end = i;
            for (rel, ch) in rest.char_indices() {
                if ch.is_whitespace() {
                    break;
                }
                end = start + rel + ch.len_utf8();
            }
            ranges.push((start, end));
            i = end.max(i + 1);
            continue;
        }
        let ch = rest.chars().next().unwrap();
        if ch == '@' {
            let mut start = i;
            while start > 0 && !text[..start].chars().next_back().unwrap_or(' ').is_whitespace() {
                let prev = text[..start].chars().next_back().unwrap();
                start -= prev.len_utf8();
            }
            let mut end = i + 1;
            for (rel, next_ch) in text[i + 1..].char_indices() {
                if next_ch.is_whitespace() {
                    break;
                }
                end = i + 1 + rel + next_ch.len_utf8();
            }
            if start < i && end > i + 1 && text[i + 1..end].contains('.') {
                ranges.push((start, end));
                i = end;
                continue;
            }
        }
        i += ch.len_utf8();
    }
    ranges
}

fn inside_protected(idx: usize, ranges: &[(usize, usize)]) -> bool {
    ranges.iter().any(|&(s, e)| idx >= s && idx < e)
}

fn tokenize_words_simple(text: &str) -> Vec<String> {
    let mut out = Vec::new();
    let mut cur = String::new();
    for ch in text.chars() {
        if ch.is_alphanumeric() {
            cur.push(ch);
        } else if (ch == '\'' || ch == '’' || ch == '-') && !cur.is_empty() {
            cur.push(ch);
        } else if !cur.is_empty() {
            while cur.ends_with(['\'', '’', '-']) {
                cur.pop();
            }
            if !cur.is_empty() {
                out.push(cur.clone());
                cur.clear();
            }
        }
    }
    while cur.ends_with(['\'', '’', '-']) {
        cur.pop();
    }
    if !cur.is_empty() {
        out.push(cur);
    }
    out
}

fn extract_left_phrase(left_tokens: &[String], lang: &str, max_phrase_words: usize) -> Option<(String, String)> {
    let head_raw = left_tokens.last()?;
    let head = head_raw.to_lowercase();
    if head.chars().count() <= 1 || head.chars().all(|c| c.is_ascii_digit()) || is_stopword(&head, lang) {
        return None;
    }
    let mut parts = vec![head.clone()];
    for prev in left_tokens[..left_tokens.len() - 1].iter().rev() {
        if parts.len() >= max_phrase_words {
            break;
        }
        let norm = prev.to_lowercase();
        if norm.chars().count() <= 1 || norm.chars().all(|c| c.is_ascii_digit()) || is_stopword(&norm, lang) {
            break;
        }
        parts.push(norm);
    }
    parts.reverse();
    Some((head, parts.join(" ")))
}

pub fn scan_pauses(text: &str, language: &str, max_phrase_words: usize) -> ScanResult {
    let resolved_lang = if language == "auto" {
        detect_language(text)
    } else {
        language.to_string()
    };
    if text.trim().is_empty() {
        return ScanResult {
            language: resolved_lang,
            total_tokens: 0,
            anchors: Vec::new(),
        };
    }

    let protected = find_protected_ranges(text);
    let total_tokens = tokenize_words_simple(text).len();
    let total_chars = text.chars().count().max(1) as f64;
    let mut anchors = Vec::new();
    let mut seen_offsets = HashSet::new();

    // Structural heading pass (char offsets)
    let mut char_pos = 0usize;
    for line in text.split_inclusive('\n') {
        let trimmed_start = line.trim_start();
        let lead_chars = line.chars().count() - trimmed_start.chars().count();
        if trimmed_start.starts_with('#') {
            let body = trimmed_start.trim_start_matches('#').trim();
            let h_tokens: Vec<String> = tokenize_words_simple(body)
                .into_iter()
                .map(|t| t.to_lowercase())
                .filter(|t| t.chars().count() > 1 && !is_stopword(t, &resolved_lang))
                .collect();
            if let Some(last) = h_tokens.last() {
                let phrase = h_tokens.iter().take(max_phrase_words).cloned().collect::<Vec<_>>().join(" ");
                let pos = char_pos + lead_chars;
                seen_offsets.insert(pos);
                anchors.push(PauseAnchor {
                    token: last.clone(),
                    phrase,
                    kind: PauseKind::Heading,
                    weight: PauseKind::Heading.weight(),
                    polarity: PauseKind::Heading.polarity(),
                    position_ratio: pos as f64 / total_chars,
                    char_offset: pos,
                });
            }
        }
        char_pos += line.chars().count();
    }

    let chars: Vec<(usize, char)> = text.char_indices().collect();
    let mut clause_tokens: Vec<String> = Vec::new();
    let mut current_token = String::new();
    let mut idx = 0usize;
    while idx < chars.len() {
        let (byte_idx, ch) = chars[idx];
        if is_word_char(ch) && !inside_protected(byte_idx, &protected) {
            current_token.push(ch);
            idx += 1;
            continue;
        }
        if !current_token.is_empty() {
            if ch == '.'
                && idx + 1 < chars.len()
                && chars[idx + 1].1.is_alphabetic()
                && current_token.chars().count() <= 3
            {
                current_token.push(ch);
                idx += 1;
                continue;
            }
            clause_tokens.push(current_token.clone());
            current_token.clear();
        }

        let prev_ch = if idx > 0 { Some(chars[idx - 1].1) } else { None };
        let next_ch = if idx + 1 < chars.len() { Some(chars[idx + 1].1) } else { None };
        let kind = match ch {
            ':' if matches!(next_ch, Some(' ') | Some('\t') | Some('\n') | Some('\r') | None) => {
                Some(PauseKind::Definitional)
            }
            '.' | '!' | '?' | '…' | '。' | '！' | '？' => Some(PauseKind::Terminal),
            ';' | '—' => Some(PauseKind::SemicolonDash),
            '–' if prev_ch.is_none_or(|c| c.is_whitespace()) && next_ch.is_some_and(|c| c.is_whitespace()) => {
                Some(PauseKind::SemicolonDash)
            }
            ',' | '，' | '、' => Some(PauseKind::ClauseComma),
            ')' | ']' | '}' | '"' | '”' | '»' => Some(PauseKind::ParentheticalQuote),
            _ => None,
        };

        if let Some(p_kind) = kind {
            if let Some(last_tok) = clause_tokens.last() {
                let prev_digit = prev_ch.is_some_and(|c| c.is_ascii_digit());
                let next_digit = next_ch.is_some_and(|c| c.is_ascii_digit());
                let is_false = inside_protected(byte_idx, &protected)
                    || (matches!(ch, '.' | ',' | ':') && prev_digit && next_digit)
                    || (ch == ':' && (prev_ch == Some(':') || next_ch == Some(':')))
                    || (ch == '.' && next_ch.is_some_and(|c| c.is_alphanumeric()))
                    || (ch == '.' && is_abbreviation(&last_tok.to_lowercase()))
                    || (ch == '.'
                        && last_tok.chars().count() == 1
                        && last_tok.chars().all(|c| c.is_alphabetic())
                        && next_ch == Some(' '));

                if !is_false {
                    if let Some((head, phrase)) = extract_left_phrase(&clause_tokens, &resolved_lang, max_phrase_words) {
                        if !seen_offsets.contains(&idx) {
                            anchors.push(PauseAnchor {
                                token: head,
                                phrase,
                                kind: p_kind,
                                weight: p_kind.weight(),
                                polarity: p_kind.polarity(),
                                position_ratio: idx as f64 / total_chars,
                                char_offset: idx,
                            });
                        }
                    }
                    clause_tokens.clear();
                }
            }
        } else if ch == '\n' {
            clause_tokens.clear();
        }
        idx += 1;
    }

    ScanResult {
        language: resolved_lang,
        total_tokens,
        anchors,
    }
}

fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

pub fn scan_result_to_json(res: &ScanResult) -> String {
    let mut out = String::with_capacity(512 + res.anchors.len() * 96);
    out.push_str("{\"language\":");
    out.push_str(&json_escape(&res.language));
    out.push_str(",\"total_tokens\":");
    out.push_str(&res.total_tokens.to_string());
    out.push_str(",\"anchors\":[");
    for (idx, a) in res.anchors.iter().enumerate() {
        if idx > 0 {
            out.push(',');
        }
        out.push_str("{\"token\":");
        out.push_str(&json_escape(&a.token));
        out.push_str(",\"phrase\":");
        out.push_str(&json_escape(&a.phrase));
        out.push_str(",\"kind\":");
        out.push_str(&json_escape(a.kind.as_str()));
        out.push_str(",\"weight\":");
        out.push_str(&format!("{:.4}", a.weight));
        out.push_str(",\"polarity\":");
        out.push_str(&json_escape(a.polarity));
        out.push_str(",\"position_ratio\":");
        out.push_str(&format!("{:.6}", a.position_ratio));
        out.push_str(",\"char_offset\":");
        out.push_str(&a.char_offset.to_string());
        out.push('}');
    }
    out.push_str("]}");
    out
}

/// C-ABI entrypoint: returns a heap-allocated UTF-8 JSON string freed via `pause_effect_free_string`.
#[no_mangle]
pub unsafe extern "C" fn pause_effect_scan_json(
    text_ptr: *const c_char,
    lang_ptr: *const c_char,
    max_phrase_words: usize,
) -> *mut c_char {
    if text_ptr.is_null() {
        return std::ptr::null_mut();
    }
    let text = match unsafe { CStr::from_ptr(text_ptr) }.to_str() {
        Ok(s) => s,
        Err(_) => return std::ptr::null_mut(),
    };
    let lang = if lang_ptr.is_null() {
        "auto"
    } else {
        unsafe { CStr::from_ptr(lang_ptr) }.to_str().unwrap_or("auto")
    };
    let res = scan_pauses(text, lang, max_phrase_words.max(1));
    let json = scan_result_to_json(&res);
    match CString::new(json) {
        Ok(cstr) => cstr.into_raw(),
        Err(_) => std::ptr::null_mut(),
    }
}

/// Frees strings allocated by `pause_effect_scan_json`.
#[no_mangle]
pub unsafe extern "C" fn pause_effect_free_string(ptr: *mut c_char) {
    if !ptr.is_null() {
        drop(unsafe { CString::from_raw(ptr) });
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_scan_pauses_basic_and_false_pause_guard() {
        let text = "Visit https://www.python.org/ for v2.0.0 and 3.14 benchmarks. Dr. Smith tested 1,000 servers; speed remained high.";
        let res = scan_pauses(text, "auto", 3);
        assert_eq!(res.language, "en");
        let tokens: Vec<&str> = res.anchors.iter().map(|a| a.token.as_str()).collect();
        assert!(!tokens.contains(&"dr"));
        assert!(!tokens.contains(&"3"));
        assert!(tokens.contains(&"benchmarks"));
        assert!(tokens.contains(&"servers"));
        assert!(tokens.contains(&"high"));
    }

    #[test]
    fn test_scan_pauses_heading_and_definitional() {
        let text = "# Sparse Context\nInvariant: deterministic pauses, fast routing.";
        let res = scan_pauses(text, "en", 3);
        assert_eq!(res.anchors[0].kind, PauseKind::Heading);
        assert!(res.anchors.iter().any(|a| a.kind == PauseKind::Definitional && a.token == "invariant"));
        assert!(res.anchors.iter().any(|a| a.kind == PauseKind::ClauseComma && a.phrase == "deterministic pauses"));
    }

    #[test]
    fn test_scan_pauses_ukrainian_and_json_roundtrip() {
        let text = "Архітектура: нейромережі працюють у м. Київ, забезпечуючи швидкість.";
        let res = scan_pauses(text, "auto", 3);
        assert_eq!(res.language, "uk");
        let tokens: Vec<&str> = res.anchors.iter().map(|a| a.token.as_str()).collect();
        assert!(!tokens.contains(&"м"));
        assert!(tokens.contains(&"швидкість"));
        let json = scan_result_to_json(&res);
        assert!(json.contains("\"language\":\"uk\""));
    }
}
