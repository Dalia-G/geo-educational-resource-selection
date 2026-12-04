"""Streaming transport for slow endpoints (100 s gateway timeout). Generation parameters unchanged;
chunks are reassembled into a chat.completion-shaped object; all raw chunks are archived."""
import json, time
def post_stream(session, url, body):
    b = dict(body, stream=True, stream_options={"include_usage": True})
    r = session.post(url, json=b, stream=True)
    if r.status_code != 200:
        return r.status_code, None, r.text[:2000], []
    content, finish, model, usage, rid, chunks = [], None, None, None, None, []
    for line in r.iter_lines(decode_unicode=True):
        if not line or not line.startswith("data:"): continue
        data = line[5:].strip()
        if data == "[DONE]": break
        ch = json.loads(data); chunks.append(ch)
        model = ch.get("model", model); rid = ch.get("id", rid)
        if ch.get("usage"): usage = ch["usage"]
        for c in ch.get("choices") or []:
            d = c.get("delta") or {}
            if d.get("content"): content.append(d["content"])
            if c.get("finish_reason"): finish = c["finish_reason"]
    resp = {"id": rid, "object": "chat.completion", "model": model, "usage": usage, "transport": "stream",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": "".join(content)}, "finish_reason": finish}]}
    return 200, resp, None, chunks
