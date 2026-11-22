// Node.js standard library only. Never reads a database or invokes an AI model.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const args = process.argv.slice(2);
const directoryIndex = args.indexOf('--data-dir');
let validArgs = true;
const seenArgs = new Set();
for (let i = 0; i < args.length; i++) {
  const flag = args[i];
  if (!['--render', '--data-dir'].includes(flag) || seenArgs.has(flag)) { validArgs = false; break; }
  seenArgs.add(flag);
  if (flag === '--data-dir' && (!args[++i] || args[i].startsWith('--'))) { validArgs = false; break; }
}
if (!validArgs) {
  console.error('Usage: node scripts/validate_phase4_data.mjs [--data-dir PATH] [--render]');
  process.exit(1);
}
const projectRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const dataDir = directoryIndex >= 0 ? path.resolve(args[directoryIndex + 1]) : path.join(projectRoot, 'data/phase4/pilot');
const errors = [];
const check = (condition, message) => { if (!condition) errors.push(message); };
const nonempty = x => typeof x === 'string' && x.trim().length > 0;
const dateValid = x => {
  if (typeof x !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(x)) return false;
  const d = new Date(x + 'T00:00:00Z');
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === x;
};
function readJsonl(name) {
  const rows = [];
  for (const [i, line] of fs.readFileSync(path.join(dataDir, name), 'utf8').replace(/^\uFEFF/, '').split(/\r?\n/).entries()) {
    if (!line.trim()) continue;
    try { rows.push(JSON.parse(line)); } catch (e) { errors.push(`${name}:${i + 1}: invalid JSON: ${e.message}`); }
  }
  return rows;
}
function unique(rows, key, context) {
  const values = rows.map(r => r[key]);
  check(values.every(v => nonempty(v) || Number.isInteger(v)), `${context}: missing/invalid ${key}`);
  check(new Set(values).size === values.length, `${context}: duplicate ${key}`);
}
function validateEvents(events, units, kind, context) {
  if (!Array.isArray(events)) { errors.push(`${context}: ${kind} must be an array`); return; }
  unique(events, 'id', `${context}/${kind}`);
  const states = kind === 'decision_events' ? ['active', 'superseded', 'retracted'] : ['active', 'superseded', 'cancelled'];
  const map = new Map(events.map(e => [e.id, e]));
  for (const e of events) {
    check(states.includes(e.state), `${context}/${e.id}: invalid state`);
    check(nonempty(kind === 'decision_events' ? e.text : e.task), `${context}/${e.id}: empty content`);
    const refs = e.source_unit_ids;
    check(Array.isArray(refs) && refs.length > 0 && new Set(refs).size === refs.length && refs.every(r => units.has(r)), `${context}/${e.id}: invalid source references`);
    if (kind === 'gold_actions') {
      check(e.assignee === null || nonempty(e.assignee), `${context}/${e.id}: invalid assignee`);
      check(e.deadline_raw === null || nonempty(e.deadline_raw), `${context}/${e.id}: invalid deadline_raw`);
      check(e.deadline_date === null || dateValid(e.deadline_date), `${context}/${e.id}: invalid deadline_date`);
    }
    if (e.supersedes !== null) {
      const old = map.get(e.supersedes);
      check(Boolean(old) && old !== e && old.state !== 'active', `${context}/${e.id}: invalid supersedes target`);
      const seen = new Set([e.id]);
      let cursor = e.supersedes;
      while (cursor && map.has(cursor)) {
        if (seen.has(cursor)) { errors.push(`${context}/${e.id}: cyclic supersedes`); break; }
        seen.add(cursor); cursor = map.get(cursor).supersedes;
      }
    }
  }
}
let dialogues, annotations, manifest;
try {
  dialogues = readJsonl('dialogues.jsonl');
  annotations = readJsonl('annotations.jsonl');
  manifest = JSON.parse(fs.readFileSync(path.join(dataDir, 'manifest.json'), 'utf8').replace(/^\uFEFF/, ''));
  unique(dialogues, 'sample_id', 'dialogues');
  unique(annotations, 'sample_id', 'annotations');
  check(dialogues.length > 0 && dialogues.length === annotations.length, 'input/annotation count mismatch or empty dataset');
  check(manifest.schema_version === '1.0' && manifest.purpose === 'pilot_development' && manifest.final_test_eligible === false, 'manifest must reserve pilot for development, not final test');
  check(Array.isArray(manifest.samples), 'manifest.samples must be an array');
  const entries = Array.isArray(manifest.samples) ? manifest.samples : [];
  unique(entries, 'sample_id', 'manifest');
  check(entries.length === dialogues.length, 'manifest count mismatch');
  const ann = new Map(annotations.map(a => [a.sample_id, a]));
  const counts = {};
  let pending = 0;
  for (const d of dialogues) {
    const id = d.sample_id, a = ann.get(id), m = entries.find(x => x.sample_id === id);
    check(d.schema_version === '1.0' && nonempty(d.group_id), `${id}: invalid version/group`);
    check(m && m.group_id === d.group_id && m.role === 'pilot_development', `${id}: manifest group/role mismatch`);
    check(d.metadata?.source_type === 'ai_authored_synthetic' && nonempty(d.metadata?.generated_by) && d.metadata?.audio_available === false, `${id}: pilot provenance/audio metadata missing`);
    const input = d.input;
    if (!input || !Array.isArray(input.segments)) { errors.push(`${id}: missing input.segments`); continue; }
    check(input.meeting_id === null && input.date_basis === 'synthetic_scenario' && dateValid(input.meeting_date), `${id}: invalid pilot meeting/date`);
    check(input.actions === null, `${id}: pilot must not inject gold/predicted actions before part 3 runs`);
    check(input.segments.length >= 20 && input.segments.length <= 50, `${id}: expected 20–50 pilot units`);
    unique(input.segments, 'id', id + '/segments');
    for (const [i, s] of input.segments.entries()) {
      check(s.sequence_order === i && nonempty(s.speaker) && nonempty(s.text), `${id}/${s.id}: invalid order/speaker/text`);
      check(s.start === null && s.end === null, `${id}/${s.id}: synthetic pilot must not invent audio timestamps`);
    }
    check(!('reference_summary' in input) && !('gold_actions' in input) && !('units' in input), `${id}: gold data leaked into input`);
    if (!a || !Array.isArray(a.units)) { errors.push(`${id}: missing annotations`); continue; }
    check(a.schema_version === '1.0' && nonempty(a.annotator), `${id}: invalid annotation metadata`);
    check(['draft_pending_human_review', 'human_reviewed'].includes(a.review_status), `${id}: invalid review status`);
    check(['draft_pending_human_review', 'human_reviewed'].includes(d.metadata?.review_status), `${id}: invalid input provenance status`);
    // input provenance retains its original draft status; annotation status is authoritative for review.
    if (a.review_status === 'human_reviewed') check(nonempty(a.reviewed_by), `${id}: human_reviewed needs reviewed_by`);
    else pending++;
    unique(a.units, 'unit_id', id + '/units');
    unique(a.units, 'segment_id', id + '/unit-segment-mapping');
    check(a.units.length === input.segments.length, `${id}: expected one pilot unit per segment`);
    const segments = new Map(input.segments.map(s => [s.id, s]));
    const units = new Map(a.units.map(u => [u.unit_id, u]));
    for (const u of a.units) {
      check(segments.has(u.segment_id) && segments.get(u.segment_id).text === u.text, `${id}/${u.unit_id}: source text mismatch`);
      check(['THAO_LUAN', 'QUYET_DINH', 'GIAO_VIEC', 'KHAC'].includes(u.label), `${id}/${u.unit_id}: invalid label`);
      counts[u.label] = (counts[u.label] || 0) + 1;
    }
    check(nonempty(a.reference_summary), `${id}: empty reference summary`);
    check(Array.isArray(a.summary_source_unit_ids) && a.summary_source_unit_ids.length > 0 && new Set(a.summary_source_unit_ids).size === a.summary_source_unit_ids.length && a.summary_source_unit_ids.every(r => units.has(r)), `${id}: invalid summary sources`);
    validateEvents(a.decision_events, units, 'decision_events', id);
    validateEvents(a.gold_actions, units, 'gold_actions', id);
  }
  if (errors.length) {
    console.error(`FAILED (${errors.length}):\n${errors.join('\n')}`);
    process.exitCode = 1;
  } else {
    console.log(JSON.stringify({status:'PASS_STRUCTURE_ONLY',samples:dialogues.length,units:Object.values(counts).reduce((x,y)=>x+y,0),labels:counts,pending_human_review:pending,final_test_eligible:false}, null, 2));
    if (args.includes('--render')) renderReview(dialogues, ann);
  }
} catch (e) { console.error('FAILED:', e.message); process.exitCode = 1; }

