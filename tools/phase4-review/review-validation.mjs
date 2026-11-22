// Pure shared validation: browser export and Node importer use the same rules.
export const LABELS = ['THAO_LUAN', 'QUYET_DINH', 'GIAO_VIEC', 'KHAC'];
export const CHECKS = ['labels', 'summary', 'events'];
const nonempty = value => typeof value === 'string' && value.trim().length > 0;
const nullableText = value => value === null || nonempty(value);
export function validDate(value) {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const date = new Date(value + 'T00:00:00Z');
  return !Number.isNaN(date.getTime()) && date.toISOString().slice(0, 10) === value;
}
export function validateAnnotations(dialogues, originals, candidates) {
  const errors = [];
  const check = (ok, message) => { if (!ok) errors.push(message); };
  if (!Array.isArray(candidates)) return ['annotations phải là mảng'];
  const reference = new Map(originals.map(row => [row.sample_id, row]));
  const inputs = new Map(dialogues.map(row => [row.sample_id, row]));
  check(candidates.length === originals.length, 'Thiếu/thừa hội thoại');
  const ids = candidates.map(row => row?.sample_id);
  check(new Set(ids).size === ids.length, 'Trùng sample_id');
  for (const row of candidates) {
    const id = row?.sample_id, original = reference.get(id), input = inputs.get(id);
    if (!original || !input || !row || typeof row !== 'object') { errors.push(`Không có nguồn: ${id}`); continue; }
    check(row.schema_version === original.schema_version, `${id}: sai phiên bản`);
    check(row.annotator === original.annotator, `${id}: không thay nguồn người/tác nhân gán nhãn ban đầu`);
    if (!Array.isArray(row.units)) { errors.push(`${id}: thiếu units`); continue; }
    const oldUnits = new Map(original.units.map(u => [u.unit_id, u]));
    const units = new Set(row.units.map(u => u?.unit_id));
    check(row.units.length === original.units.length && units.size === row.units.length, `${id}: mất/trùng đơn vị nhãn`);
    row.units.forEach((u, i) => {
      const old = oldUnits.get(u?.unit_id);
      check(old && original.units[i]?.unit_id === u.unit_id && u.segment_id === old.segment_id && u.text === old.text,
        `${id}: nội dung/ID/thứ tự nguồn đã đổi ở dòng ${i + 1}`);
      check(LABELS.includes(u?.label), `${id}: nhãn không hợp lệ`);
      check(u?.note === null || typeof u?.note === 'string', `${id}: ghi chú phải là chuỗi/null`);
    });
    check(nonempty(row.reference_summary), `${id}: tóm tắt không được rỗng`);
    const refsValid = refs => Array.isArray(refs) && refs.length > 0 && new Set(refs).size === refs.length && refs.every(x => units.has(x));
    check(refsValid(row.summary_source_unit_ids), `${id}: nguồn tóm tắt không hợp lệ`);
    for (const [kind, states, content] of [['decision_events', ['active', 'superseded', 'retracted'], 'text'], ['gold_actions', ['active', 'superseded', 'cancelled'], 'task']]) {
      const events = row[kind];
      if (!Array.isArray(events)) { errors.push(`${id}: ${kind} phải là mảng`); continue; }
      const map = new Map(events.map(e => [e?.id, e]));
      check(map.size === events.length, `${id}: trùng ID ${kind}`);
      for (const event of events) {
        if (!event || typeof event !== 'object') { errors.push(`${id}: sự kiện không hợp lệ`); continue; }
        check(nonempty(event.id) && /^[\w-]+$/u.test(event.id), `${id}: ID sự kiện không hợp lệ`);
        check(nonempty(event[content]), `${id}/${event.id}: nội dung rỗng`);
        check(states.includes(event.state), `${id}/${event.id}: sai trạng thái`);
        check(refsValid(event.source_unit_ids), `${id}/${event.id}: câu nguồn không tồn tại hoặc trùng`);
        if (kind === 'gold_actions') {
          check(nullableText(event.assignee) && nullableText(event.deadline_raw), `${id}/${event.id}: người/hạn gốc không hợp lệ`);
          check(event.deadline_date === null || validDate(event.deadline_date), `${id}/${event.id}: ngày không hợp lệ`);
        }
        if (event.supersedes !== null) {
          const old = map.get(event.supersedes);
          check(old && old !== event && old.state !== 'active', `${id}/${event.id}: liên kết thay thế sai`);
          const seen = new Set([event.id]);
          let cursor = event.supersedes;
          while (cursor && map.has(cursor)) {
            if (seen.has(cursor)) { errors.push(`${id}/${event.id}: vòng lặp thay thế`); break; }
            seen.add(cursor); cursor = map.get(cursor).supersedes;
          }
        }
      }
    }
    check(['draft_pending_human_review', 'human_reviewed'].includes(row.review_status), `${id}: sai trạng thái duyệt`);
    if (row.review_status === 'human_reviewed') {
      check(nonempty(row.reviewed_by), `${id}: chưa ghi tên/mã người duyệt`);
      check(typeof row.reviewed_at === 'string' && /^\d{4}-\d{2}-\d{2}T/.test(row.reviewed_at) && !Number.isNaN(Date.parse(row.reviewed_at)), `${id}: thiếu thời điểm duyệt`);
      check(CHECKS.every(key => row.review_checks?.[key] === true), `${id}: chưa xác nhận đủ ba nội dung`);
    } else {
      check(row.reviewed_by === null && (row.reviewed_at === null || row.reviewed_at === undefined), `${id}: bản nháp không mang chữ ký duyệt`);
    }
  }
  return errors;
}
export function validateBundle(bundle, base) {
  if (bundle?.format !== 'phase4-review-bundle/v1') return ['Sai định dạng tệp xuất'];
  const errors = [];
  for (const key of ['dialogues_sha256', 'annotations_sha256', 'manifest_sha256']) {
    if (bundle.base?.[key] !== base.base[key]) errors.push(`Dữ liệu nguồn đã thay đổi (${key}); không nhập tệp cũ`);
  }
  return errors.concat(validateAnnotations(base.dialogues, base.annotations, bundle.annotations));
}