function renderReview(rows, ann) {
  const esc = x => String(x ?? '—').replaceAll('|', '\\|').replaceAll('\n', ' ');
  const output = ['# Phiếu duyệt 10 hội thoại thí điểm', '', 'Dữ liệu mô phỏng do AI soạn. Nhãn và tóm tắt là bản nháp cần người thật kiểm tra. Không phải tập test cuối hoặc kết quả thực nghiệm.', '', 'Nguồn chỉnh sửa: dialogues.jsonl và annotations.jsonl. Chạy validator với --render để cập nhật trang này.', ''];
  for (const d of rows) {
    const a = ann.get(d.sample_id), seg = new Map(d.input.segments.map(s=>[s.id,s]));
    output.push(`## ${d.sample_id}: ${d.metadata.topic}`, '', `Ngày tham chiếu: ${d.input.meeting_date}. Trạng thái: ${a.review_status}. Người duyệt: ${a.reviewed_by ?? 'chưa có'}.`, '', '| Unit | Người nói | Nội dung | Nhãn nháp |', '|---|---|---|---|');
    for (const u of a.units) output.push(`| ${esc(u.unit_id)} | ${esc(seg.get(u.segment_id).speaker)} | ${esc(u.text)} | ${esc(u.label)} |`);
    output.push('', '**Tóm tắt dự thảo:** ' + a.reference_summary, '', '**Sự kiện quyết định:**', '');
    for (const e of a.decision_events) output.push(`- ${e.id}: ${e.text} [${e.state}]; nguồn: ${e.source_unit_ids.join(', ')}${e.supersedes ? '; thay ' + e.supersedes : ''}.`);
    output.push('', '**Công việc chuẩn dự thảo (không phải kết quả extractor phần 3):**', '', '| ID | Người | Việc | Hạn gốc | Ngày chuẩn | Hiệu lực | Nguồn |', '|---|---|---|---|---|---|---|');
    for (const e of a.gold_actions) output.push(`| ${esc(e.id)} | ${esc(e.assignee)} | ${esc(e.task)} | ${esc(e.deadline_raw)} | ${esc(e.deadline_date)} | ${esc(e.state)} | ${e.source_unit_ids.join(', ')} |`);
    output.push('', '- [ ] Đã kiểm tra nhãn câu và các ý bị phủ định/thay đổi.', '- [ ] Đã kiểm tra người, deadline và trạng thái cuối cùng.', '- [ ] Đã kiểm tra tóm tắt không thêm thông tin thiếu căn cứ.', '- [ ] Đã ghi người duyệt và cập nhật trạng thái trong annotations.jsonl.', '');
  }
  fs.writeFileSync(path.join(dataDir, 'review.md'), output.join('\n') + '\n', 'utf8');
  console.log('Rendered review.md');
}
